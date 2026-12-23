# Incident Log — Issues Encountered & Fixes

> Running log of production bugs/debugging sessions on the AI Video Studio
> platform (FastAPI + Celery + LangGraph + Postgres/Neon + Redis + Railway).
> Each entry: **Symptom → Root Cause → Fix → Interview Takeaway**.

---

## 1. Celery workers crash-looping on Railway after Fly.io migration

**Symptom:** Celery worker container kept restarting on Railway; tasks never ran.

**Root cause:** Dependency conflict — `celery[redis]` extra pins `redis<6.0.0`,
but the project also declared `redis>=6.1.0`. pip resolved two incompatible
redis versions; Celery's Redis transport broke at runtime.

**Fix:** Dropped the `[redis]` extra in `backend/pyproject.toml`:
```toml
"celery>=5.4.0,<5.5"   # was "celery[redis]>=5.4.0,<5.5"
```
Kept the separate `redis>=6.1.0,<7.0` pin. Committed as `bbd30e0`.

**Takeaway:** Platform-specific extras can silently pin conflicting transitive
deps. When migrating hosts, re-resolve the full dependency tree — don't assume
"it worked on Fly" means the lockfile is sane.

---

## 2. Workflow stalls for ~7 minutes at asset_generation ("scene planning endless")

**Symptom:** User cancelled a run believing `scene_planning` hung. In reality
scene_planning finished in ~15s — the stall was inside `asset_generation`.

**Root cause:** Kling v3 video generation on fal.ai goes through a queue API
(`queue.fal.run`). The provider polls every ~5s until the job completes.
Queue latency is provider-side and highly variable: observed **110s** on a good
run vs **430s** on a congested one. Code was healthy — it was waiting on fal.ai.

**Fix:** None needed in code — it's expected behavior. Documented that each
cinematic "beat" is a separate paid Kling call (~110s each), so a 15–22s video
takes 4–6+ minutes by design.

**Takeaway:** Before assuming a hang, check *which* log lines are repeating.
Polling loops look "stuck" but are actually waiting on an external queue.
Also: cost model — N beats = N API calls, so duration directly drives latency
AND spend ($0.126/s × beats).

---

## 3. `veo clip concat failed` — FFmpeg produced 0 frames (intermittent)

**Symptom:** After Kling generation succeeded (~140s, valid `video_size_bytes`
logged), `_concat_video_clips` failed ~8s later with
`veo clip concat failed: ... frame= 0 fps=0.`

**Investigation:**
- Reproduced the exact FFmpeg command locally on a healthy Kling clip → works
  perfectly. So the args weren't the bug.
- FFmpeg stderr showed valid stream headers (h264 + AAC parsed fine) but
  `frame=0` — input headers OK, zero decodable frames.
- `kling.py` downloaded the result with `httpx.get()` and only checked
  `status_code == 200` — **no content validation**.

**Root cause:** fal.ai's CDN (`v3b.fal.media`) occasionally serves a
well-formed MP4 whose media data is empty/corrupt — moov atom intact,
mdat missing/garbage. HTTP 200 + plausible byte count, but nothing decodes.

**Fix (two layers):**
1. `kling.py` — new `_mp4_has_decodable_frame()`: extracts 1 frame via FFmpeg
   after download. If undecodable → raise `AIProviderError` → existing retry
   loop re-downloads from the **same fal result URL** (up to 4×, no extra
   generation cost).
2. `workflow_tasks.py` — `_concat_video_clips` now probes each clip
   (codec/duration/nb_frames via ffprobe) and includes it in the error:
   `veo clip concat failed [clip0:codec=h264,dur=15.04,frames=361]: ...`

**Verified:** helper returns True on healthy clip, False on truncated/garbage.

**CONFIRMED via fal API:** re-fetched the same fal request
(`01a288d6-fd23-7353-9b51-81cfdd72daa3`) — fal's API reports
`file_size=17,267,078` and the URL now serves a **healthy** 17.3MB MP4
(h264, 241 frames, 10.04s) that passes concat cleanly. Railway received
**18,987,680 bytes** of a different (corrupt) copy at download time.
→ fal's CDN served inconsistent content for the same request ID.
Bug was 100% fal-side; validation+retry is the correct defense.

**Takeaway:** "HTTP 200" ≠ "valid file". For binary artifacts from CDNs,
validate decodability at the boundary — cheapest definitive check wins.
Also: enrich error messages with input metadata; `stderr[-600:]` alone was
undiagnosable.

## 3b. `veo clip concat failed` ROUND 2 — healthy file, ffmpeg concat demuxer bug

**Symptom:** Same error after deploying the round-1 fix — but this time the new
diagnostics showed `[clip0:codec=h264,dur=10.04,frames=241]` — a **perfectly
healthy clip** that also passed `_mp4_has_decodable_frame` validation.

**Investigation:**
- Downloaded the exact same fal request (`01a28bd6-...`) — byte-identical
  size (15,259,868), healthy h264/241 frames, concat works locally on
  ffmpeg 9.1.
- Railway runs **ffmpeg 7.1.6** (Debian 13, rebuilt image) vs local 9.1.
- ffmpeg sat at `frame=0 fps=0.0` for ~22s then produced empty output —
  classic timestamp/filtergraph stall, not a decode failure.

**Root cause:** The `-f concat` **demuxer** mishandles Kling MP4s' unusual
timebase (`1/12288`) on ffmpeg 7.1 — packets get broken PTS, the `fps`/`trim`
filter chain drops everything → 0 frames. For a SINGLE clip the demuxer is
pure overhead anyway; it only exists for multi-clip stitching.

**Fix:**
1. `workflow_tasks.py` — single-clip path now feeds `-i clip_00.mp4`
   directly, bypassing the concat demuxer entirely. Demuxer still used for
   genuine multi-clip concatenation.
2. `kling.py` `_concat_mp4` (extension path) — replaced demuxer with the
   `concat` **filter** (`concat=n=2:v=1:a=1`), which handles timestamps
   correctly; added audio-stream detection so clips without audio don't
   break the filter graph.

**Verified:** `_concat_mp4` on two real Kling clips → 25.08s valid output.

**Takeaway:** When the same input works on ffmpeg 9.1 but produces 0 frames
on 7.1, suspect demuxer/filter regressions — and question whether the
abstraction (concat demuxer for ONE file) was needed at all. Also: pinning
down ffmpeg version in the Docker image would have prevented this class of
"works locally, fails in prod" drift.

**ROUND 3 VERIFICATION (Docker, exact Railway env):** Fresh
`python:3.12-slim` → ffmpeg **7.1.6-0+deb13u1** (identical to Railway).
Old concat-demuxer command + healthy clip + same args → **WORKS** (6.87MB).
Also works at 512MB and 256MB memory limits. fal re-downloads return
identical md5. → Bug does NOT reproduce with current fal bytes.

**Final theory:** fal's CDN served a different muxing variant at failure
time (proven to serve inconsistent copies — see Issue #3 confirmation).
A timestamp/exotic-timebase variant passes ffprobe headers and first-frame
validation but breaks the concat demuxer's PTS handling → 0 frames.
Deployed fix (direct `-i` for single clip + concat filter for multi-clip)
bypasses the fragile demuxer entirely. Clip checkpointing now preserves
the exact bytes before concat, so any recurrence is forensically analyzable.

---

## 4. `PendingRollbackError` crash after workflow failure (DB connection died)

**Symptom:** After the concat failure, the task crashed with
`asyncpg InterfaceError` → `PendingRollbackError` instead of cleanly marking
the workflow failed.

**Root cause:** `_run_workflow` checks out **one SQLAlchemy session/connection
for the entire workflow** — including across the 7-minute Kling `await`.
Neon (serverless Postgres) drops idle connections. `pool_pre_ping` doesn't
help: it only validates on pool checkout, and this connection was never
returned during the long provider call. When the workflow later tried to
write the failure status, the dead connection poisoned the session — even
the error-handling path crashed.

**Fix (recommended, not yet applied):** Commit + rollback (release the
connection) *before* long-running provider calls like
`_generate_scene_video`, or add a keepalive `SELECT 1` during polling.

**Takeaway:** Never hold a DB transaction/connection across an unbounded
external API wait. Serverless Postgres (Neon) is especially aggressive about
killing idle connections. Design rule: DB work in short transactions;
provider calls outside them.

---

## 5. Langfuse traces silently disappearing — `HTTP 410 Gone` on every event

**Symptom:** After migrating backend Fly.io → Railway, no traces in Langfuse.
Logs showed `langfuse_client_initialized` (config fine) but **every** request
to `cloud.langfuse.com` returned `410 Gone`.

**Root cause:** Langfuse sunset their v2 ingestion API on **Nov 16, 2026**
(the `Sunset`/`Deprecation` headers were visible in older logs). The pinned
SDK `langfuse>=2.0,<3.0` (installed 2.60.10) only speaks the dead API.
Not a Railway issue — would fail identically anywhere.

**Fix:** Full SDK migration v2 → v5 (OTel-based ingestion):
- Rewrote `langfuse_client.py` wrapper: `start_trace` → `create_trace_id()` +
  root span via `propagate_attributes`; `generation`/`span` →
  `start_observation` + `update`/`end`. Public API unchanged — zero caller
  changes.
- `pyproject.toml`: `langfuse>=5.0,<6.0`, `protobuf>=5.29,<6.0` (the key
  constraint reconciling OTEL's protobuf 6.x requirement with Google libs
  that cap at `<6`), bumped `google-generativeai>=0.8`, capped
  `google-cloud-aiplatform`/`texttospeech` `<3.0`, removed dead
  `langchain-google-genai` dep.
- Updated 3 unit tests that mocked the v2 API.

**Verified:** live smoke-test trace landed in Langfuse dashboard; `pip check`
clean; resolved set consistent (langfuse 5.3.0 + protobuf 5.29.6).

**Takeaway:** Third-party SaaS APIs deprecate — watch `Deprecation`/`Sunset`
response headers in logs. When a client lib is pinned below a major version,
a server-side API sunset becomes a hard outage. Wrapper/adapter pattern paid
off: entire migration contained in one file.

**Caveat noted:** v5 drops explicit span start/end times → durations show ~0ms
(tokens/cost/model still tracked). Fix later with `start_as_current_observation`
context managers if real durations matter.

---

## 6. Loki log shipping broken — `push failed (401): invalid token`

**Symptom:** `[loki] push failed (401): invalid token` in Railway logs.

**Root cause:** Grafana Cloud API key (`LOKI_API_KEY`, `glc_...` token) on
Railway is expired/revoked — likely rotated or never copied correctly during
the Fly → Railway env migration.

**Fix:** Regenerate the token in Grafana Cloud → update `LOKI_API_KEY` (and
verify `LOKI_USER` = stack ID `1855423`) in Railway variables.

**Takeaway:** Env-var migrations between hosts are a classic source of
"works locally, broken in prod" — secrets don't travel with the code.

---

## 7. Direct-cinematic mode "runs every step" but most are no-ops

**Symptom (question, not bug):** Logs show research → scripting → storyboard →
scene_planning → asset_generation all "running" — are those steps skipped?

**Answer:** Yes, internally skipped but still logged as
`workflow_running_step`. In `_create_step_output`, research/scripting/
voice/subtitle/SEO return `{"skipped": True}` immediately (voice/subtitle
only run if `narration_text` is in metadata). Storyboard is replaced by
`_build_direct_storyboard()` — 1 scene + `clip_beats`. The only real work is
`asset_generation` (`_generate_scene_video` → Kling calls).

**Takeaway:** Log visibility ≠ work done. When a step "completes" in seconds
that should take minutes, check for skip flags before investigating hangs.

---

## 8. Workflow retry endpoint was a no-op — no way to resume failed runs

**Symptom:** Workflow failed at `asset_generation`; user needed to resume from
that step but UI had no button and retry appeared unsupported.

**Root causes (three layers):**
1. `POST /workflow/retry` called `workflow.retry()` (status → RUNNING) but
   **never dispatched the Celery task** — workflow would sit "running" forever.
2. `retry_step` used `get_active_workflow`, which only returns
   PENDING/RUNNING/PAUSED — **FAILED workflows were invisible** to it.
3. Even if dispatched, the runner's loop always *advances* `current_step`
   before executing — re-running with `current_step=ASSET_GENERATION` would
   skip the failed step and jump to voice generation.
4. UI only rendered Retry for `pending/running/paused` — failed workflows
   showed no button at all.

**Fix:**
- `project_service.retry_step`: uses `get_latest_workflow`, rejects
  PENDING/RUNNING/COMPLETED, **rewinds `current_step` one step** in
  `_STEP_ORDER` so the next advance lands back on the failed step, syncs
  project status, then the router dispatches `execute_workflow_task.delay()`
  (same pattern as `/workflow/start`).
- Frontend `page.tsx`: "Resume from failed step" button + failure_reason
  display for `failed`/`cancelled` workflows.

**Caveats documented for user:** resume re-runs the failed step → asset
-generation bills a new Kling call (~$1.26); scene_planning does NOT re-run
(no duplicate scenes); skipped steps in direct-cinematic are no-ops anyway.

**Takeaway:** A status-flag flip is not a retry — a real retry must rewind
the execution cursor AND re-dispatch the worker. Check all three layers
(service logic, task dispatch, UI gating) before claiming a feature works.

---

## 9. Paid-generation checkpointing (cost protection on retry)

**Problem:** Every workflow retry re-ran `asset_generation` → new Kling/Veo
call → new bill (~$1.26/clip), even when the expensive generation had already
succeeded and only a cheap post-step (concat/render) failed.

**Fix:** `_generate_direct_scene_video` now checkpoints the raw generated MP4
to storage (`projects/{id}/videos/scene_{n}_raw.mp4` + `_raw.json` sidecar
with prompt/cost/model/prompt_history) **after generation, before concat**.
On re-entry, if a checkpoint exists and its prompt matches, the generation
loop is skipped entirely — concat/render reuse the paid bytes. Checkpoint is
deleted after the asset is successfully saved, so future workflows can't
reuse stale clips (scene numbers collide across runs).

**Verified feasibility:** `result.output` already holds the full MP4 bytes
in memory — no extra download needed; `storage_gateway.upload/download/
delete/exists` already existed.

**Takeaway:** For pipelines with paid external calls, checkpoint *immediately
after* the paid step and *before* the first fallible local step — retries
should resume at the cheapest possible point, not re-pay upstream costs.

---

## 10. Edge TTS 403 on every scene — `edge-tts` package too old

**Symptom:** WW2 explainer workflow completed but `final_video.mp4` had no
voice. Every scene logged `voice_generation_failed — [VOICE_GATEWAY_ERROR]
403 Invalid response status` against
`wss://speech.platform.bing.com/consumer/speech/synthesize/readaloud/edge/v1`.
Pipeline continued anyway → silent video with subtitles only.

**Root cause:** `edge-tts==7.2.8` generates Microsoft's `Sec-MS-GEC` auth
token with an outdated algorithm. Microsoft rotated their requirements, so
the Bing speech WebSocket handshake is rejected with 403. Reproduced on
Windows host, Docker, and Railway — not environment-specific.

**Fix:** Upgraded to `edge-tts==7.4.2` (verified ~15–32KB MP3 per call),
bumped the floor in `backend/pyproject.toml` to `edge-tts>=7.4.2,<8.0` so no
environment can resolve the broken version. Rebuilt api + celery_worker
images; live TTS test inside `aivideo_celery_worker` succeeded.

**Recovery:** Wrote `backend/_resume_tail_steps.py` — hydrates state from DB
(`_hydrate_workflow_state` restores `storyboard_package` from
`storyboards.package_json`), re-runs only the tail steps
(voice → subtitle → rendering), preserves seo/thumbnail from the old
`workflow_state.json`. Cost $0. Re-rendered project `403c4b1f` with audio.

**Takeaway:** A completed workflow with per-scene soft failures still
produces output — always check `voice/` dir + ffprobe audio stream, not just
workflow status. For "resume from step N" needs, the DB-hydration path makes
surgical step re-runs feasible without a full pipeline restart.

---

## 11. FFmpeg renders `frame=0 fps=0` forever on Railway — Trial plan RAM

**Symptom:** Direct-cinematic workflow failed at clip concat on Railway with
FFmpeg producing 0 frames; identical code + ffmpeg succeeded locally in
Docker and on Windows.

**Root cause:** Railway **Trial plan limits RAM to 0.5 GB per service**.
`RAILWAY_DEPLOYMENT.md` recommends 2 GB minimum for FFmpeg + Celery + API.
libx264 encode under severe memory pressure stalls — ffmpeg starts but never
produces frames. Not a code bug; local Docker has unrestricted RAM.

**Fix:** User upgraded Railway plan / resources. No code change.

**Takeaway:** When local-Docker succeeds but Railway fails identically,
check the platform's resource tier BEFORE suspecting code — compare
memory/CPU limits first. `frame=0` with a healthy input file is the classic
memory-starvation signature.

---

## 12. 401 after ~30 min — JWT access token expiry mismatch

**Symptom:** Frontend API calls returned `401 Unauthorized` ~30 minutes
after login on Railway; local sessions lasted 24 h.

**Root cause:** `.env.railway` / Railway variables set
`JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30` (also the code default in
`config.py`), while local `.env` used `1440`. The axios interceptor only
refreshes *after* a 401, and `PlatformProvider` doesn't proactively refresh.

**Fix:** Set `JWT_ACCESS_TOKEN_EXPIRE_MINUTES=1440` in Railway variables.

**Takeaway:** Env-var defaults differ per environment — always diff
`.env*` templates against Railway variables after a migration. Access-token
TTLs are a config concern, not a code bug.

---

## 13. Narration contained `[TRANSITION]`, `[s3]` stage directions — spoken by TTS, shown in subtitles

**Symptom:** `workflow_state.json` scene narrations contained bracketed
markers like `[TRANSITION]`, `[s3]`, `[HOOK]`; Edge TTS vocalized them and
they appeared in SRT subtitles.

**Root cause:** Storyboard LLM agents emit bracketed stage directions inside
the `narration` field. Nothing stripped them — the same dirty string fed
voice generation, SRT generation, and the `scenes.narration` DB column.

**Fix:** `clean_narration_text()` + `field_validator("narration")` on both
`PlannedScene` and `ScenePackage` in
`src/ai/agents/storyboard/schema.py` — strips every `[...]` token (≤120
chars) and collapses whitespace at Pydantic validation time. This covers
agent output, fallback assembly, AND `StoryboardPackage.model_validate()`
rehydration of persisted `package_json` — old runs self-clean on read.
Also hardened `SCENE_SEGMENTATION_PROMPT` ("narration must be PURE SPOKEN
TEXT") and applied `clean_narration_text` to `SceneData` hydration for
legacy DB rows.

**Takeaway:** Sanitize LLM free-text at the schema boundary, not at each
consumer — one validator fixes present and future call sites, including
re-validated persisted state.

---

## 14. Research/explainer flow used stock images — requirement was stock video only

**Symptom:** User requirement: explainer flow must use **stock videos only**,
never stock/AI images. `asset_generation` mapped non-video `asset_type`s to
`stock_image`.

**Root cause:** `_create_step_output` ASSET_GENERATION mapped
`visual = "stock_video" if visual in _STOCK_VIDEO_TYPES else "stock_image"`,
and when no stock-video provider was registered it silently fell back to
`visual = "stock_image"`.

**Fix:** Research flow now forces `visual = "stock_video"` unconditionally;
missing provider logs `stock_video_provider_missing`, records a
`generation_errors` entry, and skips the scene (no image fallback). Added a
one-shot retry with a truncated 8-word query when the literal stock-video
search finds nothing.

**Takeaway:** Silent fallbacks hide requirement violations — when a user
says "only X", the fallback path must fail loudly, not substitute Y.

---

## 15. Subtitles: burned into frames vs. delivered as .srt (requirement: soft subs)

**Symptom (round 1):** SRT files + `SubtitleAsset` rows existed per scene and
`subtitle_text` was populated, but the rendered video showed no subtitles.

**Round-1 root cause:** `_render_composition_multi_pass` placed subtitle
clips on the composition's SUBTITLE track but never passed `subtitle_config`
to `CompositionBuilder.build()`. `FFmpegCompositionRenderer` burns subtitles
**only** via `doc.subtitle_config.file_uri` → `subtitles=` filter — with no
config, the track clips were silently ignored.

**Round-2 requirement change:** User does NOT want subtitles burned into
frames — they want a separate `.srt` file (YouTube upload / external
players). Briefly wired `subtitle_config` per scene (verified working), then
reverted it once the real requirement was clarified.

**Final fix (soft subs pipeline):**
- `_render_composition_multi_pass`: no `subtitle_config` → ffmpeg command
  contains NO `subtitles=` filter → clean video frames.
- `_combine_scene_subtitles` now **uploads** the combined
  `subtitles/{project_id}.srt` via `storage_gateway` and registers a
  **project-level `SubtitleAsset`** (`scene_id=None`, `metadata.scope=
  "full_video"`) so it ships with project outputs; URI stored in
  `workflow_state.metadata.custom["subtitle_srt_uri"]`.
- `build_outputs_zip` explicitly includes `subtitles/{project_id}.srt`
  (project-level assets are filtered out by the per-scene `scene_ids` check).

**Sync bug found during verification:** video rendered 219.6s but scene
durations summed to 300s — stock clips come out shorter than planned (no
padding), so the combined SRT (offset by *planned* durations) drifted ~80s.
Fixed by probing ACTUAL `.render_parts_<wf>/scene_NN.mp4` durations via
ffprobe (`_probe_media_duration_seconds`) for cumulative offsets AND scaling
each scene's cue times by `actual/planned` (`time_scale`). SRT now ends at
~219.6s matching the video.

**Takeaway:** Track clips and render filters are separate mechanisms — a
clip on the subtitle track does nothing unless `subtitle_config.file_uri`
is set. When a feature "exists in state but not in output", trace the last
mile: manifest → document → ffmpeg filter string. Also: subtitle timing
must be derived from RENDERED durations, not planned ones — stock footage
rarely matches the plan exactly.

---

## 16. Langfuse traces missing for research/script/storyboard flow

**Symptom:** Agent LLM calls in the research → script → storyboard flow
produced no Langfuse data; cinematic flow traced fine.

**Root cause:** Old image shipped `langfuse` 5.0–5.2 which lacks
`propagate_attributes` — every `LangfuseClient.start_trace()` raised
`ImportError` (`langfuse_trace_failed`, 26× in the WW2 run log) →
`langfuse_trace_id` never set → `prompt_executor` fell back to per-call
`start_trace` (also failing) → `generation()`/`span()` silently no-oped.
Cinematic "worked" because its Kling/Veo calls go through `video_gateway`
which only needs `generation()` under a trace created post-rebuild.

**Fix:** Image rebuild already pulled `langfuse==5.3.0` (smoke test created
real trace `a246a9ab…`). Pinned the floor in `pyproject.toml`:
`langfuse>=5.3,<6.0` to prevent regression. Verified the propagation chain:
`_run_workflow` → `metadata.custom["langfuse_trace_id"]` → survives
LangGraph state reconstruction → agent `base.py` reads it into
`PromptExecutionOptions.trace_id` → `llm_gateway.generate(trace_id=...)` →
`generation()` attaches to the parent trace.

**Takeaway:** Silent no-op wrappers hide observability outages — the client
logs `langfuse_trace_failed` but the pipeline continues. When "tracing
missing for flow X", first check whether the SDK version actually has the
APIs the wrapper imports; a version floor in pyproject is cheap insurance.

---

## 17. Stock-video scenes always picked the first API hit (no quality ranking)

**Symptom:** Every explainer/narration scene used whatever Pexels/Pixabay
returned first — visibly wrong clips (e.g. a seascape for a forest prompt)
made it into renders.

**Root cause:** `_StockClient.download_video()` iterated provider results
and returned the first downloadable file. The search responses already
carry rich metadata (title, tags, duration, resolution, thumbnail URL)
that was being discarded.

**Fix — Option C hybrid ranking (new `src/ai/providers/stock_ranker.py`):**
1. Collect candidates from BOTH Pexels + Pixabay (was already fetching
   `max_results` per provider).
2. `_video_relevance()` keyword/duration heuristic prefilters to top N
   (`STOCK_VIDEO_RANK_TOP_N`, default 5).
3. `StockMediaRanker` downloads the ≤5 thumbnails (resized to 512px) and
   makes ONE batched Gemini vision call → 0–100 score + reason per
   candidate. Any failure falls back to heuristic order.
4. Download best-first so a dead link falls through to next-best.

Config: `STOCK_VIDEO_RANKING_ENABLED` (default true), wired via
`ProviderRegistry` `extra` (same pattern as Imagen/Veo Gemini keys).
Uses `GEMINI_FLASH_MODEL` (`gemini-flash-lite-latest`): ~2–3.4k in +
~200 out tokens/call ≈ **$0.0003–0.0005 per scene**, < half a cent per
project. Verified live: forest-canopy test scored an off-brief seascape
10/100 (heuristic had it at 55) — the exact failure mode this fixes.
Doc: `docs/stock_video_ranking.md`.

**Takeaway:** "First result" APIs are a quality ceiling, not a bug — the
metadata to do better was already in the response payload. One batched
vision call per scene is cheap enough (~1 call/scene) that there's no
reason to ship unranked picks.

---

## 18. `cost`/`token_usage` empty in exported `workflow_state.json` after resumes

**Symptom:** Exported `workflow_state.json` showed `cost.llm_cost_usd=0`,
`token_usage.*` all zero even though agent LLM calls clearly ran.

**Root cause:** LLM cost/token totals accumulate ONLY in the in-memory
`WorkflowState` of the process that ran the agents
(`state.add_cost()`/`add_tokens()` in `base.py`). The
`cost_records`/`token_usage_records`/`prompt_executions` DB tables exist
but are never written to. Any run that rebuilt state fresh — e.g.
`_resume_tail_steps.py` creates a new `_build_initial_state()` and runs
only tail steps — then `_save_workflow_state` overwrote the checkpoint
JSON, wiping the totals the agent run had accumulated.

**Fix — `_merge_checkpoint_cost_totals()` (`workflow_tasks.py`):** before
every `_save_workflow_state` write (and once before completion
hydration/logging), download the previously saved `workflow_state.json`
at the same key and merge `cost.*`/`token_usage.*` field-by-field using
`max` — safe because running totals are monotonically non-decreasing
within a run; `total_cost_usd`/`total_tokens` are recomputed as
`max(prev_total, sum of merged categories)` so they stay consistent
(llm 0.19 + video 0.5 → total 0.69, not 0.5).

Covers both flows automatically: narration/explainer keeps LLM cost +
tokens across resumes; direct_cinematic legitimately has `llm=0` but now
preserves `video_cost_usd` (Kling/Veo) across resumes too.

**Takeaway:** In-memory accumulators are not durable state. When a
checkpoint file is the only record of spend, every overwrite path must
merge — not replace — or resumes silently zero the books. The real fix
(long-term) is persisting `PromptExecutor` → `prompt_executions`/
`cost_records` tables so totals survive across workflow_ids entirely.

**Caveat:** files already zeroed can't be recovered — old checkpoint was
overwritten and no DB records existed.

---

## 19. Langfuse gaps: stock-ranker calls untraced + resume runs invisible

**Symptom:** (a) The new stock-video ranker calls Gemini directly (not
through `LLMGateway`), so ~1 ranking call per stock-video scene produced
no Langfuse observations. (b) `_resume_tail_steps.py` runs produced no
trace at all — resumed-step LLM calls became orphaned standalone traces.

**Fix:**
- `ProviderRegistry` now accepts `langfuse_client` (container passes it
  after `_init_langfuse_client`) and forwards it + Flash cost rates into
  the stock provider's `extra`.
- `StockMediaRanker` accepts `langfuse_client`, `cost_input_per_1k`,
  `cost_output_per_1k`; after each vision call it emits a `generation`
  named **`stock_video_rank`** with prompt text, model JSON scores,
  real `usage_metadata` tokens, cost at configured rates, and metadata
  (scene prompt, candidate count, candidate IDs).
- `generate_video`/`download_video`/`rank` accept `trace_id`; both
  stock-video call sites in `workflow_tasks.py` pass
  `trace_id=_langfuse_trace_id(workflow_state)` → ranking lands inside
  the workflow trace. Standalone calls fall back to deterministic
  `stock-rank-<md5(prompt)>` trace IDs so same-prompt calls group.
- `_resume_tail_steps.py` now starts a `workflow-resume: <title>` trace
  with the same `session_id=<workflow_id>` (groups with the original
  run in Langfuse) and stamps `langfuse_trace_id` into state; updates
  the trace at the end with status + cost/token totals.

**Takeaway:** Any LLM call that bypasses `LLMGateway` is invisible to
tracing AND cost accounting — when adding direct provider calls, thread
`trace_id` + `langfuse_client` through explicitly. Deterministic trace
IDs (`stock-rank-<md5>`) are a cheap way to keep out-of-band calls
grouped instead of scattering.

---

## Open Items

- [ ] DB idle-connection fix (Issue #4) — commit/rollback before long provider calls
- [ ] Loki token rotation (Issue #6)
- [ ] Veo provider has same unvalidated-download pattern (currently disabled)
- [ ] `google.generativeai` deprecation — migrate `gemini.py`/`imagen.py` to `google.genai`
- [ ] Langfuse v5 span durations show ~0ms — wrap calls in observation context managers
- [ ] Commit + push `pyproject.toml` floors (`edge-tts>=7.4.2`, `langfuse>=5.3`) so Railway picks up fixes
- [ ] Google TTS provider is a stub (`google_tts.py` raises "not yet implemented") — only Edge TTS works today
- [ ] Stock-video scenes render shorter than planned (no padding/loop) — 300s target produced 219.6s video; consider `tpad`/loop to hit target duration
- [ ] Per-scene `.srt` files still use planned-duration timing (combined `.srt` is corrected); regenerate per-scene SRTs from real voice durations if needed
- [ ] Stock-ranker cost is reported to Langfuse but NOT added to `workflow_state.cost.llm_cost_usd` — ranking spend is invisible in exported cost totals

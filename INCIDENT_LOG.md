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

## Open Items

- [ ] DB idle-connection fix (Issue #4) — commit/rollback before long provider calls
- [ ] Loki token rotation (Issue #6)
- [ ] Veo provider has same unvalidated-download pattern (currently disabled)
- [ ] `google.generativeai` deprecation — migrate `gemini.py`/`imagen.py` to `google.genai`
- [ ] Langfuse v5 span durations show ~0ms — wrap calls in observation context managers

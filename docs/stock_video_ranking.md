# Stock Video Ranking — How It Works

> **Status**: implemented (`backend/src/ai/providers/stock.py`,
> `backend/src/ai/providers/stock_ranker.py`)
> **LLM used**: `GEMINI_FLASH_MODEL` (currently `gemini-flash-lite-latest`)

## The problem it solves

Before this change, `_StockClient.download_video()` iterated Pexels
results and then Pixabay results and **returned the first downloadable
file** — whatever the stock API happened to rank first. A keyword search
for "forest sunrise" could return a sunset over the ocean and it would be
used as-is.

## The pipeline (per stock-video scene)

```
scene visual prompt + duration_seconds
        │
        ▼
1. SEARCH     Pexels videos API  (per_page = STOCK_MAX_RESULTS, default 5)
              Pixabay videos API (per_page = STOCK_MAX_RESULTS, default 5)
              → up to ~10 raw results
        │
        ▼
2. NORMALIZE  Each result → StockVideoCandidate
              (provider, title/tags, duration, resolution,
               best download URL, preview/thumbnail URL)
        │
        ▼
3. HEURISTIC  _video_relevance() — NO LLM call, free
              • keyword overlap: prompt words vs title + page-URL slug (60%)
              • duration fit vs needed scene length (40%)
              → keep top STOCK_VIDEO_RANK_TOP_N (default 5)
        │
        ▼
4. VISION RANK  ONE Gemini call (flash-lite model, temp 0.2)
              • downloads ≤5 preview thumbnails (Pexels video_pictures /
                Pixabay video thumbnails), resized to ≤512px
              • prompt = scene description + needed duration + numbered
                candidate list (metadata + "preview attached"/"NO preview")
              • model returns JSON:
                {"scores":[{"index":1,"score":95,"reason":"..."}, ...]}
              • candidates without a preview are capped at 60
        │
        ▼
5. DOWNLOAD   Try candidates best-score-first; first successful
              download wins. A dead link falls through to the next-best
              candidate instead of failing the scene.
```

Failure handling: if the LLM call, thumbnail fetch, or JSON parse fails,
the provider silently falls back to the heuristic ordering — a scene is
never blocked by the ranker.

## Real example (actual run, 2026-12-21)

Prompt: `"aerial drone shot over a dense green forest canopy at sunrise"`,
needed duration 6s. 16 candidates found across Pexels + Pixabay; top 5
sent to the vision model:

| # | Provider | Heuristic | LLM score | Verdict (model's reason) |
|---|----------|-----------|-----------|--------------------------|
| 1 | pexels   | 66.7      | **95**    | Perfect match — aerial canopy, sunrise lighting, right duration |
| 2 | pexels   | 53.3      | 85        | Good drone shot, daylight not sunrise, clip a bit long |
| 3 | pixabay  | 60.0      | 80        | Great canopy view, lacks warm sunrise light |
| 4 | pixabay  | 62.7      | 75        | Aerial forest but rocky cliffs, off-mood |
| 5 | pixabay  | 55.0      | **10**    | Seascape/sunset over water — completely off-brief |

Note candidate #5: the keyword heuristic scored it 55 (it matched
"sunrise"/"sunset" words) — the vision model correctly crushed it to 10
because the thumbnail showed an ocean, not a forest. This is exactly the
class of mistake the old first-result behavior shipped to the renderer.

The downloaded asset was candidate #1 (`pexels 40168162`, ~96 MB largest
quality file).

## How many LLM calls per workflow?

**Exactly 1 call per stock-video scene.** Nothing else calls the ranker.

| Flow | Scenes using stock video | Ranking calls |
|------|--------------------------|---------------|
| Explainer/narration, all-stock visuals | N scenes | N |
| Explainer, mixed (Veo/Kling + stock fallback) | only stock scenes | ≤ N |
| Direct cinematic | 0 (requires Kling/Veo) | 0 |

Example: a 9-scene explainer where all scenes resolve to `stock_video`
→ **9 ranking calls total** (~9 thumbnail batches + 9 Gemini calls).

Steps 1–3 and 5 make **zero** LLM calls (stock APIs + local heuristics +
HTTP downloads only).

## Cost per workflow

Model: `gemini-flash-lite-latest` (set via `GEMINI_FLASH_MODEL`).
Pricing ≈ **$0.10 / 1M input tokens**, **$0.40 / 1M output tokens**
(Gemini 2.5 Flash-Lite tier; Flash proper is ~$0.30/$1.20 if you switch).

Per ranking call:

| Component | Estimate |
|-----------|----------|
| Text prompt (scene desc + 5 candidate listings) | ~600–900 tokens |
| 5 preview images @ ≤512px | ~1,500–2,500 tokens |
| JSON output (5 scores + reasons) | ~150–250 tokens |
| **Total input** | **~2,000–3,400 tokens** |
| **Total output** | **~200 tokens** |
| **Cost per call** | **≈ $0.0003–0.0005** |

Per workflow (9 stock scenes): **≈ $0.003–0.005 total** — about a third
of a cent. Even a 30-scene all-stock project stays under **$0.02**.

For comparison, one Veo clip costs ~$0.40–1.50 and one Imagen image
~$0.02–0.04 — ranking is effectively free relative to generation spend.

## Configuration

| Env var | Default | Effect |
|---------|---------|--------|
| `STOCK_VIDEO_RANKING_ENABLED` | `true` | `false` → heuristic ordering only, no LLM calls |
| `STOCK_VIDEO_RANK_TOP_N` | `5` | How many candidates get vision-scored |
| `STOCK_MAX_RESULTS` | `5` | Search results fetched per provider (pool size before filtering) |
| `GEMINI_FLASH_MODEL` | `gemini-2.5-flash` | Model used for ranking — set to `gemini-flash-lite-latest` for lowest cost |

Requires `GEMINI_API_KEY` (already configured). If absent, ranking
disables itself and the heuristic order is used.

## Observability

- Every ranking decision is logged via structlog event
  `stock_video_ranked` with the full score list + reasons.
- Each ranking call is recorded in **Langfuse** as a `generation`
  observation named `stock_video_rank` — inside the workflow's trace
  when run from the pipeline (trace id is threaded through
  `provider.generate_video(trace_id=...)`), or under a deterministic
  per-prompt trace when invoked standalone. It includes the prompt,
  the model's JSON scores, token usage from `usage_metadata`, and a
  cost estimate at Flash rates.

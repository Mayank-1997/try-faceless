# ASSET_GENERATION Deep Dive (and the full post-SCENE_PLANNING pipeline)

> Source of truth: `backend/src/infrastructure/tasks/workflow_tasks.py`,
> function `_create_step_output(...)`. All line references below point there.

---

## 1. The big picture

After `SCENE_PLANNING` finishes, the Celery task
(`execute_workflow_task`) keeps calling `service.advance_workflow()`
and `_create_step_output(...)` for each step until `COMPLETED`.
With `PUBLISHING` disabled, the remaining pipeline is:

```
SCENE_PLANNING ──► ASSET_GENERATION ──► VOICE_GENERATION ──► SUBTITLE_GENERATION
                                                              │
   SEO ◄── THUMBNAIL ◄── RENDERING ◄─────────────────────────┘
   │
   ▼
COMPLETED
```

Each step is **idempotent-ish and failure-isolated**: an exception in one
scene never aborts the whole step — it is caught, logged, and the loop
continues with the next scene (the scene is marked `FAILED` only in
`ASSET_GENERATION`).

---

## 2. `workflow_state` properties used by each step

`WorkflowState` (see `backend/src/workflow/state.py`) is a Pydantic model
with per-domain sub-objects, each carrying a `metadata: dict[str, Any]`.

| Step | Reads from `workflow_state` | Writes to `workflow_state` |
|------|------------------------------|----------------------------|
| `ASSET_GENERATION` | `storyboard.metadata["storyboard_package"]` → `scene_packages[*].scene_number`, `.asset_type`, `.duration_seconds`, `.visual_plan.visual_description` (fallback `.visual_prompt_summary`, then `.title`) | *(nothing — results go to DB / storage)* |
| `VOICE_GENERATION` | `storyboard.metadata["storyboard_package"]` → `scene_packages[*].narration`, `.scene_number`, `.duration_seconds` | *(nothing)* |
| `SUBTITLE_GENERATION` | `storyboard.metadata["storyboard_package"]` → `scene_packages[*].narration`, `.scene_number`, `.duration_seconds` | *(nothing — SRT goes to `Scene.subtitle` in DB)* |
| `RENDERING` | *(nothing — reads DB only)* | `metadata.custom["final_video_path"]`, `metadata.custom["render_report"]`, on error `metadata.custom["rendering_error"]` |
| `THUMBNAIL` | *(nothing — reads DB only)* | `metadata.custom["thumbnail_uri"]` |
| `SEO` | *(nothing — reads `project.title` / `project.description`)* | `metadata.custom["seo"]` |

### The single most important property

**`workflow_state.storyboard.metadata["storyboard_package"]`** is the engine
of the three generation steps. It is a `StoryboardPackage` (defined in
`backend/src/ai/agents/storyboard/storyboard schema.py`) produced by the
`StoryboardWorkflowGraph` during the `STORYBOARD` step and written via
`_get_storyboard_package()`:

```python
def _get_storyboard_package(state: WorkflowState) -> StoryboardPackage:
    data = state.storyboard.metadata.get("storyboard_package")
    if not data:
        return StoryboardPackage()          # empty default, steps no-op
    return StoryboardPackage.model_validate(data)
```

If this key is missing, every generation loop iterates over an **empty**
`scene_packages` list and the steps silently do nothing.

### What each `ScenePackage` contributes

| Field | Consumed by | Purpose |
|-------|-------------|---------|
| `scene_number` | asset / voice / subtitle | Joins the package to the `Scene` DB row (`scene_by_number`) |
| `asset_type` | asset | Routes to image vs video gateway (`stock_image`, `ai_image`, `image` → image; `stock_footage`, `stock_video`, `video` → video) |
| `visual_plan.visual_description` | asset | The prompt sent to the gateway (fallback chain: `visual_prompt_summary` → `title`) |
| `narration` | voice / subtitle | TTS input text / SRT body text |
| `duration_seconds` | asset (video length), voice (asset metadata), subtitle (SRT end time) | Per-scene timing |
| `camera_plan` / `animation_plan` | *(stored during SCENE_PLANNING, consumed later by CompositionBuilder)* | Ken Burns / pan filters at render time |

---

## 3. ASSET_GENERATION — step by step

Code: `_create_step_output`, branch `step == WorkflowStep.ASSET_GENERATION.value`.

### 3.1 Load the scene rows

```python
package = _get_storyboard_package(workflow_state)          # from workflow_state
scenes = await service._scene_repo.get_by_project(project.id)
scene_by_number = {s.scene_number: s for s in scenes}
```

The `Scene` rows were created during `SCENE_PLANNING`
(`_scene_packages_to_entities`). The join key is `scene_number` —
**not** `scene_id` (the package's `scene_id` string is ignored here).

### 3.2 Per-scene loop

For every `ScenePackage` (`sp`) in `package.scene_packages`:

1. **Find the scene row** — `scene_by_number.get(sp.scene_number)`.
   Missing → `asset_scene_not_found` warning, skip.
2. **Resolve the prompt** —
   `sp.visual_plan.visual_description or sp.visual_prompt_summary or sp.title`.
   Empty → `asset_prompt_missing` warning, skip.
3. **Normalize the asset type** —
   `visual = (sp.asset_type or "stock_image").lower()`.
   Note the default: if the `asset_decision` agent produced nothing, the
   scene is treated as **stock image** (the cheapest option — this is the
   cost-optimization default).

### 3.3 Image branch (`stock_image` / `ai_image` / `image`)

```
container.image_gateway.generate_image(prompt, width=1920, height=1080)
        │  returns GenerationResult[bytes] (.output .provider .cost_usd .latency_ms)
        ▼
container.storage_gateway.upload(result.output,
        f"projects/{project.id}/images/scene_{sp.scene_number}.png",
        content_type="image/png")
        │  returns storage URI (e.g. local:///… or gs://…)
        ▼
ImageAsset(project_id, scene_id, prompt, 1920x1080, png,
           provider=AIProvider(result.provider), cost, latency/1000,
           READY, StorageType.LOCAL, storage_ref=uri, quality=0.85)
        ▼
service._asset_repo.create(asset)
        ▼
scene.visual_type = VisualType.STOCK_IMAGE | AI_IMAGE
service._scene_repo.update(scene)
```

### 3.4 Video branch (`stock_footage` / `stock_video` / `video`)

Identical shape, but:

```
container.video_gateway.generate_video(prompt,
        duration_seconds=float(sp.duration_seconds or 5), 1920x1080)
        ▼
upload → projects/{id}/videos/scene_{n}.mp4   (video/mp4)
        ▼
VideoAsset(... duration_seconds=sp.duration_seconds ...)
        ▼
scene.visual_type = VisualType.STOCK_FOOTAGE | AI_VIDEO
```

`StockVideoProvider` tries Pexels → Pixabay; `VeoProvider` is only tried
when `USE_VEO=true` (registry order = cheapest first).

### 3.5 Failure semantics

Any exception inside the per-scene `try` (gateway error, no result found,
storage failure) is caught:

```python
except Exception as exc:
    _logger.error("asset_generation_failed", scene_number=…, error=str(exc))
    scene.generation_status = SceneGenerationStatus.FAILED
    await service._scene_repo.update(scene)
```

- Only the **failing scene** is marked; other scenes continue.
- The step itself never raises → the workflow always advances.

### 3.6 asset_type → provider routing (cost priority)

| `asset_type` value | Gateway | Providers tried (registry order) | Cost |
|---|---|---|---|
| `stock_image` (default) | ImageGateway | Pexels → Pixabay → Unsplash → Imagen | $0.00 → $0.04 |
| `ai_image` / `image` | ImageGateway | (same registry, stock first) | $0.00 → $0.04 |
| `stock_footage` / `stock_video` | VideoGateway | Pexels → Pixabay → (Veo only if `USE_VEO=true`) | $0.00 → $0.05/s |
| `video` (`ai_video`) | VideoGateway | Pexels → Pixabay → Veo (flag-gated) | $0.00 → $0.05/s |

---

## 4. VOICE_GENERATION

Reads only `storyboard_package` + scene rows:

```
for sp in package.scene_packages:
    scene = scene_by_number.get(sp.scene_number)
    if not scene or not sp.narration: skip
    result = container.voice_gateway.generate_speech(sp.narration, language="en-US")
    uri    = container.storage_gateway.upload(result.output,
             f"projects/{id}/voice/scene_{n}.mp3", "audio/mp3")
    VoiceAsset(scene_id, duration_seconds=sp.duration_seconds, language="en-US",
               voice_name=result.provider, provider=AIProvider(result.provider),
               cost, latency, READY, storage_ref=uri, quality=0.9)
    service._asset_repo.create(asset)
```

Exceptions are logged per scene (`voice_generation_failed`) — the scene is
**not** marked `FAILED` here.

## 5. SUBTITLE_GENERATION

No gateways, no storage. Pure text transform per scene:

```python
srt = _narration_to_srt(sp.narration, sp.scene_number, sp.duration_seconds or 5)
scene.subtitle = srt            # one-entry SRT:
                                #   {n}
                                #   00:00:00,000 --> 00:00:{dur:02d},000
                                #   {narration}
service._scene_repo.update(scene)
```

## 6. RENDERING

Reads **only the database** (scenes + assets), never the storyboard package:

1. Group assets by `scene_id`.
2. Per scene, build a `SceneAssetManifest` picking the first asset of each
   type (`image`, `video`, `voice`, `subtitle`) via `_find_generated_asset`.
3. Assemble the `AssetManifest` (project id, manifests, total duration).
4. `CompositionBuilder().build(manifest, ExportProfile(), scene_durations)`
   → `CompositionDocument` (timeline, tracks, zoompan/xfade filters).
5. `RenderingPipeline().execute(composition, output_path, project_id=…)`
   where `output_path = {container.config.storage.local_path}/projects/{id}/final_video.mp4`.
6. Persist results into state:
   - `workflow_state.metadata.custom["final_video_path"]`
   - `workflow_state.metadata.custom["render_report"]`
   - on error: `workflow_state.metadata.custom["rendering_error"]`

## 7. THUMBNAIL

- Fetches image assets: `service._asset_repo.get_by_project(project.id, asset_type=AssetType.IMAGE)`.
- Takes the **first** image asset, wraps its `storage_ref` in a
  `ThumbnailAsset` (1920x1080, `is_default=True`, cost $0.00, READY).
- Writes `workflow_state.metadata.custom["thumbnail_uri"] = source.storage_ref`.

## 8. SEO

- Builds a prompt from `project.title` / `project.description`.
- If `container.llm_gateway` exists:
  `result = await container.llm_gateway.generate_json(prompt, use_flash=True)`
  → stored as `workflow_state.metadata.custom["seo"]`.
- Otherwise a deterministic fallback:
  `{title: project.title, description: …, tags: [slugified title]}`.
- SEO is the **final content step** (PUBLISHING is commented out).

---

## 9. End-to-end data flow

```
WorkflowState (in-memory)                 Database / Storage
─────────────────────────                 ──────────────────
storyboard.metadata ──┐
 "storyboard_package" │
        │             │      SCENE_PLANNING
        └────────────►│──────────────────► Scene rows (scenes table)
                      │
        ASSET_GENERATION
        sp.asset_type ───► Image/VideoGateway ──► Stock/AI provider
        sp.visual_plan ─► (prompt)                  │ bytes
                          StorageGateway.upload ◄───┘
                              │ URI
                              ├──► ImageAsset/VideoAsset rows
                              └──► scene.visual_type updated
        VOICE_GENERATION
        sp.narration ─────► VoiceGateway ──► MP3 bytes
                              ├──► StorageGateway (voice/scene_N.mp3)
                              └──► VoiceAsset rows
        SUBTITLE_GENERATION
        sp.narration ─────► _narration_to_srt ──► Scene.subtitle
        RENDERING            (reads scenes + assets from DB)
                              ├──► AssetManifest
                              ├──► CompositionBuilder → CompositionDocument
                              ├──► RenderingPipeline → final_video.mp4
                              └──► state.metadata.custom["final_video_path"]
        THUMBNAIL           (first image asset from DB)
                              ├──► ThumbnailAsset row
                              └──► state.metadata.custom["thumbnail_uri"]
        SEO                 (project title/desc + LLM)
                              └──► state.metadata.custom["seo"]
```

## 10. How this is tested

| Test file | Covers |
|---|---|
| `backend/tests/unit/test_asset_generation_flow.py` | SCENE_PLANNING → ASSET_GENERATION with mocked gateways + real gateway method-name guard |
| `backend/tests/unit/test_post_scene_planning_flow.py` | **All** steps from SCENE_PLANNING through SEO with a near-real `WorkflowState` (3 scenes, mocked gateways, mocked CompositionBuilder/RenderingPipeline/LLM) |
| `backend/tests/unit/test_rendering_flow.py` | RENDERING step wiring (manifest → builder → pipeline) |
| `backend/tests/unit/test_stock_client.py` | `_StockClient` HTTP behaviour (URLs, auth headers, Pexels→Pixabay→Unsplash fallback) with `httpx.MockTransport` |
| `backend/_test_stock_client.py` | Live connectivity script against real Pexels/Pixabay/Unsplash (needs keys in `.env`) |

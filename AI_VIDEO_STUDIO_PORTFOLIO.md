# AI Video Studio — Autonomous Short-Video Generation Platform

> Production-grade, end-to-end AI pipeline that turns a single prompt into a
> finished, publishable short-form video — script, storyboard, AI footage,
> voiceover, subtitles, thumbnail, and render — with no human in the loop.

| | |
|---|---|
| **Live app** | https://frontend-ten-pearl-78.vercel.app/login |
| **API** | https://ai-studio-api.fly.dev/health |
| **Repo** | github.com/Mayank-1997/try-faceless |
| **Stack** | Python · FastAPI · Next.js · LangGraph · Celery · Fly.io · Vercel |
| **Traction** | Videos generated on the platform have crossed **150K+ views** on Facebook and Instagram Reels |

---

## What it does

A creator enters a topic + creative direction (or picks a "direct cinematic"
mode for full prompt control). The platform then autonomously:

1. **Researches** the topic (multi-agent LangGraph workflow — router, planner,
   research agents, reducer)
2. **Writes** a retention-optimized script (hook → body → CTA)
3. **Storyboards** scenes with per-scene narration, camera, and visual direction
4. **Generates** AI video clips per scene via a provider abstraction
   (Kling v3 on fal.ai — Veo support built in behind a feature flag)
5. **Synthesizes** voiceover (Google TTS / Edge TTS) and subtitles (SRT)
6. **Renders** the final video with FFmpeg (multi-pass composition pipeline)
7. **Generates** SEO metadata and a thumbnail
8. **Delivers** a downloadable MP4 — and optionally publishes to YouTube

Every step is a tracked Celery task with persistent state, so a run survives
restarts, retries transient failures, and exposes live progress to the UI.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│  FRONTEND — Vercel (Next.js 14, React 18, TypeScript, Tailwind) │
│  Turborepo monorepo · typed SDK · React Query · Zustand auth    │
└──────────────────────────────┬──────────────────────────────────┘
                               │ HTTPS /api/v1
┌──────────────────────────────▼──────────────────────────────────┐
│  BACKEND — Fly.io (single machine, 2 GB, persistent volume)     │
│                                                                 │
│  FastAPI ── AuthMiddleware (JWT / API key) ── REST routers      │
│     │                                                           │
│  Celery worker + beat (supervisord) ── workflow_tasks.py        │
│     │         │                                                 │
│     │    Redis broker (Upstash, TLS)                            │
│     │                                                           │
│  LangGraph agent graphs ── LLM Gateway ── Gemini                │
│     │                                                           │
│  Provider registry ── Kling (fal.ai) · Veo · stock · TTS        │
│     │                                                           │
│  PostgreSQL (Neon) ── Alembic migrations ── ORM repositories    │
│  Local volume /app/storage ── generated media + checkpoints     │
└─────────────────────────────────────────────────────────────────┘
        │                    │                    │
   Neon Postgres        Upstash Redis      Grafana Cloud Loki
   (managed)            (broker+cache)     (centralized logs)
```

---

## Frontend

| Layer | Choice | Why |
|---|---|---|
| Framework | **Next.js 14 (App Router)** + React 18 + TypeScript | SSR-capable SPA, typed end-to-end |
| Monorepo | **Turborepo + pnpm workspaces** | Shared packages: `platform-sdk` (typed API client), `platform-kernel` (auth store, providers), design system, icons, shared hooks/utils/types |
| Data fetching | **TanStack React Query** | Caching, retries, background refetch for long-running job status |
| Auth state | **Zustand** (persisted) + JWT interceptor | Access/refresh token rotation handled transparently in the SDK |
| UI | **Tailwind CSS** + custom design-system package | Consistent component library across the app |
| API contract | Typed SDK generated against backend DTOs | Frontend can't drift from backend schemas silently |

The UI covers: auth (login/register), project creation (multi-step beat
editor, per-provider duration/beat logic), live workflow progress,
asset gallery, final-video preview + download, and platform publishing.

---

## Backend

| Layer | Choice | Notes |
|---|---|---|
| API | **FastAPI** (Python 3.12) | Async throughout (`asyncpg`, `httpx`, `aiofiles`) |
| ORM / DB | **SQLAlchemy 2.0 async** + **Alembic** | Clean layered architecture: `presentation → application → domain → persistence` |
| Database | **PostgreSQL (Neon)** | Managed serverless Postgres; projects, workflows, scenes, assets, scripts, research, prompt-execution logs |
| Background jobs | **Celery** worker + beat under **supervisord** | Long-running video pipeline never blocks HTTP requests |
| Queue / cache | **Redis (Upstash)** over TLS | Broker + result backend; `/0`-only compatible config |
| Auth | **JWT** (PyJWT) access + refresh tokens, bcrypt password hashing, API-key support in middleware | Token rotation on 401 handled client-side |
| Validation | **Pydantic v2** settings + DTOs | Per-clip prompt length validation, provider-aware constraints |
| Media | **FFmpeg** composition pipeline + MoviePy helpers | Multi-pass render: scenes → timeline → subtitles → final MP4 |
| Agent orchestration | **LangGraph** sub-workflows | Research (10+ agents), Script (8+), Storyboard (9+) — each a typed state machine over `WorkflowState` |
| LLM | **Gemini** via `langchain-google-genai` + provider gateway | Central `LLMGateway` with prompt execution logging to `prompt_executions` table |
| Video AI | **Kling v3 via fal.ai** behind provider registry | Feature-flagged (`USE_KLING`/`USE_VEO`); Veo path retained but disabled for cost control |
| Voice | Google Cloud TTS / Edge TTS | Scene narration → per-scene audio |
| Observability | **structlog** + **Langfuse** LLM tracing + **Grafana Cloud Loki** log shipping | Debugging wired into every layer — see below |

### Engineering details worth noting

- **Domain-driven layering** — entities, DTOs, repositories, and services are
  strictly separated; routers stay thin.
- **Provider abstraction** — video/voice/stock/image providers sit behind
  interfaces + a registry, so Kling/Veo/stock can be swapped by config, not code.
- **Cost control** — per-provider cost tracking (`COST_KLING_PER_SECOND`),
  paid-call deduplication (fixed a double-billing bug where polling re-queued
  fal.ai jobs), retry budgets, and feature flags to disable expensive providers.
- **Resumable workflows** — `WorkflowState` checkpoints persist after every
  step; hydration restores storyboard packages and asset manifests so a
  restarted worker continues instead of restarting.
- **Prompt engineering as code** — cinematic quality is enforced through
  structured prompt schemas (FIRST/THEN/FINALLY causal sequencing) rather than
  raw text, because models like Kling don't honor timestamped shot lists.

### Observability — debugging at every step

AI pipelines fail in non-obvious ways: a bad prompt, a provider 429, a
hydration bug, a render timeout. This platform is instrumented so any failure
can be traced end-to-end without SSH-ing into a box or guessing:

- **Langfuse LLM tracing** — every Gemini call is traced with the *rendered*
  prompt, the raw response, model, token counts, latency, and cost. When a
  video comes out wrong, you can see exactly what the model was asked and what
  it answered — prompt drift is visible, not inferred.
- **`prompt_executions` table** — the same data persisted in Postgres, so LLM
  history is queryable per project/run even without Langfuse access.
- **Grafana Cloud Loki** — all API, Celery worker, and beat logs ship to a
  centralized log store with structured fields (request IDs, job IDs, project
  IDs). One LogQL query answers "which step failed for project X" across
  services — no `flyctl logs` spelunking across restarts.
- **structlog structured logging** — every log line carries consistent fields,
  so Loki queries filter by project, workflow run, or step instead of grepping
  free text.
- **Step-level checkpoints** — each workflow step (research → script →
  storyboard → assets → voice → render → SEO) persists state and status, so
  the UI shows exactly where a run is and where it died.

**Why founders care:** observability is what turns "the AI did something
weird" into a 5-minute diagnosis instead of a day of reproduction. It also
makes cost attribution trivial — every dollar of LLM/video spend is tied to a
project and a prompt.

---

## Infrastructure — production grade

| Concern | Implementation |
|---|---|
| **Hosting** | Fly.io — single machine (`shared-cpu-1x`, 2 GB) running API + Celery worker + beat under supervisord (one box because the volume can't be shared) |
| **Persistence** | Fly volume mounted at `/app/storage` — generated videos and workflow checkpoints survive every deploy |
| **Frontend hosting** | Vercel — Next.js framework preset, `NEXT_PUBLIC_*` env baked at build, Turborepo-aware env tracking |
| **Database** | Neon serverless Postgres — connection pooling, TLS |
| **Secrets** | `flyctl secrets` — encrypted, never in git; `fly.toml` holds only non-sensitive config; secrets override `[env]` on conflict |
| **Health & uptime** | `/health` endpoint + Fly HTTP health checks (90s grace for migrations + supervisord boot); `auto_stop_machines = off` so the worker never sleeps |
| **Startup sequencing** | `init_db.py` (creates auth tables missing from migrations) → `alembic stamp head` → supervisord — deterministic boot on every deploy |
| **Deploys** | `flyctl deploy` from a Docker build with a hardened `.dockerignore` (build context cut from **6.1 GB → ~757 KB**) |
| **Logging** | Centralized via **Grafana Cloud Loki** — API, Celery worker, and beat logs with structured fields (request/job/project IDs), queryable in one place |
| **LLM observability** | **Langfuse** tracing (rendered prompt → response → tokens → cost → latency per call) + `prompt_executions` table for durable, queryable LLM history |
| **Security** | JWT auth on all protected routes, bcrypt hashing, CORS allowlist (exact Vercel origin), secrets out of VCS, no credentials in images or logs |
| **CI/CD hygiene** | Alembic migrations versioned; startup is idempotent (`create_all` + `stamp head`); rollback = redeploy previous image |

### Cost engineering (real numbers)

- A 12-second Kling v3 clip ≈ **$1.51** at ~$0.126/sec — tracked per project.
- Expensive-provider kill switch (`USE_VEO=false`, `USE_KLING=true`) prevents
  accidental paid calls during development and testing.
- Duplicate queue submissions eliminated — polling a fal.ai job no longer
  re-bills it.

---

## Why this is production grade

1. **Real users, real traffic** — deployed publicly, authenticated, and
   producing videos that have crossed **150K+ organic views**.
2. **Async by design** — video generation takes minutes; Celery + Redis +
   persisted checkpoints mean the API stays fast and jobs survive failures.
3. **Observable end-to-end** — Langfuse traces every LLM call (prompt →
   response → tokens → cost), Grafana Loki centralizes all service logs with
   structured IDs, and every workflow step checkpoints state — any failure is
   diagnosable in minutes, and every dollar of AI spend is attributable.
4. **Cost-safe** — provider feature flags, per-second cost metering, and
   idempotent paid calls protect the bill.
5. **Secure** — JWT access/refresh rotation, hashed passwords, encrypted
   secrets, strict CORS, no secrets in the repo or Docker context.
6. **Resilient deploys** — health-checked machines, deterministic boot
   (schema init → migrate → supervisord), persistent volume, fast rollback.
7. **Maintainable** — typed monorepo frontend, layered backend, provider
   registry, migrations, and docs (`docs/`, `AGENTS.md`, deploy runbooks).
8. **Deliberate AI design** — prompt schemas are engineered around what each
   model actually honors (causal prose, not fake timestamps), and quality is
   validated against retention metrics rather than vibes.

---

## Key files

| Area | Path |
|---|---|
| API entrypoint | `backend/src/presentation/main.py` |
| Workflow pipeline | `backend/src/infrastructure/tasks/workflow_tasks.py` |
| Agent graphs | `backend/src/ai/agents/{research,script,storyboard}/` |
| Provider registry | `backend/src/ai/providers/registry.py` + `kling.py`, `veo.py` |
| DB models | `backend/src/persistence/models/` |
| Frontend app | `frontend/apps/web/` |
| Typed API client | `frontend/packages/platform-sdk/` |
| Deploy config | `fly.toml`, `backend/Dockerfile.railway`, `backend/deploy/supervisord.conf` |
| Deploy docs | `docs/fly_deploy.md`, `docs/fly_config_explained.md` |

---

*Built and operated end-to-end: product, architecture, AI pipeline, frontend,
backend, infrastructure, deployment, and cost management.*

# 🎬 AI Video Studio

> **An autonomous AI-powered YouTube content studio.**
> Give it a topic — it researches, writes, storyboards, generates every visual and voice asset, renders the final video, optimizes SEO, and publishes it to YouTube. End to end, with minimal human interaction.

---

## ✨ What It Does

AI Video Studio is a **production-grade generative media platform** that turns a single topic or script into a complete, publish-ready long-form YouTube video. It orchestrates multiple specialized AI agents through a LangGraph state machine, tracks every token and dollar spent, persists everything in PostgreSQL, and renders cinema-quality output with FFmpeg.

```
Topic  →  Research  →  Script  →  Storyboard  →  Assets  →  Voice
      →  Subtitles  →  Render  →  Thumbnail  →  SEO  →  Publish
```

---

## 🚀 The Pipeline — Step by Step

| # | Stage | What happens under the hood |
|---|-------|------------------------------|
| 1 | **🔍 Research** | 10+ LangGraph agents crawl sources, extract facts, identify keywords, pain points, and audience hooks → a validated `ResearchPackage` |
| 2 | **✍️ Scripting** | 8 script agents write the hook, body, and CTA — with tone, pacing, and retention rules enforced by output validators and a quality evaluator |
| 3 | **🎞️ Storyboard** | 9 storyboard agents break the script into scenes with narration, camera direction, lighting, transitions, and visual-type decisions |
| 4 | **🧩 Scene Planning** | Storyboard package is compiled into `Scene` entities with durations and visual requirements |
| 5 | **🖼️ Asset Generation** | Per-scene images/videos generated via provider-agnostic gateways (Imagen, Veo, stock, AI) with budget, concurrency, and health management |
| 6 | **🗣️ Voice Generation** | TTS narration per scene (Google TTS / Edge TTS) synced to scene timing |
| 7 | **💬 Subtitles** | SRT subtitle files generated and aligned from narration text |
| 8 | **🎥 Rendering** | Multi-pass FFmpeg pipeline — timeline compilation, transitions, camera motion, image animation, audio mixing, subtitle burn-in → `final_video.mp4` |
| 9 | **🖼️ Thumbnail** | Best scene frame selected/composited as the video thumbnail |
| 10 | **📈 SEO** | AI-generated title, description, and tags optimized for discoverability |
| 11 | **📤 Publishing** *(optional)* | YouTube Data API upload with scheduling, metadata engine, and publishing reports |

Every stage runs as a **Celery task**, checkpoints its state, persists results to PostgreSQL, and emits events — so workflows are resumable, observable, and crash-safe.

---

## 🏗️ Architecture

Built on **Clean Architecture + Domain-Driven Design**, with strict layer separation:

```mermaid
flowchart TB
    subgraph Client["🖥️ Client"]
        FE["Next.js 14 Dashboard<br/>(TypeScript · Tailwind · Shadcn)"]
    end

    subgraph API["⚡ FastAPI Backend"]
        direction TB
        PRES["Presentation<br/>Routers · Auth · Middleware"]
        APP["Application<br/>Services · DTOs · DI Container"]
        DOMAIN["Domain<br/>Entities · Value Objects · Interfaces"]
        PERSIST["Persistence<br/>SQLAlchemy · Repositories · Alembic"]
        PRES --> APP --> DOMAIN
        APP --> PERSIST
    end

    subgraph ORCH["🤖 Orchestration"]
        LANG["LangGraph Workflow Engine<br/>State machine · Checkpoints · Retry policies"]
        CELERY["Celery Workers + Beat<br/>Async task queue"]
        LANG --> CELERY
    end

    subgraph AI["🧠 AI Layer"]
        GW["Gateways<br/>LLM · Image · Video · Voice"]
        PROV["Providers<br/>Gemini · Imagen · Veo · TTS"]
        PROMPTS["Prompt Manager<br/>Versioned templates"]
        GW --> PROV
        GW --> PROMPTS
    end

    subgraph MEDIA["🎬 Media Pipeline"]
        COMP["Composition Engine<br/>Timeline · Transitions · Audio Mix"]
        FF["FFmpeg Renderer<br/>Multi-pass rendering"]
        COMP --> FF
    end

    subgraph DATA["🗄️ Data & Infra"]
        PG[("PostgreSQL 16<br/>Projects · Scenes · Assets · Jobs")]
        RD[("Redis 7<br/>Broker · Cache · Results")]
        ST["Storage Gateway<br/>Local FS / S3-ready"]
        YT["YouTube Data API<br/>Publishing & Analytics"]
    end

    FE -->|REST / WebSocket| PRES
    PRES --> APP
    LANG --> APP
    CELERY --> LANG
    GW --> AI
    COMP --> GW
    FF --> ST
    PERSIST --> PG
    CELERY --> RD
    APP --> YT
```

### Key Design Decisions

- **🔀 Provider-Agnostic AI Gateways** — Agents never call providers directly. `Agent → LLM Gateway → Provider Registry → Gemini`. Swap providers via config; automatic fallback, retries, and cost tracking included.
- **📦 Strongly-Typed `WorkflowState`** — Every LangGraph node receives/returns a validated Pydantic model, not dicts. Type-safe, self-documenting pipeline state.
- **🧩 Composable Agents** — Each AI agent runs a full lifecycle: *initialize → prompt → generate → validate output → quality-score → store artifacts → emit events*.
- **💰 Cost & Token Observability** — Every LLM call, image, video second, and TTS character is metered per project/user/provider (`cost_records`, `token_usage_records`, `prompt_executions`).
- **🔁 Resilient Execution** — Exponential-backoff retry policies, LangGraph checkpoints, Celery task retries, soft-deletes, and audit logging throughout.
- **🧱 Extensible by Design** — Repository pattern, specification queries, Unit of Work, abstract storage/rendering gateways — S3, GCS, or new AI providers drop in without touching domain code.

---

## 🛠️ Tech Stack

| Layer | Technologies |
|-------|-------------|
| **Backend** | Python 3.12 · FastAPI · Pydantic v2 · SQLAlchemy 2 (async) |
| **Orchestration** | LangGraph · Celery · Redis |
| **AI Providers** | Google Gemini 2.5 · Imagen 3 · Veo · Google/Edge TTS |
| **Video** | FFmpeg (multi-pass composition pipeline) |
| **Database** | PostgreSQL 16 · Alembic migrations |
| **Frontend** | Next.js 14 (App Router) · React 18 · TypeScript · Tailwind · pnpm monorepo |
| **Infra** | Docker Compose · Local/S3 storage abstraction |
| **Auth** | JWT · RBAC · API keys · Sessions · Audit logging |

---

## 📁 Project Structure

```
youtube_automation/
├── backend/
│   ├── src/
│   │   ├── ai/              # LangGraph agent graphs (research, script,
│   │   │                    #   storyboard) + LLM/image/video/voice gateways
│   │   ├── application/     # DI container, services, DTOs, cost/token trackers
│   │   ├── composition/     # FFmpeg video composition (builder, pipeline, renderer)
│   │   ├── core/            # Config, enums, interfaces, exceptions
│   │   ├── domain/          # Entities & repository contracts (DDD)
│   │   ├── generation/      # Asset manifest & generation executor
│   │   ├── infrastructure/  # Celery tasks, DB engine, storage gateway
│   │   ├── persistence/     # SQLAlchemy models & repositories, Alembic
│   │   ├── presentation/    # FastAPI routers & middleware
│   │   └── workflow/        # WorkflowEngine, state, graph builder
│   ├── prompts/             # Versioned LLM prompt templates
│   ├── alembic/             # Database migrations
│   └── tests/               # Unit, integration & API tests
├── frontend/
│   ├── apps/web/            # Next.js dashboard
│   └── packages/            # platform-sdk, platform-kernel, icons
├── docs/                    # Deep-dive architecture docs per subsystem
├── storage/                 # Generated projects, assets & outputs
└── docker-compose.yml
```

---

## ⚡ Quick Start

```bash
# 1. Configure environment
cp .env.example .env          # add GEMINI_API_KEY, YouTube credentials, etc.

# 2. Launch the full stack (API + workers + DB + Redis + Web)
docker compose up -d

# 3. Apply database migrations
docker compose exec api alembic upgrade head

# → API:      http://localhost:8000/docs
# → Frontend: http://localhost:3000
```

<details>
<summary><b>Local debug mode</b> (FastAPI + Celery on host, Postgres/Redis in Docker)</summary>

```powershell
docker compose up -d postgres redis
docker compose stop api celery_worker celery_beat

# Celery worker (Windows requires solo pool)
& "backend/.venv/Scripts/python.exe" -m celery -A src.infrastructure.tasks.celery_app worker --pool=solo --loglevel=INFO

# API server
cd backend && uvicorn src.presentation.main:app --reload
```

See [AGENTS.md](AGENTS.md) for the full debugging guide and [docs/](docs/) for per-subsystem architecture deep dives.
</details>

---

## 📊 By the Numbers

| Metric | Value |
|--------|-------|
| AI agents across pipelines | **40+** specialized agents |
| Workflow steps per video | **11** orchestrated stages |
| Test coverage areas | **1,000+ unit tests** |
| Architecture layers | **9** (Clean Architecture + DDD) |
| AI providers supported | **6+** (registry-based, pluggable) |
| Cost dimensions tracked | Tokens · USD · latency · per-provider |

---

## 📚 Documentation

- [Architecture Overview](docs/architecture.md) — layers, gateways, sequences
- [Database Schema](docs/DATABASE_SCHEMA.md) — full ERD & table reference
- [Composition Pipeline](docs/composition_architecture.md) — FFmpeg rendering
- [Storyboard System](docs/storyboard_architecture.md) — scene-planning agents
- [Orchestration](docs/orchestration_architecture.md) — LangGraph engine
- [Generation Platform](docs/generation_architecture.md) — asset generation
- [Workflow Pipeline](WORKFLOW_ARCHITECTURE.md) — end-to-end task flow

---

<p align="center">
  <b>Built with ❤️ — FastAPI · LangGraph · Celery · FFmpeg · Gemini</b>
</p>

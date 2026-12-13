# 🎬 AI Video Studio

> **An autonomous AI-powered YouTube content studio.**
>
> Give it a topic — it researches the web, writes the script, plans every scene, generates all visuals and voiceovers, renders the final video, writes SEO metadata, and publishes it to YouTube. **End to end. With minimal human interaction.**

---

## 🌟 What Is This?

AI Video Studio is a **production-grade generative media platform** — think of it as hiring an entire YouTube production team that works while you sleep.

Instead of a single AI call, it runs a **team of 40+ specialized AI agents** organized into pipelines, coordinated by a state-machine orchestrator, powered by a pluggable multi-provider AI layer, rendered frame-by-frame with FFmpeg, and monitored down to the last token and cent spent.

```
You type a topic ──► 🎬 Finished YouTube video (uploaded, SEO-optimized)
```

---

## 🛤️ The Journey — How a Video Gets Made

This is what happens after you submit a topic. Every stage is a checkpointed, resumable, observable pipeline step:

```mermaid
flowchart LR
    A["💡<br/><b>You give a topic</b><br/><i>or an existing script</i>"] --> B
    B["🔍<br/><b>Research Team</b><br/><i>10+ agents crawl sources,<br/>extract facts & hooks</i>"] --> C
    C["✍️<br/><b>Scriptwriters</b><br/><i>8 agents craft hook,<br/>body & CTA</i>"] --> D
    D["🎞️<br/><b>Directors</b><br/><i>9 agents plan scenes,<br/>camera & pacing</i>"] --> E
    E["🖼️<br/><b>Art Department</b><br/><i>generate images &<br/>video clips per scene</i>"] --> F
    F["🗣️<br/><b>Voice Team</b><br/><i>TTS narration synced<br/>to scene timing</i>"] --> G
    G["💬<br/><b>Subtitlers</b><br/><i>SRT captions aligned<br/>to narration</i>"] --> H
    H["🎥<br/><b>Editors</b><br/><i>FFmpeg renders the<br/>final video frame-by-frame</i>"] --> I
    I["🖼️<br/><b>Thumbnail Artist</b><br/><i>picks the perfect<br/>thumbnail frame</i>"] --> J
    J["📈<br/><b>SEO Specialist</b><br/><i>AI-written title,<br/>description & tags</i>"] --> K
    K["📤<br/><b>Publisher</b><br/><i>uploads to YouTube<br/>(optional)</i>"]

    style A fill:#1f4e78,color:#fff
    style K fill:#187744,color:#fff
```

| Stage | What the AI actually does |
|-------|---------------------------|
| 🔍 **Research** | 10+ agents discover sources, verify facts, extract keywords, pain points, and audience hooks → a validated research package |
| ✍️ **Scripting** | 8 agents write the hook, body, and call-to-action — tone, pacing, and retention rules enforced by validators and a quality scorer |
| 🎞️ **Storyboard** | 9 agents decompose the script into scenes with narration, camera direction, lighting, transitions, and visual-type decisions |
| 🧩 **Scene Planning** | Storyboard compiled into scene entities with durations and per-scene visual requirements |
| 🖼️ **Asset Generation** | Per-scene images/videos via provider-agnostic gateways (Imagen, Veo, stock footage, generative AI) with budget caps, concurrency limits, and provider health monitoring |
| 🗣️ **Voice** | TTS narration per scene (Google TTS / Edge TTS) timed to scene boundaries |
| 💬 **Subtitles** | SRT files generated and aligned from narration text |
| 🎥 **Rendering** | Multi-pass FFmpeg pipeline — timeline compilation, transitions, camera motion, Ken Burns image animation, audio mixing, subtitle burn-in → `final_video.mp4` |
| 🖼️ **Thumbnail** | Best scene frame selected and composed as the video thumbnail |
| 📈 **SEO** | AI-generated title, description, and tags optimized for YouTube discoverability |
| 📤 **Publishing** | YouTube Data API upload with scheduling, metadata engine, and publishing reports |

---

## 🏗️ Under the Hood — System Architecture

The platform follows **Clean Architecture + Domain-Driven Design** with nine strict layers. Dependencies point inward only — domain logic never depends on infrastructure.

```mermaid
flowchart TB
    subgraph EXT["🌐 Outside World"]
        FE["🖥️ Next.js Dashboard<br/><i>TypeScript · Tailwind · Shadcn UI</i>"]
        YT["▶️ YouTube Data API"]
        GEMINI["🧠 Google Gemini / Imagen / Veo / TTS"]
    end

    subgraph SYS["⚙️ AI Video Studio — FastAPI Backend"]
        direction TB

        subgraph L1["Presentation Layer"]
            API["REST API · JWT Auth · RBAC<br/>Middleware · Exception Handlers"]
        end

        subgraph L2["Application Layer"]
            SVC["Services · DTOs · DI Container<br/>Cost Tracker · Token Tracker · Event Bus"]
        end

        subgraph L3["AI & Workflow Layer"]
            WF["LangGraph Workflow Engine<br/><i>state machine · checkpoints · retries</i>"]
            AG["Agent Framework<br/><i>prompt → generate → validate → score</i>"]
            GW["AI Gateways<br/><i>LLM · Image · Video · Voice</i>"]
            WF --> AG --> GW
        end

        subgraph L4["Media & Domain Layer"]
            COMP["Composition Engine → FFmpeg Renderer"]
            DOM["Domain Entities<br/><i>Project · Scene · Asset · Workflow · Job</i>"]
        end

        subgraph L5["Infrastructure Layer"]
            DB[("PostgreSQL 16")]
            CACHE[("Redis 7<br/><i>broker · cache · results</i>")]
            CELERY["Celery Workers + Beat"]
            STORE["Storage Gateway<br/><i>local FS / S3-ready</i>"]
            OBS["Metrics · Audit · Correlation IDs"]
        end

        API --> SVC
        SVC --> WF
        SVC --> DOM
        WF --> CELERY
        COMP --> STORE
        DOM --> DB
        CELERY --> CACHE
    end

    FE -->|HTTPS| API
    GW -->|HTTPS| GEMINI
    SVC -->|OAuth| YT
```

### 🧩 Core Architectural Decisions

| Decision | Why it matters |
|----------|----------------|
| **🔀 Gateway Pattern for AI** | Agents never touch providers directly: `Agent → LLM Gateway → Provider Registry → Gemini`. Swap providers via config — no agent code changes. Automatic fallback, retries, and cost tracking built in. |
| **📦 Strongly-typed `WorkflowState`** | Every pipeline node receives/returns a validated Pydantic model — not raw dicts. Type-safe, self-documenting, IDE-friendly orchestration state. |
| **🧠 Composable Agent Lifecycle** | Each agent runs: *initialize → render prompt → call AI → validate output → quality-score → store artifacts → emit events*. Consistent, testable, observable. |
| **💰 Cost & Token Observability** | Every LLM token, image, video-second, and TTS character is metered per project/user/provider — persisted in `cost_records`, `token_usage_records`, `prompt_executions`. |
| **🔁 Resilience** | Exponential-backoff retry policies, LangGraph checkpoints, Celery retries, soft deletes, and immutable audit logs. Pipelines resume mid-flight after crashes. |
| **🧱 Extensibility** | Repository pattern + specification queries + Unit of Work. S3, GCS, or a new AI provider drops in without touching domain code. |
| **🔐 Security** | JWT auth, RBAC roles/permissions, API keys with scopes, session tracking, bcrypt passwords, and full audit logging from day one. |

---

## 🛠️ Tech Stack

| Layer | Technologies |
|-------|-------------|
| **Backend** | Python 3.12 · FastAPI · Pydantic v2 · SQLAlchemy 2 (async/asyncpg) |
| **Orchestration** | LangGraph state machines · Celery workers/beat · Redis broker |
| **AI Providers** | Google Gemini 2.5 Pro/Flash · Imagen 3 · Veo · Google TTS · Edge TTS |
| **Video** | FFmpeg — custom multi-pass composition pipeline |
| **Database** | PostgreSQL 16 · Alembic migrations · 15+ domain tables |
| **Frontend** | Next.js 14 (App Router) · React 18 · TypeScript · Tailwind · pnpm monorepo |
| **Infra** | Docker Compose · local/S3 storage abstraction |
| **Auth** | JWT · RBAC · API keys · sessions · audit logging |

---

## 📁 Project Structure

```
youtube_automation/
├── backend/
│   ├── src/
│   │   ├── ai/                  # 🧠 LangGraph agent graphs
│   │   │   ├── agents/          #   research (10+), script (8), storyboard (9)
│   │   │   ├── gateway/         #   LLM · Image · Video · Voice gateways
│   │   │   └── providers/       #   Gemini · Imagen · Veo · TTS implementations
│   │   ├── application/         # ⚙️ DI container, services, DTOs,
│   │   │                        #    cost/token trackers, event bus
│   │   ├── composition/         # 🎬 FFmpeg pipeline (builder, renderer, timeline)
│   │   ├── core/                # 🔧 Config, enums, interfaces, exceptions
│   │   ├── domain/              # 📦 Entities & repository contracts (DDD)
│   │   ├── generation/          # 🖼️ Asset manifest & generation executor
│   │   ├── infrastructure/      # 🗄️ Celery tasks, DB engine, storage gateway
│   │   ├── persistence/         # 💾 SQLAlchemy models, repositories, Alembic
│   │   ├── presentation/        # 🌐 FastAPI routers & middleware
│   │   └── workflow/            # 🤖 WorkflowEngine, state, graph builder
│   ├── prompts/                 # 📝 Versioned LLM prompt templates
│   ├── alembic/                 # Database migrations
│   └── tests/                   # ✅ 1,600+ unit/integration tests
├── frontend/
│   ├── apps/web/                # 📊 Next.js dashboard
│   └── packages/                # platform-sdk · platform-kernel · icons
├── docs/                        # 📚 Deep-dive docs per subsystem
├── storage/                     # Generated projects, assets & outputs
└── docker-compose.yml           # 🐳 One-command full stack
```

---

## ⚡ Quick Start

```bash
# 1. Configure environment
cp .env.example .env          # add GEMINI_API_KEY, YouTube credentials, etc.

# 2. Launch the full stack — API + workers + DB + Redis + Web UI
docker compose up -d

# 3. Apply database migrations
docker compose exec api alembic upgrade head

# → API docs:    http://localhost:8000/docs
# → Dashboard:   http://localhost:3000
```

<details>
<summary><b>🛠️ Local debug mode</b> — FastAPI + Celery on host, Postgres/Redis in Docker</summary>

```powershell
docker compose up -d postgres redis
docker compose stop api celery_worker celery_beat

# Celery worker (Windows requires solo pool)
& "backend/.venv/Scripts/python.exe" -m celery -A src.infrastructure.tasks.celery_app worker --pool=solo --loglevel=INFO

# API server
cd backend && uvicorn src.presentation.main:app --reload
```

Full debugging guide in [AGENTS.md](AGENTS.md).
</details>

---

## 📊 By the Numbers

| Metric | Value |
|--------|-------|
| 🤖 Specialized AI agents | **40+** across research, script, storyboard & generation |
| 🎬 Pipeline stages per video | **11** checkpointed, resumable steps |
| ✅ Automated tests | **1,650+** (verified via `pytest --collect-only`) |
| 🧱 Architecture layers | **9** — Clean Architecture + DDD |
| 🔌 AI providers | **6+** — pluggable via registry |
| 💰 Cost dimensions tracked | Tokens · USD · latency · per-provider |
| 🗄️ Domain tables | **15+** with full migration history |

---

## 📚 Documentation

| Doc | Contents |
|-----|----------|
| [Architecture](docs/architecture.md) | Layers, gateways, class & sequence diagrams |
| [Database Schema](docs/DATABASE_SCHEMA.md) | Full ERD & table reference |
| [Composition Pipeline](docs/composition_architecture.md) | FFmpeg rendering deep dive |
| [Storyboard System](docs/storyboard_architecture.md) | Scene-planning agent details |
| [Orchestration](docs/orchestration_architecture.md) | LangGraph engine internals |
| [Generation Platform](docs/generation_architecture.md) | Asset generation strategies |
| [Workflow Pipeline](WORKFLOW_ARCHITECTURE.md) | End-to-end Celery task flow |
| [AGENTS.md](AGENTS.md) | Developer onboarding & debugging guide |

---

<p align="center">
  <b>⚡ FastAPI · 🧠 LangGraph · 🐍 Celery · 🎬 FFmpeg · 💎 Gemini</b>
</p>

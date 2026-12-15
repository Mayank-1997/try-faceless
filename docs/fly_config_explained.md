# fly.toml vs Fly Secrets — what's what and which one matters

> Short version: `fly.toml` is the **config file** (checked into git, safe to share).
> Secrets are **passwords/keys** stored on Fly's servers (never committed).
> The running app reads **both**. Secrets override anything in fly.toml.

---

## 1. What is `fly.toml`?

It is a **plain-text configuration file** for Fly.io. It lives at the
repo root and **is committed to git**. When you run
`flyctl deploy`, Fly reads it to know *how* to build and run your app.

It contains things that are **safe for everyone to see**:

| Section | What it does |
|---|---|
| `app = "ai-studio-api"` | The name of your Fly app (your "server") |
| `primary_region = "sin"` | Runs in Singapore (closest to you/India) |
| `[build] dockerfile = ...` | Which Dockerfile builds your container |
| `[env]` | **Non-secret** environment variables: ports, flags, paths |
| `[http_service]` | Which port Fly's proxy forwards to (`8000`), health checks (`/health`), `auto_stop_machines = "off"` (don't let the machine sleep — your Celery worker lives inside it) |
| `[[vm]]` | Machine size: 1 shared CPU, 2 GB RAM (ffmpeg + API + Celery share it) |
| `[[mounts]]` | The persistent disk (`aivideo_data`) mounted at `/app/storage` — generated videos survive redeploys |

Think of it like the **spec sheet** of your server.

### Important: `[env]` inside fly.toml is NOT secrets

`fly.toml`'s `[env]` block holds non-sensitive values:
`APP_ENV`, `PORT`, `STORAGE_TYPE`, `USE_VEO`, `USE_KLING`, `CORS_ORIGINS`, etc.
These are committed to GitHub. **Never put a real API key or password here.**

---

## 2. What are Fly Secrets?

Secrets are **sensitive values** (database password, API keys, JWT signing
key) stored **encrypted on Fly's infrastructure**, linked to your app —
not to a file. They are injected into the container as environment
variables at runtime.

Set them with:

```powershell
flyctl secrets set KEY="value" -a ai-studio-api
# or bulk-import from a local file (values never enter chat/history):
flyctl secrets import --stage -a ai-studio-api < secrets.txt
```

List names only (values are never shown):

```powershell
flyctl secrets list -a ai-studio-api
```

Your app currently uses secrets like:

- `DATABASE_URL` — Neon Postgres connection string (contains password)
- `JWT_SECRET_KEY` — signs login tokens
- `GEMINI_API_KEY`, `FAL_KEY` — paid AI provider keys
- `REDIS_HOST` / `REDIS_PORT` / `REDIS_PASSWORD`, `CELERY_*` — Upstash queue
- `CORS_ORIGINS` — currently the **Vercel frontend URL**
- `LANGFUSE_*`, `LOKI_*` — observability
- stock photo API keys, `COST_KLING_PER_SECOND`, etc.

---

## 3. Which one does the app actually use?

**Both.** Python reads environment variables at startup. Fly builds that
environment from two sources:

1. `[env]` block in `fly.toml` — static, in the repo
2. Secrets set via `flyctl secrets` — encrypted, on Fly's side

**If the same variable exists in both, the secret wins.**
Example: `CORS_ORIGINS` is in `fly.toml` as `http://localhost:3000`, but
you also set it as a secret with your Vercel URL — the Vercel URL is what
the app actually sees.

**Changing a secret restarts the machine** (your app reboots and picks
up the new value). Changing `fly.toml` only takes effect on the next
`flyctl deploy`.

---

## 4. Where the frontend fits (Vercel)

| Piece | Lives on | File/config | Holds |
|---|---|---|---|
| Backend code + API | Fly.io | `fly.toml` + secrets | `[env]` flags, secrets |
| Frontend (Next.js) | Vercel | Vercel dashboard env vars | `NEXT_PUBLIC_API_BASE_URL=https://ai-studio-api.fly.dev/api/v1` |

`NEXT_PUBLIC_*` variables are **baked into the frontend bundle at build
time** — you must redeploy Vercel after changing them.

Your Vercel frontend calls your Fly backend at
`https://ai-studio-api.fly.dev/api/v1`. `CORS_ORIGINS` on Fly must
contain the exact Vercel URL, no trailing slash.

---

## 5. Quick reference — "where do I change X?"

| You want to... | Go to |
|---|---|
| Change machine size / region / ports / health check / mounts | `fly.toml` → `flyctl deploy` |
| Toggle Kling vs Veo | `fly.toml` `[env]` `USE_KLING`/`USE_VEO` (or secret) |
| Change DB password, API keys, JWT secret, CORS URL | `flyctl secrets set ... -a ai-studio-api` |
| Point the website at a different backend | Vercel env var `NEXT_PUBLIC_API_BASE_URL` → redeploy |
| See if the app is running | `flyctl status -a ai-studio-api` / `flyctl logs -a ai-studio-api` |
| Wake a stopped machine | `flyctl machine start <id> -a ai-studio-api` |

---

## 6. Security rules to remember

1. **Never commit secrets** to git — no `DATABASE_URL`, keys, or JWT
   secrets in `fly.toml`, `.env` (that's gitignored), or docs.
2. **Never paste secret values in chat.** Use `flyctl secrets set` locally
   or `flyctl secrets import` from a file.
3. The Neon and Upstash credentials pasted earlier in this project were
   exposed — rotate them in their dashboards, then update the Fly secrets.
4. `fly.toml` is safe to share/commit; secrets list shows **names only**.

---

## 7. One-line mental model

> `fly.toml` = "how to build and run the app" (public, in git).
> Fly Secrets = "the private keys the app needs at runtime" (encrypted,
> on Fly). App reads both; secrets win on conflict.

Related: `docs/fly_deploy.md` — step-by-step deploy runbook.
`backend/deploy/supervisord.conf` — runs API + Celery worker + beat
inside the single Fly machine.
`backend/Dockerfile.railway` — builds the container `fly.toml` points at.
`frontend/turbo.json` — tracks `NEXT_PUBLIC_*` vars for Vercel builds.
`.env` / `.env.example` — **local dev only**; production uses Fly secrets.
`docker-compose.yml` — local Docker stack, unrelated to Fly/Vercel.
Vercel env vars — frontend config, unrelated to Fly.

---

*If fly.toml and a secret disagree, the secret wins. If the app is broken,
check `flyctl status` and `flyctl logs` first — most 500/401 issues are
stopped machines, wrong CORS secret, or stale Vercel env vars.*

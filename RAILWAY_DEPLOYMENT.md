# Railway Deployment Guide — AI Video Studio

This guide walks you through deploying the complete backend to Railway with managed Redis and Neon PostgreSQL.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────┐
│                    Vercel (Free)                         │
│                  Next.js Frontend                        │
└────────────────────┬────────────────────────────────────┘
                     │ HTTPS
┌────────────────────▼────────────────────────────────────┐
│                   Railway ($5 credit)                    │
│  ┌──────────────────────────────────────────────────┐   │
│  │  Single Service (Docker)                         │   │
│  │  ├─ FastAPI (uvicorn)                            │   │
│  │  ├─ Celery Worker (--pool=solo)                  │   │
│  │  └─ Celery Beat                                   │   │
│  │  Volume: /app/storage (5GB)                       │   │
│  └──────────────────────────────────────────────────┘   │
│                                                         │
│  ┌──────────────────┐  ┌──────────────────┐            │
│  │ Railway Redis    │  │ Neon Postgres    │            │
│  │ (Managed, $5/mo) │  │ (Free Tier)      │            │
│  │ No cmd limits    │  │ 0.5GB storage    │            │
│  └──────────────────┘  └──────────────────┘            │
└─────────────────────────────────────────────────────────┘
```

---

## Prerequisites

- [ ] Railway account ([railway.app](https://railway.app))
- [ ] Neon account ([neon.tech](https://neon.tech)) for PostgreSQL
- [ ] GitHub repository with your code pushed
- [ ] API keys: Gemini, FAL (Kling), stock media, Langfuse, Loki

---

## Step 1: Set Up Neon PostgreSQL (Free)

1. Go to [neon.tech](https://neon.tech) → **Sign Up**
2. **New Project** → name it `ai-video-studio`
3. Copy the **connection string**:
   ```
   postgresql://user:password@ep-xxx.aws.neon.tech/dbname
   ```
4. Save this for Railway env vars (Step 4)

**Free tier limits:**
- 0.5GB storage
- 190 compute hours/month
- Sleeps after 5min inactivity (adds ~1s latency on first request)

---

## Step 2: Deploy to Railway

### 2.1 Create Railway Project

1. Go to [railway.app](https://railway.app) → **New Project**
2. **Deploy from GitHub repo** → select your repository
3. Railway will auto-detect `railway.toml` and use `backend/Dockerfile.railway`

### 2.2 Add Railway Redis (Managed)

1. In your Railway project → **+ New** → **Redis**
2. Railway automatically:
   - Creates a Redis instance
   - Sets `REDIS_URL` environment variable
   - Connects it to your app via internal network
3. **Cost**: ~$5/month (covered by $5 free credit for first month)

### 2.3 Add Volume for Storage

1. In your Railway project → **Volumes** → **New Volume**
2. **Mount path**: `/app/storage`
3. **Size**: 5GB (adjust based on video storage needs)
4. This persists generated videos across deployments

### 2.4 Configure Resources

1. Go to your app service → **Settings** → **Resources**
2. **Memory**: 2GB (minimum for FFmpeg + Celery + API)
3. **CPU**: 1 vCPU (shared is fine)

---

## Step 3: Set Environment Variables

Go to your Railway app → **Variables** tab. Add these variables:

### Application Settings
```env
APP_NAME=AI Video Studio
APP_ENV=production
APP_DEBUG=false
APP_HOST=0.0.0.0
APP_PORT=8000
APP_LOG_LEVEL=INFO
APP_API_PREFIX=/api/v1
```

### Security
```env
JWT_SECRET_KEY=<generate-random-64-char-string>
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30
JWT_REFRESH_TOKEN_EXPIRE_DAYS=7
```

### Database (Neon)
```env
DATABASE_URL=postgresql+asyncpg://<neon-user>:<neon-password>@<neon-host>:5432/<neon-db>
DATABASE_POOL_SIZE=10
DATABASE_MAX_OVERFLOW=20
DATABASE_ECHO=false
```

### Redis (Railway Managed — auto-set by Railway)
```env
# Railway automatically sets REDIS_URL when you add the Redis plugin
# Use Railway's internal hostname (no TLS needed)
REDIS_HOST=<railway-redis-internal-host>
REDIS_PORT=6379
REDIS_DB=0
REDIS_PASSWORD=<railway-redis-password>
REDIS_USE_TLS=false
REDIS_URL=redis://<railway-redis-host>:6379/0

# Celery uses Railway Redis (no command limits)
CELERY_BROKER_URL=redis://<railway-redis-host>:6379/0
CELERY_RESULT_BACKEND=redis://<railway-redis-host>:6379/0
CELERY_TASK_SOFT_TIME_LIMIT=3600
CELERY_TASK_TIME_LIMIT=3900
CELERY_WORKER_CONCURRENCY=4
CELERY_WORKER_PREFETCH_MULTIPLIER=1
```

### AI Providers
```env
GEMINI_API_KEY=<your-gemini-api-key>
GEMINI_PRO_MODEL=gemini-2.5-pro
GEMINI_FLASH_MODEL=gemini-2.5-flash
GEMINI_MAX_RETRIES=3
GEMINI_REQUEST_TIMEOUT=120

USE_VEO=false
GOOGLE_VEO_API_KEY=
GOOGLE_VEO_MODEL=veo-3.1-fast-generate-preview
GOOGLE_VEO_MAX_RETRIES=2
GOOGLE_VEO_REQUEST_TIMEOUT=600

USE_KLING=true
FAL_KEY=<your-fal-key>
KLING_ENDPOINT=fal-ai/kling-video/v3/standard
KLING_MODEL=kling-v3-standard
KLING_MAX_RETRIES=2
KLING_REQUEST_TIMEOUT=600
KLING_GENERATE_AUDIO=true
NEXT_PUBLIC_VIDEO_PROVIDER=kling

GOOGLE_IMAGEN_API_KEY=
GOOGLE_IMAGEN_MODEL=imagen-3.0
GOOGLE_IMAGEN_MAX_RETRIES=3
GOOGLE_IMAGEN_REQUEST_TIMEOUT=120

GOOGLE_TTS_API_KEY=
GOOGLE_TTS_LANGUAGE=en-US
GOOGLE_TTS_VOICE=en-US-Studio-Q
GOOGLE_TTS_MAX_RETRIES=3
GOOGLE_TTS_REQUEST_TIMEOUT=60
```

### Storage (Railway Volume)
```env
STORAGE_TYPE=local
STORAGE_LOCAL_PATH=/app/storage
```

### FFmpeg
```env
FFMPEG_PATH=ffmpeg
FFPROBE_PATH=ffprobe
FFMPEG_THREADS=4
FFMPEG_PRESET=medium
FFMPEG_CRF=23
```

### CORS (Frontend Domain)
```env
CORS_ORIGINS=https://<your-frontend>.vercel.app
```

### Rate Limiting
```env
RATE_LIMIT_ENABLED=true
RATE_LIMIT_DEFAULT=100/minute
RATE_LIMIT_AI_ENDPOINTS=10/minute
```

### Cost Tracking
```env
COST_GEMINI_PRO_INPUT_PER_1K=0.00125
COST_GEMINI_PRO_OUTPUT_PER_1K=0.005
COST_GEMINI_FLASH_INPUT_PER_1K=0.0003
COST_GEMINI_FLASH_OUTPUT_PER_1K=0.0015
COST_VEO_PER_SECOND=0.10
COST_KLING_PER_SECOND=0.126
COST_IMAGEN_PER_IMAGE=0.04
COST_TTS_PER_1K_CHARS=0.016
```

### Observability (Optional)
```env
LANGFUSE_ENABLED=true
LANGFUSE_HOST=https://cloud.langfuse.com
LANGFUSE_PUBLIC_KEY=<your-langfuse-public-key>
LANGFUSE_SECRET_KEY=<your-langfuse-secret-key>
LANGFUSE_RELEASE=0.1.0

LOKI_ENABLED=true
LOKI_URL=https://logs-prod-028.grafana.net
LOKI_USER=<your-loki-user-id>
LOKI_API_KEY=<your-loki-api-key>
```

---

## Step 4: Deploy Frontend to Vercel (Free)

1. Go to [vercel.com](https://vercel.com) → **Import Project**
2. Select your GitHub repository
3. **Root directory**: `frontend`
4. **Framework**: Next.js (auto-detected)
5. **Environment variables**:
   ```env
   NEXT_PUBLIC_API_BASE_URL=https://<your-railway-app>.up.railway.app/api/v1
   NEXT_PUBLIC_VIDEO_PROVIDER=kling
   ```
6. **Deploy** → get your Vercel URL (e.g., `https://your-app.vercel.app`)

---

## Step 5: Update CORS on Railway

After Vercel deployment, update Railway env var:

```env
CORS_ORIGINS=https://your-app.vercel.app
```

Railway will auto-restart the app with the new CORS setting.

---

## Step 6: Verify Deployment

### 6.1 Check Health Endpoint

```bash
curl https://<your-railway-app>.up.railway.app/health
```

Expected response:
```json
{"status":"healthy"}
```

### 6.2 Check Railway Logs

In Railway dashboard → your app → **Logs** tab. Look for:
- `database schema initialised`
- `default_roles_seeded`
- `database_connected`
- `celery@<id> ready.`
- `Connected to redis://...`

### 6.3 Test Frontend

1. Open your Vercel URL
2. Register/login (first user seeds roles)
3. Create a test project
4. Verify assets generate (stock images should be $0)

---

## Step 7: Cost Breakdown

| Service | Usage | Cost |
|---------|-------|------|
| Railway App (API + Worker + Beat) | ~0.5-0.8 GB RAM idle, spikes ~2GB on render | ~$6-9/mo |
| Railway Redis | 256MB | ~$5/mo |
| Railway Volume (5GB) | Storage | ~$0.75/mo |
| Neon Postgres | Free tier | $0 |
| Vercel Frontend | Free tier | $0 |
| **Total** | | **~$12-15/mo** |
| **After $5 Railway credit** | | **~$7-10/mo** |

---

## Troubleshooting

### App won't start
- Check Railway logs for errors
- Verify all env vars are set correctly
- Ensure Redis and Postgres are connected

### Celery tasks not running
- Check `CELERY_BROKER_URL` points to Railway Redis
- Verify Redis plugin is added to project
- Check worker logs in Railway dashboard

### Database connection errors
- Verify Neon connection string is correct
- Check Neon project is active (not sleeping)
- Ensure `DATABASE_URL` uses `postgresql+asyncpg://` format

### CORS errors
- Verify `CORS_ORIGINS` matches your Vercel URL exactly
- No trailing slash, no brackets `[]`
- Redeploy frontend after updating CORS

### Memory issues (OOM)
- Increase Railway memory to 4GB
- Reduce `CELERY_WORKER_CONCURRENCY` to 2
- Check FFmpeg memory usage during renders

---

## Next Steps

1. **Monitor usage** in Railway dashboard
2. **Set up alerts** for cost thresholds
3. **Configure backups** for Railway volume
4. **Set up staging environment** (optional)
5. **Optimize costs** by adjusting worker concurrency based on load

---

## Support

- Railway Docs: [docs.railway.app](https://docs.railway.app)
- Neon Docs: [neon.tech/docs](https://neon.tech/docs)
- Vercel Docs: [vercel.com/docs](https://vercel.com/docs)

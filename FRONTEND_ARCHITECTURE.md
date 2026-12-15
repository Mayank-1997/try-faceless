# Frontend Architecture — AI Video Studio

> Deep-dive for interviews/system-design discussions: how auth, API calls,
> routing, state, and the design system fit together in the Next.js frontend.

**Live app:** https://frontend-ten-pearl-78.vercel.app/login
**Stack:** Next.js 14 (App Router) · React 18 · TypeScript · Tailwind ·
Turborepo + pnpm monorepo · TanStack React Query · Zustand · Axios · socket.io-client (optional realtime)

---

## 1. Monorepo layout

```
frontend/
├── apps/web/                  # The Next.js app (only deployable)
│   └── src/
│       ├── app/               # App Router pages
│       │   ├── layout.tsx     # Root layout → mounts PlatformProvider
│       │   ├── page.tsx       # "/" → redirects to /dashboard or /login
│       │   ├── login/page.tsx
│       │   ├── register/page.tsx
│       │   └── (workspace)/   # Route group — auth-gated app shell
│       │       ├── layout.tsx # Auth guard + WorkspaceShell
│       │       ├── dashboard/
│       │       ├── projects/            # list
│       │       ├── projects/new/        # 3-step creation wizard
│       │       └── projects/[id]/       # detail + step sub-pages
│       │           ├── page.tsx         # overview + workflow stepper
│       │           ├── research/ script/ storyboard/ scene_planning/
│       │           ├── assets/ generation/ voice/ subtitles/
│       │           ├── rendering/ timeline/ publishing/
│       └── components/workspace/        # Sidebar, TopNav, StatusBar,
│                                        # InspectorPanel, WorkspaceShell
└── packages/
    ├── platform-sdk/          # Typed API client + React Query hooks
    ├── platform-kernel/       # PlatformProvider, auth store, realtime,
    │                          # plugin manager, command palette, providers
    ├── design-system/         # Button/Card/Dialog/etc primitives + business cards
    ├── shared-types/          # TS interfaces mirroring backend DTOs/enums
    ├── shared-utils/          # date/format/string helpers
    ├── shared-hooks/          # useDebounce, useLocalStorage, useMediaQuery…
    ├── icons/                 # Curated Lucide re-exports
    └── theme/                 # CSS-variable theme tokens (light/dark)
```

**Pattern:** the app is a thin UI layer. *All* backend knowledge lives in
`platform-sdk` (endpoints, DTOs, hooks). Pages never call `fetch`/`axios`
directly — they call `getSDK().projects.list(...)` or `useProjects()`.
This is the "ports & adapters" idea applied to a frontend: swap the backend
or add a provider without touching UI code.

---

## 2. Application bootstrap — `PlatformProvider`

`app/layout.tsx` (server component) reads `NEXT_PUBLIC_*` env vars into an
`EnvironmentConfig` and wraps the whole app in `<PlatformProvider>`.

`PlatformProvider` (client) does four things on mount
(`packages/platform-kernel/src/providers/PlatformProvider.tsx`):

1. **Stores config** in `useEnvStore` (non-persisted).
2. **Initializes the SDK singleton** — `initSDK({ baseURL, getAccessToken,
   getRefreshToken, setTokens, clearTokens, onUnauthorized })`. The SDK gets
   *callbacks into the auth store*, so the HTTP layer and the UI state never
   import each other directly (dependency inversion).
3. **Registers plugins** via `pluginManager` (extensibility hook).
4. **Connects realtime** (socket.io) only if `NEXT_PUBLIC_WS_URL` is set —
   in production it's unset, so the app runs fine on polling alone.

Inside it nests providers in order:

```
ErrorBoundary → ThemeProvider → QueryProvider → ToastProvider → {children} + CommandPalette
```

`ThemeProvider` injects light/dark CSS variables (`:root` / `.dark`) — theming
is token-based, components use `var(--fg-default)` etc., never hard-coded colors.

---

## 3. Authentication — the full picture

### 3.1 Where tokens live

`useAuthStore` (Zustand + `persist` middleware) —
`packages/platform-kernel/src/stores/auth-store.ts`:

```ts
{ user, accessToken, refreshToken, isAuthenticated, isLoading }
```

- Persisted to **`localStorage` under key `auth-storage`** — that's the object
  you saw in DevTools (`state.accessToken`, `state.refreshToken`, `state.user`).
- `partialize` persists only `accessToken`, `refreshToken`, `user`.
- `onRehydrateStorage` flips `isAuthenticated = !!user` and `isLoading = false`
  after localStorage is read — this is what prevents a "flash of login page"
  on refresh.

> Interview note: tokens in localStorage are readable by any JS on the origin
> (XSS risk). The standard mitigation is httpOnly cookies; this app chose
> localStorage + Bearer for simplicity because the API is cross-origin
> (Vercel → Fly.io). Mention this trade-off honestly if asked.

### 3.2 Login flow

```
/login page (client component)
   │  form submit
   ▼
getSDK().auth.login({ email, password })
   │  POST {API_BASE}/auth/login        (NO auth header — public route)
   ▼
Backend returns AuthResponse { user, access_token, refresh_token }
   │
   ▼
setUser(res.user) + setTokens(res.access, res.refresh)
   │  → Zustand persists to localStorage
   ▼
router.push('/dashboard')
```

`/register` is identical in shape (`AuthSDK.register`). Backend issues:
access token **30 min** TTL, refresh token **7 days** TTL (both JWTs signed
with `JWT_SECRET_KEY`).

### 3.3 Every API call — request interceptor

`ApiClient` (`platform-sdk/src/api-client.ts`) wraps a single Axios instance.
A **request interceptor** runs before every call:

```ts
const token = getAccessToken()          // reads useAuthStore.getState()
if (token) config.headers.Authorization = `Bearer ${token}`
```

So `GET /projects`, `POST /projects`, downloads — everything under
`{NEXT_PUBLIC_API_BASE_URL}` (= `https://ai-studio-api.fly.dev/api/v1`)
carries `Authorization: Bearer <accessToken>` automatically. Pages never
touch headers.

### 3.4 The 401 → refresh → retry flow (the important one)

```
Any API call returns 401
   │
   ▼
Response interceptor checks: status===401 && !request._retry
   │
   ├─ isRefreshing === true?  → queue: wait on shared refreshPromise,
   │                            then retry original request with new token
   │                            (prevents N parallel refresh calls —
   │                             the "thundering herd" problem)
   │
   └─ else → refreshToken(originalRequest):
        POST /auth/refresh  { refresh_token }   (raw axios, NOT the
                                                 intercepted instance —
                                                 avoids infinite loop)
        ├─ success → setTokens(new access, new refresh) → persist →
        │            retry original request once (_retry=1)
        └─ failure → onUnauthorized() → clearAuth() (wipe localStorage)
                     → window.location.href = '/login'
```

Key details for interviews:

- `_retry` flag guarantees **one** refresh attempt per request — no loops.
- `isRefreshing` + shared `refreshPromise` means **concurrent 401s share a
  single refresh call**.
- Refresh uses a *bare* `axios.post`, deliberately bypassing the
  interceptors so a 401 on `/auth/refresh` itself can't recurse.
- If refresh fails → `clearAuth()` + hard redirect to `/login`. This is also
  what happened in your earlier 401 debugging: expired access token + stopped
  Fly machine → refresh failed → kicked to login.

### 3.5 Route protection (two layers)

1. **Client guard** — `(workspace)/layout.tsx`:
   ```ts
   if (!isLoading && !isAuthenticated) router.replace('/login')
   ```
   Every page under `(workspace)` (dashboard, projects, settings, admin…)
   is gated. `isLoading` covers the localStorage-rehydration window.
2. **Server enforcement** — the FastAPI backend independently validates the
   JWT on every protected route (`AuthMiddleware` + `require_authentication`).
   The frontend guard is UX; the backend is security. Never rely on the
   frontend alone.

`app/page.tsx` (`/`) is a smart redirect: authenticated → `/dashboard`,
else → `/login`.

### 3.6 Logout

`useLogout` → `POST /auth/logout` → `clearAuth()` → React Query cache
invalidated → redirect to `/login`. (Backend refresh tokens are also
revoke-able; the SDK exposes `sessions`/`apiKeys` modules for session
management in Settings.)

---

## 4. Data layer — SDK + React Query

### 4.1 SDK structure (facade pattern)

`PlatformSDK` (`sdk.ts`) composes module classes over one `ApiClient`:

```
PlatformSDK
├── api:      ApiClient          (axios + interceptors + retry)
├── auth:     AuthSDK            /auth/*
├── users:    UsersSDK           /users/*
├── apiKeys:  ApiKeysSDK         /api-keys/*
├── sessions: SessionsSDK        /sessions/*
├── projects: ProjectsSDK        /projects/*  (CRUD + workflow + research/
│                                              script/storyboard/scenes/
│                                              assets/jobs/downloads)
├── production: ProductionSDK    rendering/publishing endpoints
└── platform: PlatformModuleSDK  platform-level endpoints
```

`getSDK()` returns the singleton initialized by `PlatformProvider`.
`initSDK()` must run first — enforced by a thrown error otherwise.

### 4.2 React Query hooks — the data-fetching pattern

Every endpoint has a matching hook in `platform-sdk/src/hooks/*-hooks.ts`.
Example (`project-hooks.ts`):

```ts
export const projectKeys = {           // hierarchical query keys
  all: ['projects'],
  list: (params) => ['projects','list',params],
  detail: (id)    => ['projects','detail',id],
  workflow: (id)  => ['projects', id, 'workflow'],
}

useProjects(params)      → useQuery  → GET /projects
useProject(id)           → useQuery  → GET /projects/:id
useCreateProject()       → useMutation → POST /projects
                           onSuccess → invalidateQueries(projectKeys.all)
useStartWorkflow()       → useMutation → POST /projects/:id/workflow/start
                           onSuccess → setQueryData(workflow) + invalidate
```

**Defaults** (`QueryProvider`): `staleTime 5min`, `gcTime 10min`,
`retry 1`, `refetchOnWindowFocus false`, mutations never retry.

### 4.3 Live workflow updates — polling, not websockets

Video generation takes minutes. Rather than sockets, pages use React Query's
`refetchInterval` — but **conditionally**:

```ts
useProject(id, {
  staleTime: 0,
  refetchInterval: (query) => {
    const p = query.state.data
    return p && ['researching','scripting','planning','generating','rendering']
             .includes(p.status) ? 1500 : false   // poll only while active
  },
  refetchIntervalInBackground: true,
})
```

- Polls every **1.5s only while the project/workflow is active**; stops dead
  when completed/failed — no wasted requests.
- `StepOutput` on the project page mounts **step-specific queries with
  `enabled:` flags** — research data is only fetched when the workflow is on
  the research step, script only on scripting, etc. Lazy, targeted fetching.
- The generation page *also* subscribes to `realtimeProvider` socket events
  (`job:status`) when `NEXT_PUBLIC_WS_URL` exists — designed for realtime,
  degrades gracefully to polling without it.

### 4.4 Mutations → cache coherence

Mutations don't refetch everything; they surgically update:
`setQueryData` for the entity just changed + `invalidateQueries` for lists.
Example: `useStartWorkflow` writes the returned `WorkflowResponse` straight
into the workflow query key, then invalidates detail + workflow.

---

## 5. Page-by-page map

| Route | Page | What it does | Data calls |
|---|---|---|---|
| `/` | `page.tsx` | Redirect: auth → `/dashboard`, else `/login` | none (store only) |
| `/login` | `login/page.tsx` | Email+password form → `auth.login` → store tokens → `/dashboard` | `POST /auth/login` |
| `/register` | `register/page.tsx` | Registration form → `auth.register` → auto-login | `POST /auth/register` |
| `/dashboard` | `(workspace)/dashboard` | Stats cards (total/in-progress/completed/failed) + recent projects | `useProjects({limit:6})` |
| `/projects` | `(workspace)/projects` | Searchable/filterable project grid, status badges, delete dialog | `useProjects`, `useDeleteProject` |
| `/projects/new` | `(workspace)/projects/new` | **3-step wizard**: Content Type → Details → Review. Direct-cinematic mode generates dynamic beat inputs; per-provider beat-count/duration validation; `useCreateProject` → redirect to detail | `POST /projects` |
| `/projects/[id]` | `(workspace)/projects/[id]` | Project overview: meta cards, **12-step workflow stepper** (computed completed/active/pending), per-step `StepOutput` panel, controls: Start / Next Step / Retry Step / Cancel, Edit/Delete dialogs, Download ZIP + Download MP4 (blob → object URL → `<a download>`) | `useProject`, `useProjectWorkflow`, step queries, workflow mutations, `downloadOutputs`, `downloadVideo` |
| `/projects/[id]/research` … `/publishing` | step sub-pages | Dedicated views per workflow phase (research, script, storyboard, assets, generation jobs w/ progress, rendering, timeline, publishing) | phase-specific hooks + `useProjectWorkflow` |
| `/settings` | `(workspace)/settings` | Profile, API keys (`api-keys` module), sessions | `users`, `apiKeys`, `sessions` SDK modules |
| `/admin`, `/analytics`, `/billing` | `(workspace)/…` | Admin/analytics/billing shells (feature-flagged surfaces) | platform hooks |

All `(workspace)` pages render inside `WorkspaceShell` = `Sidebar` +
`TopNav` + scrollable `main` + `StatusBar` (+ optional `InspectorPanel`),
plus a global `CommandPalette` (⌘K-style navigation via `useWorkspaceCommands`).

---

## 6. Design patterns used (interview ammunition)

| Pattern | Where | Why |
|---|---|---|
| **Provider composition / DI** | `PlatformProvider` injects config + callbacks into SDK; nested providers (Theme→Query→Toast) | Decouples infra from UI; SDK stays testable without React |
| **Singleton + init guard** | `initSDK`/`getSDK` | One Axios instance → one interceptor chain → consistent auth/retry everywhere |
| **Interceptor chain** | `ApiClient` request/response interceptors | Cross-cutting concerns (auth header, refresh, retry, error mapping) in ONE place — no per-call boilerplate |
| **Optimistic concurrency for refresh** | `isRefreshing` + shared `refreshPromise` | N parallel 401s → 1 refresh call (thundering-herd fix) |
| **Facade** | `PlatformSDK` → module classes (`ProjectsSDK`, `AuthSDK`…) | Pages depend on a stable facade, not endpoint shapes |
| **Repository of hooks / custom hooks** | `*-hooks.ts` wrapping React Query | Data logic lives beside the SDK, reusable + cache-key centralized |
| **Server-state vs client-state split** | React Query = server state; Zustand = client/auth state | No duplicated caching; auth persists, queries don't |
| **Persisted store + rehydration gate** | Zustand `persist` + `isLoading` flag | Survives refresh without login flash; guard waits for rehydrate |
| **Route groups for layout/guard** | `(workspace)/layout.tsx` | Auth guard applied once to a whole subtree, not per page |
| **Conditional polling** | `refetchInterval` callback reading query state | Poll only while workflow active — efficient long-running jobs |
| **Lazy per-step queries** | `enabled:` flags in `StepOutput` | Fetch research only when on research step — no wasted calls |
| **Plugin architecture** | `pluginManager`, `feature-registry`, `command-palette` | Kernel is extensible; features register declaratively |
| **Error boundaries + toast system** | `ErrorBoundary`, `ToastProvider`, `mapError` → `ApiError` | Errors normalized (`error.code`, `message`, `correlation_id`) and surfaced uniformly |
| **Design tokens** | `theme` package CSS vars, `design-system` primitives | Consistent UI, dark mode free, components theme-agnostic |
| **Monorepo package boundaries** | `transpilePackages` in next.config | Shared code compiled once; app stays thin |

---

## 7. Likely interview questions — crisp answers

**Q: How does auth work end-to-end?**
Login → backend returns JWT pair → Zustand persists to localStorage →
Axios request interceptor attaches `Bearer` to every call → on 401 the
response interceptor calls `/auth/refresh` once (shared promise for
concurrent calls), retries the original request; if refresh fails, clears
state and redirects to `/login`. Backend independently verifies the JWT —
frontend auth is UX, backend is enforcement.

**Q: Why localStorage and not cookies?**
Cross-origin SPA (Vercel → Fly.io). Cookies would need `SameSite=None` +
CSRF handling; Bearer + interceptor is simpler. Trade-off: XSS-exposed
tokens — mitigated by short 30-min access-token TTL + refresh rotation.

**Q: What happens when the access token expires mid-session?**
Transparent — the user sees nothing. First 401 triggers refresh + silent
retry. Only a failed refresh (expired/revoked refresh token, backend down)
logs the user out.

**Q: How do you show live progress for a 10-minute video job?**
Not websockets in prod — React Query `refetchInterval` that polls every 1.5s
*only while* project/workflow status is active, plus per-step `enabled`
queries so each pipeline phase fetches only its own data. A socket.io
provider exists and is used opportunistically when configured.

**Q: How is the frontend structured for scale?**
Turborepo monorepo: `apps/web` is a thin shell; all API knowledge is in
`platform-sdk` (typed modules + hooks), shared UI in `design-system`,
contracts in `shared-types` mirroring backend DTOs — so backend changes
surface as type errors, and multiple frontends could reuse the SDK.

**Q: How are errors handled?**
Axios errors → `mapError` → normalized `ApiError { error, message,
details, status_code, correlation_id }` → toast notifications; React Query
retries queries once (never mutations — mutations can have side effects);
retryable HTTP statuses (408/429/5xx) get exponential backoff (3 tries).

**Q: What breaks if localStorage is cleared?**
User appears logged out; next API call has no token → backend 401 →
refresh has no token → `onUnauthorized` → `/login`. No data loss — all
state is server-side (Postgres) anyway.

---

## 8. Key files cheat-sheet

| Concern | File |
|---|---|
| Root providers | `apps/web/src/app/layout.tsx` |
| Provider composition + SDK init | `packages/platform-kernel/src/providers/PlatformProvider.tsx` |
| Auth state (tokens, persist) | `packages/platform-kernel/src/stores/auth-store.ts` |
| Axios client, interceptors, refresh, retry | `packages/platform-sdk/src/api-client.ts` |
| SDK facade + modules | `packages/platform-sdk/src/sdk.ts`, `modules/*.ts` |
| React Query hooks + keys | `packages/platform-sdk/src/hooks/*.ts` |
| Auth guard | `apps/web/src/app/(workspace)/layout.tsx` |
| Login/Register | `apps/web/src/app/{login,register}/page.tsx` |
| Project wizard | `apps/web/src/app/(workspace)/projects/new/page.tsx` |
| Workflow stepper + polling | `apps/web/src/app/(workspace)/projects/[id]/page.tsx` |
| Realtime (optional sockets) | `packages/platform-kernel/src/realtime.ts` |
| Workspace chrome | `apps/web/src/components/workspace/*` |
| QueryClient defaults | `packages/platform-kernel/src/providers/QueryProvider.tsx` |
| API base URL env | `NEXT_PUBLIC_API_BASE_URL` (Vercel env, baked at build) |

---

*Related: `AI_VIDEO_STUDIO_PORTFOLIO.md` (full-stack overview),
`docs/fly_config_explained.md` (deploy/secrets), `AGENTS.md` (backend).*
```

---

## Appendix — request lifecycle example

`POST /projects` from the "Create Project" button:

```
1. Button → useCreateProject().mutate(payload)
2. React Query → mutationFn → getSDK().projects.create(data)
3. ProjectsSDK → api.post('/projects', data)
4. ApiClient request interceptor → Authorization: Bearer <accessToken>
5. Axios → https://ai-studio-api.fly.dev/api/v1/projects  (CORS preflight OK)
6. Backend AuthMiddleware → decode JWT → request.state.user
7. projects.py route → require_authentication → service.create_project()
8. 201 → response interceptor passes through → mutation onSuccess
9. invalidateQueries(['projects']) → list refetches → UI updates
10. router.push(`/projects/${id}`) → detail page mounts → polling begins
```

If step 5 returned 401 instead:

```
→ interceptor sees 401, _retry unset
→ POST /auth/refresh { refresh_token }   (bare axios)
→ 200 → setTokens(new pair) → retry step 4-8 once
→ or 401 → clearAuth() → location.href='/login'
```

*(End of document — safe to share or print for interview prep.)*

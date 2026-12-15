# Zustand Auth-Store, JWT Tokens, and CORS Explained

## 1. Zustand Auth-Store Deep Dive

**File:** `frontend/packages/platform-kernel/src/stores/auth-store.ts`

### What is Zustand?

Zustand is a **lightweight state management library** for React. It's simpler than Redux. Think of it as a global "box" where you store data that any component can access.

### Code Breakdown

```tsx
import { create } from 'zustand'
import { persist } from 'zustand/middleware'  // Saves to localStorage

// 1. Define what data the store holds
interface AuthState {
  user: UserResponse | null           // User info (name, email, etc.)
  accessToken: string | null          // Short-lived token (30 min)
  refreshToken: string | null         // Long-lived token (7 days)
  isAuthenticated: boolean            // Is user logged in?
  isLoading: boolean                  // Is auth check in progress?
  
  // Functions to update the store
  setUser: (user: UserResponse | null) => void
  setTokens: (access: string, refresh: string) => void
  clearAuth: () => void
  setLoading: (loading: boolean) => void
}

// 2. Create the store with persist middleware
export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      // Initial state
      user: null,
      accessToken: null,
      refreshToken: null,
      isAuthenticated: false,
      isLoading: true,

      // Action: save user
      setUser: (user) =>
        set({ user, isAuthenticated: !!user }),

      // Action: save tokens
      setTokens: (access, refresh) =>
        set({ accessToken: access, refreshToken: refresh }),

      // Action: clear all auth data (logout)
      clearAuth: () =>
        set({
          user: null,
          accessToken: null,
          refreshToken: null,
          isAuthenticated: false,
          isLoading: false,
        }),

      // Action: set loading state
      setLoading: (isLoading) => set({ isLoading }),
    }),
    {
      // 3. Persist configuration
      name: 'auth-storage',  // localStorage key
      partialize: (state) => ({
        accessToken: state.accessToken,
        refreshToken: state.refreshToken,
        user: state.user,
      }),
      // 4. Called when store is restored from localStorage
      onRehydrateStorage: () => (state) => {
        if (state) {
          state.isAuthenticated = !!state.user
          state.isLoading = false
        }
      },
    }
  )
)
```

### How to Use in Components

```tsx
// Reading from store
const isAuthenticated = useAuthStore((s) => s.isAuthenticated)
const user = useAuthStore((s) => s.user)

// Writing to store
const setUser = useAuthStore((s) => s.setUser)
const setTokens = useAuthStore((s) => s.setTokens)

// Example: after successful login
setUser({ id: 1, email: 'user@example.com', name: 'John' })
setTokens('abc123...', 'xyz789...')
```

### What `persist` Does

```tsx
persist(
  (set) => ({ /* state */ }),
  {
    name: 'auth-storage',  // Saves to localStorage['auth-storage']
    partialize: (state) => ({  // Only save these fields
      accessToken: state.accessToken,
      refreshToken: state.refreshToken,
      user: state.user,
    }),
  }
)
```

**Without persist:** Data is lost on page refresh

**With persist:** Data is saved to browser localStorage and restored on page reload

---

## 2. Access Token vs Refresh Token

### Why Two Tokens?

| Token | Purpose | Lifetime | Where Stored | When Used |
|-------|---------|----------|--------------|-----------|
| **Access Token** | Proves identity to API | Short (30 min) | Zustand + localStorage | Every API request |
| **Refresh Token** | Get new access token | Long (7 days) | Zustand + localStorage | When access token expires |

### The Problem This Solves

**Without refresh token:**
- User logs in → gets access token (30 min)
- After 30 min → token expires
- User must log in again (bad UX)

**With refresh token:**
- User logs in → gets access token (30 min) + refresh token (7 days)
- After 30 min → access token expires
- Frontend automatically calls `/auth/refresh` with refresh token
- Backend returns new access token + new refresh token
- User stays logged in without manual re-login

### How Token Refresh Works in Your Code

**File:** `frontend/packages/platform-sdk/src/api-client.ts` (lines 56-96)

```tsx
// Axios response interceptor
this.instance.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config

    // If 401 (unauthorized) and not already retried
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true
      
      // Try to refresh token
      return this.refreshToken(originalRequest)
    }

    return Promise.reject(error)
  }
)

private async refreshToken(originalRequest) {
  const refreshToken = this.config.getRefreshToken?.()
  
  // Call backend refresh endpoint
  const res = await axios.post(`${this.config.baseURL}/auth/refresh`, {
    refresh_token: refreshToken
  })
  
  const { access_token, refresh_token } = res.data
  
  // Save new tokens to Zustand store
  this.config.setTokens?.(access_token, refresh_token)
  
  // Retry original request with new token
  originalRequest.headers.Authorization = `Bearer ${access_token}`
  return this.instance(originalRequest)
}
```

### Complete Flow Diagram

```
1. User logs in
   ↓
2. Backend returns: { access_token, refresh_token, user }
   ↓
3. Frontend saves to Zustand store
   ↓
4. User makes API request (e.g., GET /projects)
   ↓
5. Axios adds: Authorization: Bearer <access_token>
   ↓
6. Backend validates access token → returns data
   ↓
7. After 30 min, access token expires
   ↓
8. Next API request fails with 401
   ↓
9. Axios interceptor catches 401
   ↓
10. Calls /auth/refresh with refresh_token
   ↓
11. Backend validates refresh_token → returns new access_token + refresh_token
   ↓
12. Frontend saves new tokens to Zustand
   ↓
13. Retries original request with new access_token
   ↓
14. Request succeeds
```

### Backend Token Configuration

**File:** `backend/src/core/config.py` (lines 114-124)

```python
class JWTSettings(BaseSettings):
    secret_key: str = Field(default="change-me", alias="JWT_SECRET_KEY")
    algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    access_token_expire_minutes: int = Field(
        default=30, alias="JWT_ACCESS_TOKEN_EXPIRE_MINUTES"
    )
    refresh_token_expire_days: int = Field(
        default=7, alias="JWT_REFRESH_TOKEN_EXPIRE_DAYS"
    )
```

**access_token_expire_minutes: 30** → Access token expires in 30 minutes

**refresh_token_expire_days: 7** → Refresh token expires in 7 days

---

## 3. What is CORS?

**CORS = Cross-Origin Resource Sharing**

### The Problem

Browser security blocks frontend on `https://your-app.vercel.app` from calling API on `https://your-api.fly.dev` because they are different **origins** (domain + port + protocol).

Same origin = `https://example.com` and `https://example.com/api`

Different origin = `https://app.vercel.app` and `https://api.fly.dev`

### The Solution

Backend must send CORS headers to tell the browser "it's okay to accept requests from this frontend."

### CORS in Your Backend

**File:** `backend/src/presentation/main.py` (lines 128-134)

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.cors.origins,  # List of allowed frontend URLs
    allow_credentials=True,              # Allow cookies/auth headers
    allow_methods=["*"],                 # Allow all HTTP methods (GET, POST, etc.)
    allow_headers=["*"],                 # Allow all headers (Authorization, etc.)
)
```

### CORS Configuration

**File:** `backend/src/core/config.py` (lines 257-267)

```python
class CORSSettings(BaseSettings):
    origins_raw: str = Field(
        default="http://localhost:3000,http://localhost:8000",
        alias="CORS_ORIGINS",
    )

    @property
    def origins(self) -> list[str]:
        return [o.strip() for o in self.origins_raw.split(",") if o.strip()]
```

### How to Configure for Vercel + Fly.io

**In your backend `.env` file on Fly.io:**

```bash
# Add your Vercel frontend URL
CORS_ORIGINS=https://your-app.vercel.app,https://your-custom-domain.com
```

**For local development:**

```bash
CORS_ORIGINS=http://localhost:3000,http://localhost:8000
```

---

## 4. Do Auth-Store and CORS Work Together?

**No, they don't directly interact, but they work in sequence:**

```
1. Frontend (Vercel) makes request to Backend (Fly.io)
   ↓
2. Browser checks CORS (pre-flight OPTIONS request)
   ↓
3. Backend sends CORS headers: Access-Control-Allow-Origin: https://your-app.vercel.app
   ↓
4. Browser allows the request to proceed
   ↓
5. Axios interceptor adds: Authorization: Bearer <access_token> (from Zustand store)
   ↓
6. Backend validates token → returns data
```

### CORS Pre-Flight (What Happens Behind the Scenes)

When you make a POST/PUT/DELETE request with custom headers (like `Authorization`), the browser first sends an **OPTIONS** request:

```
OPTIONS /api/v1/auth/login HTTP/1.1
Origin: https://your-app.vercel.app
Access-Control-Request-Method: POST
Access-Control-Request-Headers: Authorization, Content-Type
```

Backend responds:

```
HTTP/1.1 204 No Content
Access-Control-Allow-Origin: https://your-app.vercel.app
Access-Control-Allow-Methods: POST, GET, OPTIONS
Access-Control-Allow-Headers: Authorization, Content-Type
Access-Control-Allow-Credentials: true
```

Then the actual POST request proceeds.

---

## 5. Complete Example: Login Flow with Tokens + CORS

### Frontend (Login Page)

```tsx
const handleSubmit = async (e: React.FormEvent) => {
  e.preventDefault()
  
  try {
    // 1. Call API (CORS pre-flight happens here automatically)
    const res = await getSDK().auth.login({ email, password })
    
    // 2. Save tokens to Zustand store (persisted to localStorage)
    setUser(res.user)
    setTokens(res.access_token, res.refresh_token)
    
    // 3. Navigate to dashboard
    router.push('/dashboard')
  } catch (err) {
    addToast({ title: 'Login failed', variant: 'error' })
  }
}
```

### Backend (Auth Router)

```python
@router.post("/login")
async def login(credentials: LoginRequest):
    # 1. Validate credentials
    user = await authenticate_user(credentials.email, credentials.password)
    
    # 2. Generate tokens
    access_token = create_access_token(data={"sub": user.id})
    refresh_token = create_refresh_token(data={"sub": user.id})
    
    # 3. Return response (CORS headers added automatically by middleware)
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "user": user
    }
```

### Subsequent API Request

```tsx
// Frontend
const projects = await getSDK().projects.list()
```

```tsx
// Axios interceptor (auto-adds token)
this.instance.interceptors.request.use((config) => {
  const token = this.config.getAccessToken?.()  // Reads from Zustand
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})
```

Request headers:
```
POST /api/v1/projects HTTP/1.1
Origin: https://your-app.vercel.app
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

Backend validates the `Authorization` header and returns data.

---

## 6. Common Issues and Fixes

### Issue 1: CORS Error in Browser Console

```
Access to fetch at 'https://api.fly.dev/api/v1/auth/login' from origin 'https://app.vercel.app' 
has been blocked by CORS policy
```

**Fix:** Add your Vercel URL to backend CORS config:

```bash
# backend/.env
CORS_ORIGINS=https://your-app.vercel.app
```

### Issue 2: 401 Unauthorized After Token Expires

**Fix:** This should be handled automatically by the axios interceptor. If not, check:

1. `getRefreshToken` is configured in ApiClient
2. `/auth/refresh` endpoint exists on backend
3. Refresh token is saved in Zustand store

### Issue 3: Tokens Not Persisting on Refresh

**Fix:** Ensure `persist` middleware is configured in Zustand store:

```tsx
persist(
  (set) => ({ /* state */ }),
  { name: 'auth-storage' }
)
```

---

## 7. Summary

| Concept | Purpose | Key File |
|---------|---------|----------|
| **Zustand auth-store** | Global auth state + localStorage persistence | `auth-store.ts` |
| **Access token** | Short-lived proof of identity (30 min) | JWT config |
| **Refresh token** | Long-lived token to get new access tokens (7 days) | JWT config |
| **CORS** | Allows frontend on Vercel to call backend on Fly.io | `main.py` + `.env` |
| **Axios interceptor** | Auto-adds access token to requests + auto-refresh on 401 | `api-client.ts` |

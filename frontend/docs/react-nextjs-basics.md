# Beginner Guide: How the Frontend Works

## 1. React/Next.js Basics (What You Need First)

**React** = A library for building UIs with components. Each component is a function that returns HTML-like JSX.

**Next.js** = A framework built on React. It handles routing (URLs), server rendering, and more.

**'use client'** (line 1 in both pages) = Tells Next.js "this component runs in the browser" (client-side), not on the server.

**useState** = React hook to store component data that can change. Example:
```tsx
const [email, setEmail] = useState('')  // email starts empty, setEmail updates it
```

**useEffect** = React hook to run code when something changes. Example:
```tsx
useEffect(() => {
  console.log('Run this when isAuthenticated changes')
}, [isAuthenticated])  // dependency array
```

**useRouter** = Next.js hook to navigate between pages. Example:
```tsx
router.push('/dashboard')  // go to /dashboard
router.replace('/login')   // replace current URL (no back button)
```

---

## 2. Key Libraries Explained

| Library | What It Does | Simple Analogy |
|---------|--------------|----------------|
| **axios** | HTTP client for making API requests (GET, POST, etc.) | Like `fetch` but easier, with auto-retry and error handling |
| **zustand** | Global state management (store data across components) | Like a shared variable box that any component can read/write |
| **toast** | Popup notifications (success/error messages) | Like `alert()` but prettier and non-blocking |

---

## 3. How `page.tsx` (Home Page) Works

**File:** `frontend/apps/web/src/app/page.tsx`

```tsx
'use client'  // Runs in browser

import { useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { useAuthStore } from '@ai-video-studio/platform-kernel'  // Zustand store

export default function HomePage() {
  const router = useRouter()
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated)  // Read from store
  const isLoading = useAuthStore((s) => s.isLoading)

  useEffect(() => {
    if (!isLoading) {  // Wait until auth check finishes
      router.replace(isAuthenticated ? '/dashboard' : '/login')  // Redirect
    }
  }, [isAuthenticated, isLoading, router])  // Re-run when these change

  return (
    <div className="flex min-h-screen items-center justify-center">
      <div className="text-sm text-[var(--fg-muted)]">Loading...</div>
    </div>
  )
}
```

**Flow:**
1. Page loads → reads `isAuthenticated` and `isLoading` from Zustand store
2. `useEffect` runs after first render
3. If still loading → show "Loading..."
4. If loading done → redirect to `/dashboard` (if logged in) or `/login` (if not)

---

## 4. How `login/page.tsx` (Login Page) Works

**File:** `frontend/apps/web/src/app/login/page.tsx`

### Part 1: Imports and State

```tsx
'use client'

import { useState } from 'react'
import { useRouter } from 'next/navigation'
import { useAuthStore } from '@ai-video-studio/platform-kernel'  // Zustand auth store
import { getSDK } from '@ai-video-studio/platform-sdk'  // API SDK
import { useToast } from '@ai-video-studio/design-system'  // Toast notifications
```

### Part 2: Component State

```tsx
const [email, setEmail] = useState('')      // Email input value
const [password, setPassword] = useState('')  // Password input value
const [loading, setLoading] = useState(false)  // Submit button loading state
```

### Part 3: Store & Hooks

```tsx
const setUser = useAuthStore((s) => s.setUser)         // Function to save user
const setTokens = useAuthStore((s) => s.setTokens)     // Function to save tokens
const { addToast } = useToast()                        // Function to show popup
```

### Part 4: Form Submit Handler

```tsx
const handleSubmit = async (e: React.FormEvent) => {
  e.preventDefault()  // Stop page reload
  setLoading(true)    // Show spinner

  try {
    // Call API login endpoint
    const res = await getSDK().auth.login({ email, password })
    
    // Save to Zustand store
    setUser(res.user)
    setTokens(res.access_token, res.refresh_token)
    
    // Show success popup
    addToast({ title: 'Welcome back!', variant: 'success' })
    
    // Navigate to dashboard
    router.push('/dashboard')
  } catch (err) {
    // Show error popup
    addToast({
      title: 'Login failed',
      description: err instanceof Error ? err.message : 'Invalid credentials',
      variant: 'error',
    })
  } finally {
    setLoading(false)  // Hide spinner
  }
}
```

### Part 5: JSX (UI)

```tsx
return (
  <div className="flex min-h-screen items-center justify-center">
    <Card>
      <CardHeader>
        <CardTitle>Sign In</CardTitle>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit}>
          <Input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}  // Update state on typing
          />
          <Input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
          <Button type="submit" disabled={loading}>
            {loading ? 'Signing in...' : 'Sign In'}
          </Button>
        </form>
      </CardContent>
    </Card>
  </div>
)
```

---

## 5. The Data Flow (End-to-End)

```
User types email/password
  ↓
onChange updates email/password state (useState)
  ↓
User clicks "Sign In"
  ↓
handleSubmit runs
  ↓
getSDK().auth.login({ email, password })
  ↓
ApiClient.post('/auth/login', data)  [uses axios]
  ↓
HTTP POST to backend: http://localhost:8000/auth/login
  ↓
Backend validates → returns { user, access_token, refresh_token }
  ↓
setUser(res.user) → saves to Zustand store
setTokens(res.access_token, res.refresh_token) → saves to Zustand store
  ↓
addToast({ variant: 'success' }) → shows popup
  ↓
router.push('/dashboard') → navigates to dashboard
```

---

## 6. Zustand Store (auth-store.ts)

**File:** `frontend/packages/platform-kernel/src/stores/auth-store.ts`

```tsx
import { create } from 'zustand'
import { persist } from 'zustand/middleware'  // Saves to localStorage

interface AuthState {
  user: UserResponse | null
  accessToken: string | null
  refreshToken: string | null
  isAuthenticated: boolean
  isLoading: boolean
  setUser: (user: UserResponse | null) => void
  setTokens: (access: string, refresh: string) => void
  clearAuth: () => void
  setLoading: (loading: boolean) => void
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      user: null,
      accessToken: null,
      refreshToken: null,
      isAuthenticated: false,
      isLoading: true,

      setUser: (user) => set({ user, isAuthenticated: !!user }),
      setTokens: (access, refresh) => set({ accessToken: access, refreshToken: refresh }),
      clearAuth: () => set({ user: null, accessToken: null, refreshToken: null, isAuthenticated: false, isLoading: false }),
      setLoading: (isLoading) => set({ isLoading }),
    }),
    {
      name: 'auth-storage',  // localStorage key
      partialize: (state) => ({ accessToken: state.accessToken, refreshToken: state.refreshToken, user: state.user }),
    }
  )
)
```

**What persist does:** Automatically saves tokens to browser localStorage. On page reload, tokens are restored from localStorage.

---

## 7. Axios API Client (api-client.ts)

**File:** `frontend/packages/platform-sdk/src/api-client.ts`

```tsx
import axios from 'axios'

export class ApiClient {
  constructor(config: ApiClientConfig) {
    this.instance = axios.create({
      baseURL: this.config.baseURL,  // e.g., http://localhost:8000
      timeout: 30000,
    })

    this.setupInterceptors()  // Adds auth token to every request
  }

  private setupInterceptors(): void {
    // Before every request, add Authorization header
    this.instance.interceptors.request.use((config) => {
      const token = this.config.getAccessToken?.()
      if (token) {
        config.headers.Authorization = `Bearer ${token}`
      }
      return config
    })

    // On 401 error, try to refresh token
    this.instance.interceptors.response.use(
      (response) => response,
      async (error) => {
        if (error.response?.status === 401) {
          return this.refreshToken()  // Calls /auth/refresh endpoint
        }
        return Promise.reject(error)
      }
    )
  }

  async post<T>(url: string, data?: unknown): Promise<T> {
    const res = await this.instance.post<T>(url, data)
    return res.data
  }
}
```

**Key features:**
- Auto-adds `Authorization: Bearer <token>` to every request
- Auto-refreshes token on 401 (expired token)
- Auto-retries on 500/502/503 errors

---

## 8. Auth SDK (auth.ts)

**File:** `frontend/packages/platform-sdk/src/modules/auth.ts`

```tsx
export class AuthSDK {
  constructor(private client: ApiClient) {}

  async login(data: LoginRequest): Promise<AuthResponse> {
    return this.client.post<AuthResponse>('/auth/login', data)
  }

  async register(data: RegisterRequest): Promise<AuthResponse> {
    return this.client.post<AuthResponse>('/auth/register', data)
  }

  async refresh(data: RefreshTokenRequest): Promise<AuthResponse> {
    return this.client.post<AuthResponse>('/auth/refresh', data)
  }
}
```

This is a thin wrapper around ApiClient. The login page calls `getSDK().auth.login()` which ends up calling `client.post('/auth/login', data)`.

---

## 9. Quick Reference Summary

| Concept | File | Purpose |
|---------|------|---------|
| `useState` | React hook | Store component-local data (email, password, loading) |
| `useEffect` | React hook | Run side effects (redirect after auth check) |
| `useRouter` | Next.js | Navigate between pages |
| `useAuthStore` | Zustand | Read/write global auth state (user, tokens) |
| `getSDK().auth.login` | SDK wrapper | Call backend `/auth/login` endpoint |
| `ApiClient` | axios wrapper | HTTP client with interceptors (auth, retry) |
| `addToast` | Toast system | Show success/error popups |
| `persist` | Zustand middleware | Save state to localStorage |

---

## 10. How to Debug This Code

1. **Open browser DevTools** (F12) → Network tab
2. Click "Sign In" → See request to `/auth/login`
3. Check response: should return `{ user, access_token, refresh_token }`
4. Check Application tab → Local Storage → `auth-storage` key → should have tokens
5. Add `console.log(email, password)` in `handleSubmit` to see values
6. Add `console.log(res)` after `getSDK().auth.login()` to see API response

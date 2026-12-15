# React Hooks Guide: How They Work in This Project

## 1. What Are Hooks?

**Hooks** are special functions in React that let you "hook into" React features like state and lifecycle methods from function components.

### Why Hooks?

Before hooks (React class components):
```tsx
class MyComponent extends React.Component {
  constructor(props) {
    super(props)
    this.state = { count: 0 }
  }

  componentDidMount() {
    console.log('Mounted')
  }

  render() {
    return <div>{this.state.count}</div>
  }
}
```

With hooks (function components):
```tsx
function MyComponent() {
  const [count, setCount] = useState(0)

  useEffect(() => {
    console.log('Mounted')
  }, [])

  return <div>{count}</div>
}
```

**Hooks rules:**
1. Only call hooks at the top level (not inside loops, conditions, or nested functions)
2. Only call hooks from React function components or custom hooks

---

## 2. Built-in React Hooks

### useState - Store Component Data

Stores data that can change over time.

```tsx
const [email, setEmail] = useState('')  // [currentValue, setterFunction]
```

**Example in login page:**
```tsx
// File: frontend/apps/web/src/app/login/page.tsx
const [email, setEmail] = useState('')
const [password, setPassword] = useState('')
const [loading, setLoading] = useState(false)

<Input
  value={email}
  onChange={(e) => setEmail(e.target.value)}  // Update state on typing
/>
```

### useEffect - Run Side Effects

Runs code when something changes (mount, update, unmount).

```tsx
useEffect(() => {
  // Run this code
  return () => {
    // Cleanup when component unmounts
  }
}, [dependencies])  // Re-run when these change
```

**Example in home page:**
```tsx
// File: frontend/apps/web/src/app/page.tsx
useEffect(() => {
  if (!isLoading) {
    router.replace(isAuthenticated ? '/dashboard' : '/login')
  }
}, [isAuthenticated, isLoading, router])  // Re-run when any of these change
```

**Example with cleanup:**
```tsx
useEffect(() => {
  const interval = setInterval(() => {
    console.log('Tick')
  }, 1000)

  return () => clearInterval(interval)  // Cleanup on unmount
}, [])
```

### useCallback - Memoize Functions

Prevents function recreation on every render (optimization).

```tsx
const memoizedFunction = useCallback(() => {
  doSomething(a, b)
}, [a, b])  // Only recreate if a or b changes
```

### useMemo - Memoize Values

Prevents expensive recalculations (optimization).

```tsx
const expensiveValue = useMemo(() => {
  return heavyCalculation(a, b)
}, [a, b])  // Only recalculate if a or b changes
```

### useRef - Persist Values Across Renders

Stores a value that doesn't trigger re-render when changed.

```tsx
const inputRef = useRef<HTMLInputElement>(null)

inputRef.current?.focus()  // Access DOM element
```

---

## 3. Custom Hooks in This Project

Custom hooks are functions that use other hooks to encapsulate reusable logic.

### useWorkspaceCommands

**File:** `frontend/apps/web/src/hooks/useWorkspaceCommands.ts`

Registers keyboard shortcuts for the workspace.

```tsx
export function useWorkspaceCommands() {
  const router = useRouter()
  const clearAuth = useAuthStore((s) => s.clearAuth)
  const { theme, toggleTheme } = useTheme()

  useEffect(() => {
    const commands = [
      {
        id: 'nav-dashboard',
        label: 'Go to Dashboard',
        action: () => router.push('/dashboard'),
      },
      {
        id: 'logout',
        label: 'Sign Out',
        action: () => {
          clearAuth()
          router.push('/login')
        },
      },
    ]

    commands.forEach((cmd) => commandRegistry.register(cmd))

    // Cleanup: unregister commands on unmount
    return () => {
      commands.forEach((cmd) => commandRegistry.unregister(cmd.id))
    }
  }, [router, clearAuth, theme, toggleTheme])
}
```

**How it's used:**
```tsx
// File: frontend/apps/web/src/app/(workspace)/layout.tsx
export default function WorkspaceLayout({ children }) {
  useWorkspaceCommands()  // Register all commands

  return <WorkspaceShell>{children}</WorkspaceShell>
}
```

---

## 4. Shared Hooks (reusable utilities)

These are in `frontend/packages/shared-hooks/src/`

### useAsync - Handle Async Operations

Simplifies loading/error states for async functions.

**File:** `frontend/packages/shared-hooks/src/useAsync.ts`

```tsx
export function useAsync<T>(
  asyncFn: () => Promise<T>,
  deps: unknown[] = []
): { data: T | null; loading: boolean; error: Error | null } {
  const [data, setData] = useState<T | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<Error | null>(null)

  const execute = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const result = await asyncFn()
      setData(result)
    } catch (e) {
      setError(e instanceof Error ? e : new Error(String(e)))
    } finally {
      setLoading(false)
    }
  }, deps)

  useEffect(() => {
    execute()
  }, [execute])

  return { data, loading, error }
}
```

**How to use:**
```tsx
const { data, loading, error } = useAsync(
  () => fetch('/api/projects').then(r => r.json()),
  []
)

if (loading) return <Spinner />
if (error) return <Error message={error.message} />
return <ProjectList projects={data} />
```

### useDebounce - Delay Value Updates

Delays updating a value until after a specified delay (useful for search inputs).

**File:** `frontend/packages/shared-hooks/src/useDebounce.ts`

```tsx
export function useDebounce<T>(value: T, delay: number): T {
  const [debouncedValue, setDebouncedValue] = useState<T>(value)

  useEffect(() => {
    const handler = setTimeout(() => setDebouncedValue(value), delay)
    return () => clearTimeout(handler)
  }, [value, delay])

  return debouncedValue
}
```

**How to use:**
```tsx
const [searchTerm, setSearchTerm] = useState('')
const debouncedSearch = useDebounce(searchTerm, 500)  // Wait 500ms

useEffect(() => {
  // This only runs after user stops typing for 500ms
  searchAPI(debouncedSearch)
}, [debouncedSearch])
```

### useLocalStorage - Sync with Browser Storage

Stores state in localStorage and syncs with component state.

**File:** `frontend/packages/shared-hooks/src/useLocalStorage.ts`

```tsx
export function useLocalStorage<T>(
  key: string,
  initialValue: T
): [T, (value: T | ((prev: T) => T)) => void] {
  const [storedValue, setStoredValue] = useState<T>(() => {
    if (typeof window === 'undefined') return initialValue
    try {
      const item = window.localStorage.getItem(key)
      return item ? (JSON.parse(item) as T) : initialValue
    } catch {
      return initialValue
    }
  })

  const setValue = useCallback(
    (value: T | ((prev: T) => T)) => {
      setStoredValue((prev) => {
        const next = value instanceof Function ? value(prev) : value
        try {
          window.localStorage.setItem(key, JSON.stringify(next))
        } catch {
          // ignore
        }
        return next
      })
    },
    [key]
  )

  return [storedValue, setValue]
}
```

**How to use:**
```tsx
const [theme, setTheme] = useLocalStorage('theme', 'light')

// Automatically saves to localStorage
setTheme('dark')
```

### useMediaQuery - Detect Screen Size

Detects if the screen matches a CSS media query.

**File:** `frontend/packages/shared-hooks/src/useMediaQuery.ts`

```tsx
export function useMediaQuery(query: string): boolean {
  const [matches, setMatches] = useState(false)

  useEffect(() => {
    const media = window.matchMedia(query)
    if (media.matches !== matches) {
      setMatches(media.matches)
    }
    const listener = () => setMatches(media.matches)
    media.addEventListener('change', listener)
    return () => media.removeEventListener('change', listener)
  }, [matches, query])

  return matches
}
```

**How to use:**
```tsx
const isMobile = useMediaQuery('(max-width: 768px)')

if (isMobile) {
  return <MobileLayout />
}
return <DesktopLayout />
```

### useOnlineStatus - Detect Internet Connection

Detects if the user is online or offline.

**File:** `frontend/packages/shared-hooks/src/useOnlineStatus.ts`

```tsx
export function useOnlineStatus(): boolean {
  const [isOnline, setIsOnline] = useState(
    typeof navigator !== 'undefined' ? navigator.onLine : true
  )

  useEffect(() => {
    const handleOnline = () => setIsOnline(true)
    const handleOffline = () => setIsOnline(false)

    window.addEventListener('online', handleOnline)
    window.addEventListener('offline', handleOffline)

    return () => {
      window.removeEventListener('online', handleOnline)
      window.removeEventListener('offline', handleOffline)
    }
  }, [])

  return isOnline
}
```

**How to use:**
```tsx
const isOnline = useOnlineStatus()

if (!isOnline) {
  return <OfflineBanner />
}
```

### usePrevious - Track Previous Value

Stores the previous value of a variable.

**File:** `frontend/packages/shared-hooks/src/usePrevious.ts`

```tsx
export function usePrevious<T>(value: T): T | undefined {
  const [previous, setPrevious] = useState<T | undefined>(undefined)

  useEffect(() => {
    setPrevious(value)
  }, [value])

  return previous
}
```

**How to use:**
```tsx
const [count, setCount] = useState(0)
const prevCount = usePrevious(count)

console.log(`Current: ${count}, Previous: ${prevCount}`)
```

---

## 5. TanStack Query Hooks (Data Fetching)

This project uses **TanStack Query** (formerly React Query) for server state management. It handles caching, loading states, error handling, and automatic refetching.

### useQuery - Fetch Data

Fetches data and automatically caches it.

**File:** `frontend/packages/platform-sdk/src/hooks/project-hooks.ts`

```tsx
export function useProjects(
  params?: { status?: string; content_type?: string },
  options?: UseQueryOptions<ProjectListResponse, ApiError>
) {
  return useQuery({
    queryKey: projectKeys.list(params),  // Unique cache key
    queryFn: () => getSDK().projects.list(params),  // Fetch function
    ...options,
  })
}
```

**How it's used:**
```tsx
// File: frontend/apps/web/src/app/(workspace)/projects/page.tsx
const { data, isLoading, error } = useProjects({ status: 'active' })

if (isLoading) return <Skeleton />
if (error) return <Error message={error.message} />

return <ProjectList projects={data?.projects} />
```

**What TanStack Query does automatically:**
- Caches data (doesn't refetch on every render)
- Shows loading state
- Handles errors
- Refetches on window focus
- Refetches when component remounts

### useMutation - Modify Data

For POST/PUT/DELETE operations (creating, updating, deleting data).

```tsx
export function useCreateProject(
  options?: UseMutationOptions<ProjectResponse, ApiError, CreateProjectRequest>
) {
  const queryClient = useQueryClient()  // Access query cache

  return useMutation({
    mutationFn: (data: CreateProjectRequest) => getSDK().projects.create(data),
    onSuccess: () => {
      // Invalidate cache to refetch projects list
      queryClient.invalidateQueries({ queryKey: projectKeys.all })
    },
    ...options,
  })
}
```

**How it's used:**
```tsx
const createProject = useCreateProject({
  onSuccess: (data) => {
    addToast({ title: 'Project created!', variant: 'success' })
    router.push(`/projects/${data.id}`)
  },
  onError: (error) => {
    addToast({ title: 'Failed to create project', variant: 'error' })
  },
})

const handleSubmit = () => {
  createProject.mutate({ title: 'My Project', content_type: 'youtube_video' })
}
```

**Mutation states:**
- `isPending` - Request in progress
- `isSuccess` - Request succeeded
- `isError` - Request failed
- `data` - Response data
- `error` - Error object

### Query Keys - Organize Cache

Query keys organize the cache. Similar keys group related data.

```tsx
export const projectKeys = {
  all: ['projects'] as const,  // All project queries
  list: (params?) => ['projects', 'list', params] as const,  // List view
  detail: (id) => ['projects', 'detail', id] as const,  // Single project
  workflow: (id) => ['projects', id, 'workflow'] as const,  // Workflow
}
```

**Cache invalidation examples:**
```tsx
// Invalidate all project queries
queryClient.invalidateQueries({ queryKey: projectKeys.all })

// Invalidate specific project
queryClient.invalidateQueries({ queryKey: projectKeys.detail('123') })

// Set data directly (optimistic update)
queryClient.setQueryData(projectKeys.detail('123'), updatedProject)
```

---

## 6. Complete Example: Project Detail Page

**File:** `frontend/apps/web/src/app/(workspace)/projects/[id]/page.tsx`

```tsx
'use client'

import { useParams } from 'next/navigation'
import {
  useProject,
  useProjectWorkflow,
  useStartWorkflow,
  useCancelWorkflow,
} from '@ai-video-studio/platform-sdk'

export default function ProjectDetailPage() {
  const { id } = useParams()

  // Fetch project data
  const { data: project, isLoading, error } = useProject(id as string)

  // Fetch workflow data
  const { data: workflow } = useProjectWorkflow(id as string)

  // Start workflow mutation
  const startWorkflow = useStartWorkflow({
    onSuccess: () => {
      addToast({ title: 'Workflow started', variant: 'success' })
    },
  })

  // Cancel workflow mutation
  const cancelWorkflow = useCancelWorkflow({
    onSuccess: () => {
      addToast({ title: 'Workflow cancelled', variant: 'info' })
    },
  })

  if (isLoading) return <div>Loading...</div>
  if (error) return <div>Error: {error.message}</div>

  return (
    <div>
      <h1>{project?.title}</h1>
      <Button onClick={() => startWorkflow.mutate(id as string)}>
        Start Workflow
      </Button>
      <Button onClick={() => cancelWorkflow.mutate(id as string)}>
        Cancel Workflow
      </Button>
    </div>
  )
}
```

**Flow:**
1. Page loads → `useProject` fetches project data from cache or API
2. `useProjectWorkflow` fetches workflow status
3. User clicks "Start Workflow" → `startWorkflow.mutate()` calls API
4. On success → cache is invalidated → data refetches automatically

---

## 7. Component-by-Component Hook Usage

### Login Page

**File:** `frontend/apps/web/src/app/login/page.tsx`

```tsx
// Local state hooks
const [email, setEmail] = useState('')
const [password, setPassword] = useState('')
const [loading, setLoading] = useState(false)

// Navigation hook
const router = useRouter()

// Zustand store hooks
const setUser = useAuthStore((s) => s.setUser)
const setTokens = useAuthStore((s) => s.setTokens)

// Toast hook
const { addToast } = useToast()
```

### Workspace Layout

**File:** `frontend/apps/web/src/app/(workspace)/layout.tsx`

```tsx
// Zustand store hooks
const isAuthenticated = useAuthStore((s) => s.isAuthenticated)
const isLoading = useAuthStore((s) => s.isLoading)

// Navigation hook
const router = useRouter()

// Custom hook for keyboard commands
useWorkspaceCommands()

// Effect for auth check
useEffect(() => {
  if (!isLoading && !isAuthenticated) {
    router.replace('/login')
  }
}, [isAuthenticated, isLoading, router])
```

### New Project Page

**File:** `frontend/apps/web/src/app/(workspace)/projects/new/page.tsx`

```tsx
// Local state hooks
const [step, setStep] = useState(0)
const [formData, setFormData] = useState({ title: '', content_type: '' })

// Navigation hook
const router = useRouter()

// TanStack Query mutation hook
const createProject = useCreateProject({
  onSuccess: (data) => {
    router.push(`/projects/${data.id}`)
  },
})
```

---

## 8. Hook Summary Table

| Hook Type | Purpose | Example Usage |
|-----------|---------|---------------|
| **useState** | Component local state | `const [count, setCount] = useState(0)` |
| **useEffect** | Side effects | `useEffect(() => { ... }, [deps])` |
| **useRouter** | Navigation | `const router = useRouter()` |
| **useAuthStore** | Global auth state | `const user = useAuthStore((s) => s.user)` |
| **useToast** | Notifications | `const { addToast } = useToast()` |
| **useQuery** | Fetch data (TanStack Query) | `const { data } = useProjects()` |
| **useMutation** | Modify data (TanStack Query) | `const create = useCreateProject()` |
| **useAsync** | Simplify async operations | `const { data, loading } = useAsync(fn)` |
| **useDebounce** | Delay updates | `const debounced = useDebounce(value, 500)` |
| **useLocalStorage** | Sync with localStorage | `const [theme, setTheme] = useLocalStorage('theme', 'light')` |
| **useMediaQuery** | Detect screen size | `const isMobile = useMediaQuery('(max-width: 768px)')` |
| **useOnlineStatus** | Detect internet | `const isOnline = useOnlineStatus()` |
| **usePrevious** | Track previous value | `const prev = usePrevious(value)` |
| **useWorkspaceCommands** | Register keyboard shortcuts | `useWorkspaceCommands()` |

---

## 9. Common Patterns

### Pattern 1: Form with State

```tsx
const [formData, setFormData] = useState({ email: '', password: '' })
const [loading, setLoading] = useState(false)

const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
  setFormData({ ...formData, [e.target.name]: e.target.value })
}

const handleSubmit = async (e: React.FormEvent) => {
  e.preventDefault()
  setLoading(true)
  try {
    await api.submit(formData)
  } finally {
    setLoading(false)
  }
}
```

### Pattern 2: Data Fetching with TanStack Query

```tsx
const { data, isLoading, error } = useQuery({
  queryKey: ['users'],
  queryFn: () => fetchUsers(),
})

if (isLoading) return <Spinner />
if (error) return <Error />
return <UserList users={data} />
```

### Pattern 3: Mutation with Cache Update

```tsx
const mutation = useMutation({
  mutationFn: updateUser,
  onSuccess: (data) => {
    queryClient.setQueryData(['users', data.id], data)
    queryClient.invalidateQueries({ queryKey: ['users'] })
  },
})
```

### Pattern 4: Effect with Cleanup

```tsx
useEffect(() => {
  const subscription = api.subscribe()
  return () => subscription.unsubscribe()
}, [])
```

---

## 10. Best Practices

1. **Extract custom hooks** for reusable logic
2. **Use TanStack Query** for server state (don't use useState for API data)
3. **Use Zustand** for global client state (auth, theme, etc.)
4. **Include all dependencies** in useEffect dependency array
5. **Clean up** effects (remove event listeners, clear timeouts)
6. **Use query keys** consistently for cache organization
7. **Optimize with useCallback/useMemo** only when needed (profile first)

---

## 11. Debugging Hooks

### Common Issues

**Issue 1: useEffect infinite loop**
```tsx
// BAD - Missing dependency
useEffect(() => {
  fetchData(count)
}, [])  // Should include [count]

// GOOD
useEffect(() => {
  fetchData(count)
}, [count])
```

**Issue 2: Stale closure**
```tsx
// BAD - Function recreated every render
useEffect(() => {
  const handler = () => console.log(count)
  window.addEventListener('click', handler)
  return () => window.removeEventListener('click', handler)
}, [])  // count is always 0

// GOOD - Use useCallback
const handler = useCallback(() => console.log(count), [count])
useEffect(() => {
  window.addEventListener('click', handler)
  return () => window.removeEventListener('click', handler)
}, [handler])
```

**Issue 3: Query not refetching**
```tsx
// Solution: Invalidate cache after mutation
const mutation = useMutation({
  mutationFn: updateData,
  onSuccess: () => {
    queryClient.invalidateQueries({ queryKey: ['data'] })
  },
})
```

### Debug Tools

- **React DevTools** - Inspect component state and hooks
- **TanStack Query DevTools** - Inspect query cache and mutations
- **Console.log** - Debug hook values

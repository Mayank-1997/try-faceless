# Phase 1 Python Deep Dive — Taught Through Your Own Project

> **Purpose:** Master every Phase 1 concept by seeing *where, how, and why* it is used inside `youtube_automation`. Every answer references a real file, class, or function — you can open the code while reading.
>
> **How to use:** Read the section's diagram → open the referenced file → read each question and try to answer before reading → then verify against the code.

## Project Map — Where Each Concept Lives

| Phase 1 topic | Primary file(s) in this project |
|---|---|
| Functions, closures, decorators | `core/config.py` (`lru_cache`), `presentation/main.py` (`asynccontextmanager`), `ai/agents/base.py` (template method), `celery_app.task` in `workflow_tasks.py` |
| Classes & data models | `workflow/state.py` (`WorkflowState`), `domain/entities/project.py`, `core/interfaces.py` |
| Iterators & generators | `ai/gateway/llm_gateway.py` (`stream`), `ai/providers/gemini.py`, `infrastructure/database/engine.py` (`get_db_session`), `conftest.py` fixtures |
| Context managers | `persistence/unit_of_work.py`, `presentation/main.py` (lifespan), `infrastructure/storage/local.py`, `ai/providers/stock.py` (`httpx.AsyncClient`) |
| Exceptions | `core/exceptions.py` (full hierarchy), `ai/gateway/llm_gateway.py` (retry/raise), `workflow_tasks.py` (failure handling) |
| Type hints & generics | Every file (`from __future__ import annotations`), `core/interfaces.py` (`TypeVar`, `Generic`), `AsyncIterator`, `Optional`/`Union` unions |
| Dataclasses & Pydantic | `workflow/retry_policy.py` (`@dataclass`), `core/interfaces.py` (`ProviderConfig`), `core/config.py` (`BaseSettings`), `workflow/state.py` (`BaseModel`) |
| Modules & packaging | `backend/pyproject.toml`, `src/` package layout, `__init__.py`, lazy imports inside functions (`unit_of_work.py`, `workflow_tasks.py`) |
| Dependency management / DI | `application/di/container.py`, `application/di/dependencies.py` (FastAPI `Depends`) |
| File & network I/O | `infrastructure/storage/local.py` (`Path`), `ai/providers/stock.py` (`httpx`), `ai/prompts/prompt_manager.py` |
| Threading vs multiprocessing | Celery `--pool=solo`, `asyncio.to_thread` in `ai/providers/*`, `asyncio.create_subprocess_exec` (FFmpeg) |
| asyncio / event loop | `workflow_tasks.py` (`asyncio.run`), `generation/concurrency.py` (semaphores), `event_bus.py` (`gather`), `engine.py` (`wait_for`) |
| Memory model / mutability | `workflow/state.py` (shared mutable `WorkflowState`), `project.py` (`list`/`dict` defaults), `llm_gateway.py` (`self._cache`) |
| Testing with pytest | `backend/tests/conftest.py`, `backend/tests/unit/*.py` |
| Mocking & DI in tests | `tests/mocks/providers.py`, `tests/unit/test_llm_gateway.py` (`MockRegistry`) |
| Logging & debugging | `core/logging.py` (structlog), `_attach_project_log_handler` in `workflow_tasks.py` |

---

## Section 1 — Functions, Closures, and Decorators (Q1–Q25)

### Workflow: how a decorator wraps a function

```text
@celery_app.task(name="...")
def execute_workflow_task(...):        # original function

            │
            ▼  decoration happens at import time
execute_workflow_task = celery_app.task(name="...")(execute_workflow_task)
            │
            ▼  result: a Celery "Task" object that queues work
.execute_workflow_task.delay(...)  →  pushed onto Redis  →  worker runs it
```

### Q1. In `workflow_tasks.py`, what does `@celery_app.task(name="...")` on `execute_workflow_task` actually do?

**Answer:** `celery_app.task(...)` is a *decorator factory* — calling it returns a decorator, which wraps `execute_workflow_task` and registers it as a Celery task object instead of a plain function. Now the name `execute_workflow_task` refers to a Task that supports `.delay()`/`.apply_async()`.
**Reference:** `backend/src/infrastructure/tasks/workflow_tasks.py:516` and the app in `backend/src/infrastructure/tasks/celery_app.py:18`.

### Q2. Why does the decorator accept `name="src.infrastructure.tasks.workflow_tasks.execute_workflow_task"`?

**Answer:** Celery needs a stable, unique task name to serialize work onto the Redis queue. The worker looks up this exact name. If renamed inconsistently, queued jobs would fail to resolve.
**Reference:** `workflow_tasks.py:516`.

### Q3. `core/config.py` uses `@lru_cache` on `get_settings()`. What problem does it solve?

**Answer:** `get_settings()` parses environment variables and builds nested Pydantic models — expensive work. `lru_cache` caches the *one* result so every call returns the same `Settings` object. This gives a singleton without a global variable.
**Reference:** `backend/src/core/config.py` — `get_settings()` (imported `from functools import lru_cache` at line 18).

### Q4. Why is `lru_cache` a *function that returns a wrapper*? Trace `functools.wraps` behavior.

**Answer:** A decorator replaces `f` with `wrapper`. `lru_cache` returns a wrapper that checks a dict keyed by arguments: hit → return cached, miss → call `f`, store, return. `functools.wraps` copies `__name__`/`__doc__` so introspection still shows the original function. This project doesn't hand-write `wraps`, but `@asynccontextmanager`, `@pytest.fixture`, and `@celery_app.task` all preserve metadata internally the same way.
**Reference:** backend/src/core/config.py (lru_cache), presentation/main.py (asynccontextmanager), celery_app.task.

### Q5. In `main.py`, `lifespan` is decorated with `@asynccontextmanager`. How does that single `yield` split startup/shutdown?

**Answer:** `asynccontextmanager` turns an async generator into a context manager. Everything **before** `yield` runs at startup; the code **after** `yield` runs at shutdown (even on error). FastAPI calls `__aenter__` before serving and `__aexit__` on shutdown.
**Reference:** `backend/src/presentation/main.py:37-39` (decorator) and `main.py:99` (`yield`), shutdown at `main.py:101-109`.

### Q6. Where does the project build a *closure-like* delayed call? What does `asyncio.to_thread(self._generate_image_sync, ...)` capture?

**Answer:** `asyncio.to_thread(fn, *args)` captures the bound method `self._generate_image_sync` and its args — the bound method is a closure over `self`. The worker thread later executes it, reading `self`'s attributes at that time.
**Reference:** `backend/src/ai/providers/imagen.py:128` and `google_tts.py:68`, `veo.py:67`, `gemini.py:121`.

### Q7. `dependencies.py` functions like `get_llm_gateway(request)` are used with `Depends(...)`. How is this a closure/factory pattern?

**Answer:** FastAPI's `Depends` calls the dependency function per-request and injects the return value. Each `get_*` function closes over the *parameter name* pattern and delegates to `get_container`, producing a service-specific accessor without duplicating logic.
**Reference:** `backend/src/application/di/dependencies.py:51-108`.

### Q8. Why are methods in `ai/agents/base.py` called with `self` — what does the bound-method mechanism do?

**Answer:** `agent.execute(state)` is sugar for `BaseAgent.execute(agent, state)`. Python descriptors (`function.__get__`) bind the instance to `self`, creating a bound method — a closure that remembers the receiver.
**Reference:** `backend/src/ai/agents/base.py` — `BaseAgent` execution lifecycle (template method around `run`/`_execute`).

### Q9. What is the "decorator stacking" in `core/config.py` `@computed_field @property`?

**Answer:** Decorators apply bottom-up: `property` first makes `url` a descriptor, then Pydantic's `computed_field` registers it as a serializable computed field. Order matters — swapping them breaks the contract.
**Reference:** `core/config.py:41-49` (`url`), `:51-60` (`sync_url`), `:71-75` (`RedisSettings.url`).

### Q10. Why is `execute_workflow_task` a *sync* function wrapping `asyncio.run` — why can't Celery run `async def` directly?

**Answer:** Celery (this version) is synchronous — it calls the function in a worker thread/process. An `async` function would return a coroutine, never awaited. So the sync task spins up a fresh event loop with `asyncio.run(_run_workflow(...))`.
**Reference:** `workflow_tasks.py:516-519`.

### Q11. What is the risk of `lru_cache` on `get_settings()` during tests?

**Answer:** The cached `Settings` object persists across tests. If a test mutates `os.environ`, the cache is stale — you must call `get_settings.cache_clear()`. The project mitigates this by having `ConfigService`/`ServiceContainer` as injectable services.
**Reference:** `core/config.py`, and the DI layer in `application/di/container.py`.

### Q12. `RetryExecutor.execute(func, *args, **kwargs)` takes `*args/**kwargs`. How does this make it generic?

**Answer:** It accepts any callable and arbitrary arguments — a *wrapper decorator expressed as a method*. Internally it forwards them: `await func(*args, **kwargs)`. This decouples retry logic from the wrapped signature.
**Reference:** `backend/src/workflow/retry_policy.py:177-199`.

### Q13. In `dependencies.py`, why do all `get_*` functions take `request: Request` instead of `app`?

**Answer:** FastAPI injects the current `Request` per HTTP call. The function then reads `request.app.state.container` — the DI container stored at startup. Using `Request` keeps it request-scoped and testable via `TestClient`.
**Reference:** `application/di/dependencies.py:25-43` (`get_container`).

### Q14. `main.py` defines `lifespan` as an *async generator function*. What two roles does it play?

**Answer:** As an `@asynccontextmanager`, its `yield` suspends during the "with" body — which for FastAPI is *the entire app lifetime*. Pre-`yield` = startup init (DB, Redis, container); post-`yield` = shutdown cleanup.
**Reference:** `presentation/main.py:37-109`.

### Q15. How does `get_logger(__name__)` use a function parameter to create namespaced loggers?

**Answer:** `__name__` resolves to the module's dotted path (e.g., `src.ai.gateway.llm_gateway`). structlog returns a bound logger carrying that name, so each module's logs are attributable without extra config.
**Reference:** `backend/src/core/logging.py:84-91`; call sites like `ai/gateway/llm_gateway.py:68`.

### Q16. Why does `workflow_tasks._save_workflow_state` catch its own exception and return `""`?

**Answer:** It's a *boundary function*: persisting state to storage must not crash the workflow. On failure it logs and returns empty string, letting the caller decide (`if state_key:`). This is a deliberate "soft-fail" contract.
**Reference:** `workflow_tasks.py:511-513`.

### Q17. What is a *closure* in this codebase's `asyncio.to_thread(self._generate_image_sync, ...)`?

**Answer:** `self._generate_image_sync` evaluates to a bound method object that closes over `self`. When executed in the thread pool, it still references the provider instance — captured state lives on `self`.
**Reference:** `ai/providers/imagen.py:128`.

### Q18. How does `pytest.fixture` work like a decorator-factory?

**Answer:** `@pytest.fixture(scope="function")` registers the function as a fixture provider. pytest calls it (handling sync/async via `pytest_asyncio`), injects the yielded value into tests, and runs post-yield teardown — same lifecycle as a context manager.
**Reference:** `backend/tests/conftest.py:28-46`.

### Q19. Why does `config.py` use `alias="POSTGRES_HOST"` on `Field`?

**Answer:** The alias maps the Python attribute `host` to the env var `POSTGRES_HOST`. This decouples internal names from external `.env` keys — a function-level concern (parameter mapping) surfaced declaratively.
**Reference:** `core/config.py:31-38`.

### Q20. What does `functools.wraps` preserve, and why does the project rely on it indirectly?

**Answer:** It copies `__name__`, `__doc__`, `__module__`, `__dict__`, `__wrapped__` to the wrapper. `asynccontextmanager`, `lru_cache`, Celery's task, and pytest's fixture all use it so debugging/introspection still sees the original function identity.
**Reference:** backend/src/core/config.py (lru_cache), presentation/main.py (asynccontextmanager), celery_app.py task registration.

### Q21. In `llm_gateway.stream`, why is `yield` inside `try/except` — what exception becomes a retryable failure?

**Answer:** If `provider.stream` raises mid-iteration, the generator's `yield` loop exits via the exception path. The `except` logs and re-raises as `LLMGatewayError`, converting provider errors into a domain exception.
**Reference:** `ai/gateway/llm_gateway.py:306-336`.

### Q22. How do default-argument evaluation and `config or ConfigService()` in `ServiceContainer.__init__` differ?

**Answer:** `config or ConfigService()` runs at *call time*, creating a fresh default per call — safe. If it were `def __init__(self, config=ConfigService())`, the default would be created once at `def` time and shared (mutable default trap). The `or` pattern avoids this.
**Reference:** `application/di/container.py:52-59`.

### Q23. Why is `_get_provider_semaphore`/`_get_project_semaphore` a memoization pattern rather than a decorator?

**Answer:** They lazily create and cache `asyncio.Semaphore(limit)` in dicts keyed by provider/project — same result as `lru_cache` but with per-key limits and manual invalidation (`set_provider_limit` replaces the semaphore).
**Reference:** `generation/concurrency.py:81-93`.

### Q24. `RetryPolicies.PROVIDER` is a class attribute holding an instance — how is that like a module-level singleton?

**Answer:** `RetryPolicies` is a namespace of pre-built `RetryPolicy` instances. Because `RetryPolicy` is `frozen=True`, these shared objects are safely immutable — no accidental mutation across users.
**Reference:** `workflow/retry_policy.py:90-136`.

### Q25. What happens if you call `execute_workflow_task(...)` directly instead of `.delay()`?

**Answer:** With `@celery_app.task`, calling it executes synchronously in the current process (no queue). `.delay()` serializes the call to Redis; the Celery worker picks it up. Direct call is useful for debugging/tests; `.delay()` is production.
**Reference:** `workflow_tasks.py:516-519`; Celery config in `celery_app.py:24`.

---

## Section 2 — Classes and Data Models (Q26–Q50)

### Diagram: the class hierarchy in this project

```text
Exception                          ABC
   │                                │
   ├── AppError                     ├── LLMProvider ──► GeminiProvider (real)
   │      ├── DomainError           ├── ImageProvider ──► ImagenProvider / MockImageProvider
   │      │      ├── EntityNotFoundError    StorageProvider ──► LocalStorageProvider / MockStorageProvider
   │      │      └── ...            └── VoiceProvider ──► GoogleTTS / EdgeTTS / MockVoiceProvider
   │      └── InfrastructureError
   │
   Pydantic BaseModel                dataclass (frozen)
   ├── WorkflowState                ├── ProviderConfig
   ├── ResearchData, ScriptData...  ├── HealthStatus
   ├── DatabaseSettings (BaseSettings) └── RetryPolicy / RetryResult
   └── AgentResult                  │
                                    └── plain class (domain entity)
                                        └── Project, Scene, Asset
```

### Q26. Why does `core/interfaces.py` use `ABC` + `@abstractmethod` for `LLMProvider`?

**Answer:** An abstract base class defines a contract that subclasses *must* implement (`generate`, `generate_json`, `stream`, `count_tokens`, `calculate_cost`, `health_check`, `shutdown`). Instantiating `LLMProvider()` directly raises `TypeError`, enforcing the interface.
**Reference:** `backend/src/core/interfaces.py:70-158`.

### Q27. Why does `MockLLMProvider` inherit `LLMProvider` instead of duck-typing?

**Answer:** Inheriting guarantees the mock implements every abstract method — the class can't even be created otherwise. It gives compile-time (well, instantiation-time) contract checking for free.
**Reference:** `backend/tests/mocks/providers.py:24-79`.

### Q28. `Project` in `domain/entities/project.py` is a plain class, not a dataclass or BaseModel — why?

**Answer:** It's a *domain entity* — its identity is `self.id` (a UUID), not field equality. It needs custom `__init__`, business methods, and no ORM/validation coupling. Pure classes keep domain logic independent.
**Reference:** `backend/src/domain/entities/project.py:20-80`.

### Q29. Why does `Project.__init__` use `*` to force keyword-only arguments?

**Answer:** With ~15 parameters, positional calls like `Project(id, owner_id, "t", "", "en", ...)` would be unreadable and error-prone. `*,` forces `Project(owner_id=..., title=...)`, self-documenting the call.
**Reference:** `domain/entities/project.py:49-71`.

### Q30. `Project.__init__` has `tags: list[str] | None = None` then `self.tags = tags or []`. Why not `tags: list = []`?

**Answer:** A `list` default is evaluated once at `def` time and shared across all instances — mutating one project's tags would leak to others. Using `None` + `or []` creates a fresh list per call.
**Reference:** `domain/entities/project.py:63-64`.

### Q31. What is `model_config = {"arbitrary_types_allowed": True}` on `WorkflowState`?

**Answer:** Pydantic normally validates types it knows. `arbitrary_types_allowed` tells it to accept non-standard types (like enums, custom objects) without trying to coerce them — needed for `ProjectInputType`, `AgentType` etc. fields.
**Reference:** `workflow/state.py:448`.

### Q32. Why does `WorkflowState` define `@property is_complete` instead of a field?

**Answer:** `is_complete` is *derived* — it's a calculation over `execution.completed_agents`, `failed_agents`, and `rendering.status`. A property keeps it always consistent and read-only; a field could drift out of sync.
**Reference:** `workflow/state.py:483-490`.

### Q33. `HealthStatus` is a frozen dataclass with `latency_ms: int | None = None`. What does `frozen=True` enforce?

**Answer:** `frozen=True` makes instances immutable — `hs.latency_ms = 5` raises `FrozenInstanceError`. It makes the object hashable and safe to share/cache, matching the "value object" role.
**Reference:** `core/interfaces.py:57-64`.

### Q34. In `retry_policy.py`, `RetryPolicies` is a class holding only class attributes — why not a module dict?

**Answer:** A class gives namespace + discoverability (`RetryPolicies.PROVIDER`) and allows docstrings on each preset. Attributes are accessible without instantiation — it's a static registry.
**Reference:** `workflow/retry_policy.py:90-136`.

### Q35. `ServiceContainer` sets attributes like `self.llm_gateway: Any = None` in `__init__` — why pre-declare `None`?

**Answer:** It documents the container's surface area and prevents `AttributeError` before `initialize()`. Type checkers also see the intended shape even though values are initially `None`.
**Reference:** `application/di/container.py:63-78`.

### Q36. Why does `UnitOfWork` have `@property session` that raises `RuntimeError` if `_session` is `None`?

**Answer:** It enforces the invariant "session exists only inside `async with`". Accessing `uow.session` outside raises a clear error instead of a confusing `AttributeError` on `None`.
**Reference:** `backend/src/persistence/unit_of_work.py:55-60`.

### Q37. `PromptExecutor._history` tracks executions in memory — what class-level design does this show?

**Answer:** It shows *encapsulated mutable state*: the list is private (`_history`), mutated only through methods, and scoped to the executor instance. This contrasts with module-global state.
**Reference:** `backend/src/ai/agents/prompt_executor.py`.

### Q38. How does `class AppError(Exception)` use class attributes `code`/`status_code` as a template?

**Answer:** Subclasses override `code` and `status_code` at class level. The base `__init__`/`__str__` uses them polymorphically — each subclass gets correct formatting without overriding `__str__`.
**Reference:** `backend/src/core/exceptions.py:13-32`.

### Q39. `EntityNotFoundError.__init__(entity_name, entity_id=None)` builds its own message — why encapsulate formatting?

**Answer:** Callers just say `EntityNotFoundError("Project", pid)`; the exception formats `"Project with id '...' not found"`. Centralizing the message keeps API error responses consistent.
**Reference:** `core/exceptions.py:45-55`.

### Q40. Why does `LLMGateway` store `self._registry` and `self._config` as private attributes?

**Answer:** Underscore prefix signals "internal — don't touch". Encapsulation lets `LLMGateway` change its provider-resolution logic without breaking callers that should only call `generate()`.
**Reference:** `ai/gateway/llm_gateway.py` — `__init__` and `_get_primary_provider`.

### Q41. `AgentResult(BaseModel)` carries ~10 fields — why is a model better than a tuple/dict here?

**Answer:** Named fields with types are self-documenting, validate on construction, serialize cleanly to JSON for LangGraph/DB storage, and allow `model_dump()` for checkpointing.
**Reference:** `backend/src/ai/agents/base.py:85-99`.

### Q42. `ExecutionStatus.node_history: list[NodeExecutionRecord]` — why is a nested model list used instead of dicts?

**Answer:** `NodeExecutionRecord` gives typed fields (`node_name`, `execution_time_ms`, `cost_usd`), a `duration_seconds` property, and validation. Dicts would be untyped and error-prone.
**Reference:** `workflow/state.py:289-310, 343`.

### Q43. Why does `ConcurrencyManager` keep `self._provider_semaphores: dict[str, asyncio.Semaphore]` private and expose `set_provider_limit`?

**Answer:** Directly mutating the dict could leave limits and semaphores out of sync. The method rebuilds the semaphore when the limit changes — encapsulating the consistency rule.
**Reference:** `generation/concurrency.py:59-68`.

### Q44. What does `super().__init__(message)` in `AppError.__init__` do?

**Answer:** It initializes the `Exception` base so `str(exc)`, `repr()`, traceback formatting work. The subclass then adds `self.message`, `self.code`, `self.status_code`.
**Reference:** `core/exceptions.py:23-29`.

### Q45. Why are dataclasses chosen for `ProviderConfig`/`HealthStatus`/`RetryPolicy` instead of BaseModel?

**Answer:** These are simple value objects needing no JSON validation/serialization — dataclasses are lighter, standard-library, and `frozen=True` gives hashability for caching keys.
**Reference:** `core/interfaces.py:42-64`, `workflow/retry_policy.py:19-43`.

### Q46. `WorkflowState` is a BaseModel but nodes mutate it (`state.research = ...`). How is mutability handled?

**Answer:** Pydantic models are mutable by default (fields are settable). The workflow relies on shared mutation — each node receives the same `state` object, modifies fields, returns it. `model_config` allows the enum types.
**Reference:** `workflow/state.py:395-448` and node usage pattern documented at `state.py:26-29`.

### Q47. `ExecutionStatus` has methods `mark_agent_complete`, `mark_agent_failed`, `record_node` — why put behavior on the model?

**Answer:** These methods encapsulate state-transition rules (e.g., only append if not present, update `updated_at`). Putting them on the class keeps `WorkflowState` objects from being anemic bags of fields.
**Reference:** `workflow/state.py:356-389`.

### Q48. How does `SceneData`/`AssetData` list field avoid the mutable-default bug?

**Answer:** `Field(default_factory=list)` calls `list()` per instance, giving each `WorkflowState` its own list — the correct alternative to `scenes: list = []`.
**Reference:** `workflow/state.py:430-431`.

### Q49. `LocalStorageProvider` has `_initialized: bool` flag plus `_ensure_initialized()` — what pattern is this?

**Answer:** Guarded initialization — methods call `_ensure_initialized()` to enforce "call `initialize()` first". It's a lightweight state machine (uninit → init) enforced by the class.
**Reference:** `infrastructure/storage/local.py:22-48`.

### Q50. Why does `Presentation/main.py` create `ServiceContainer` inside `lifespan` and stash it on `app.state`?

**Answer:** `app.state` is request-scoped storage on the FastAPI app. Attaching the container there makes it reachable from every route via `Depends(get_container)` without a global module-level variable.
**Reference:** `presentation/main.py:57-60`; consumed by `application/di/dependencies.py:37`.

---

## Section 3 — Iterators and Generators (Q51–Q75)

### Diagram: async generator streaming an LLM response

```text
provider.stream(prompt)                LLMGateway.stream
        │ produces chunks lazily              │ yields StreamingChunk
        ▼                                     ▼
   "The" ──► async for text_chunk in ... ──► yield StreamingChunk(chunk="The", index=0)
   "quick" ──► ...                          ──► yield StreamingChunk(chunk="quick", index=1)
   ...                                      ──► yield StreamingChunk(chunk="", is_final=True)
        (pull-based: nothing runs until consumed)
```

### Q51. `llm_gateway.stream` is an `async def` with `yield` — what does calling it return?

**Answer:** Calling it returns an *async generator object* — no code runs yet. Iterating with `async for` pulls chunks; each `yield` suspends the function until the consumer requests the next chunk.
**Reference:** `ai/gateway/llm_gateway.py:287-336`.

### Q52. Why does `stream` yield `StreamingChunk` objects instead of plain strings?

**Answer:** Each chunk carries metadata (`chunk_index`, `is_final`, `correlation_id`) — a typed envelope for observability and downstream composition. Raw strings would lose tracing context.
**Reference:** `llm_gateway.py:314-328`.

### Q53. `conftest.py`'s `test_db` is `async def` with `yield` — what is it?

**Answer:** It's an async generator fixture. pytest-asyncio treats the yielded value as the fixture and resumes the generator for teardown (dropping tables, disposing engine) after the test.
**Reference:** `backend/tests/conftest.py:28-46`.

### Q54. `get_db_session` in `engine.py` is an async generator — how does FastAPI use it?

**Answer:** FastAPI calls `async with` semantics on the dependency: pre-`yield` = create session, `yield session` = inject, post-`yield` = close/rollback. This is the "resource generator" dependency pattern.
**Reference:** `backend/src/infrastructure/database/engine.py` — `get_db_session` (`yield session`).

### Q55. `gemini.py` yields `chunk.text` inside a loop — what makes this lazy?

**Answer:** The `yield` means each chunk is produced only when the consumer iterates. If the caller stops early (e.g., first 3 chunks), the SDK stops streaming — saving tokens and time.
**Reference:** `backend/src/ai/providers/gemini.py:191`.

### Q56. In `mocks/providers.py`, `MockLLMProvider.stream` yields `"word "` strings — why does this test streaming without a network?

**Answer:** The mock implements the same async-iterator contract (`async def` + `yield`). Tests consume it with `async for`, exercising the gateway's chunk-loop logic deterministically.
**Reference:** `tests/mocks/providers.py:61-63`.

### Q57. `local.py`'s `list_files` returns `list[str]` built in a loop — why not a generator?

**Answer:** The callers need a materialized list (for length checks, slicing to `limit`). Lazy evaluation would complicate the interface; here eager collection is simpler and bounded by `limit`.
**Reference:** `infrastructure/storage/local.py:149-177`.

### Q58. `ExecutionStatus.get_node_history(node_name)` returns `list(...)` or a filtered list — iterator vs list?

**Answer:** It returns `list(self.node_history)` (a copy) or a list comprehension. A copy prevents callers from mutating the internal history — encapsulation over laziness.
**Reference:** `workflow/state.py:380-384`.

### Q59. `os.walk` in `local.py` is itself a generator — how does the code consume it?

**Answer:** `for root, _, files in os.walk(...)` pulls one directory tuple at a time. Laziness means huge directories don't load all paths at once.
**Reference:** `local.py:169`.

### Q60. What is the difference between `async for` and `for` in `llm_gateway.stream`?

**Answer:** `async for` uses `__aiter__`/`__anext__` on an async iterator and can await between items — needed for I/O streaming. Plain `for` uses `__iter__`/`__next__` and blocks synchronously.
**Reference:** `llm_gateway.py:307`.

### Q61. Why does `stream` end by yielding a final `StreamingChunk(is_final=True)`?

**Answer:** It signals stream completion explicitly so consumers can distinguish "no more data" from "error/aborted". A clean sentinel improves downstream state handling.
**Reference:** `llm_gateway.py:322-328`.

### Q62. `State` mutation across LangGraph nodes — is `WorkflowState` an iterator?

**Answer:** No — it's a mutable container passed node-to-node. Iteration happens over `state.scenes`/`state.assets` (lists), not over the state itself.
**Reference:** `workflow/state.py` and node consumption pattern in `workflow/base_node.py`.

### Q63. `conftest.py` `event_loop` fixture yields `loop` then `loop.close()` — what cleanup guarantee does `yield` give?

**Answer:** Code after `yield` in a fixture runs during teardown *even if the test raised*. This guarantees `loop.close()` runs, preventing "Task was destroyed" warnings.
**Reference:** `tests/conftest.py:20-25`.

### Q64. `dict.get_providers_by_type` returns `list[...]` — could it be an iterator?

**Answer:** It returns a list because callers may iterate multiple times or need `.sort`/indexing. Returning an iterator would exhaust after one pass.
**Reference:** `ai/providers/registry.py` — `get_providers_by_type`.

### Q65. `range(1, retries + 1)` in `_call_with_retry` — is this lazy?

**Answer:** `range` is lazy — it computes bounds and yields ints on demand, using O(1) memory regardless of `retries`. `list(range(...))` would materialize all values.
**Reference:** `ai/gateway/llm_gateway.py:418`.

### Q66. `get_assets_for_scene` uses `[a for a in self.assets if ...]` — why a list comp, not a generator?

**Answer:** A list comp signals "consume all matches now, return a real list". A generator `(a for ...)` would be single-use; downstream code likely iterates the result multiple times.
**Reference:** `workflow/state.py:472-481`.

### Q67. `MockLLMProvider.stream` uses `yield` inside a `for` — how does this differ from `return`?

**Answer:** `yield` produces a sequence lazily across many resumptions; `return` would send one value and end the generator. `yield` allows the `async for` to see word-by-word chunks.
**Reference:** `tests/mocks/providers.py:61-63`.

### Q68. Why is `AsyncIterator` the return type of `LLMProvider.stream` in the ABC?

**Answer:** `AsyncIterator` promises the object is consumable with `async for` without requiring a specific concrete class. This lets gateways/producers vary while the contract stays stable.
**Reference:** `core/interfaces.py:114` (`async def stream(...) -> AsyncIterator[str]`).

### Q69. `asyncio.gather(*handlers)` in `event_bus.py` — how does it relate to iteration?

**Answer:** `gather` accepts a variadic iterable of awaitables and schedules them concurrently, returning results in order. It "iterates" the handler coroutines to launch them.
**Reference:** `backend/src/application/services/event_bus.py:148`.

### Q70. `conftest.py` `test_db` yields inside `async with session_factory()` — what does this compose?

**Answer:** It composes async context management + generation: the `async with` guarantees session close, `yield` hands the session to the test, then post-`yield` teardown drops tables.
**Reference:** `tests/conftest.py:42-46`.

### Q71. Why does `llm_gateway.stream` wrap provider errors in `LLMGatewayError` inside the generator?

**Answer:** The `try/except` around the `async for` converts provider exceptions (e.g., Gemini quota) into the domain exception, so callers catch one type. It keeps the generator's error contract clean.
**Reference:** `llm_gateway.py:330-336`.

### Q72. What is `StopIteration` vs `StopAsyncIteration` in this codebase?

**Answer:** `StopIteration` ends sync generators (`__next__` exhaustion). `StopAsyncIteration` ends async generators (`__anext__` exhaustion). The project relies on both for `for`/`async for` termination.
**Reference:** backend/src/ai/gateway/llm_gateway.py (async generator), backend/tests/conftest.py (async fixtures).

### Q73. `dependencies.py` `get_*` functions return services, not generators — when would they be generators?

**Answer:** For request-scoped resources needing cleanup (like `get_db_session`), the dependency is a generator so FastAPI runs teardown after the response. `get_container`/`get_llm_gateway` return shared singletons — no per-request cleanup needed.
**Reference:** `application/di/dependencies.py:25-43` vs `infrastructure/database/engine.py:get_db_session`.

### Q74. `workflow_tasks` `while current_step != COMPLETED` — is this iterator-like?

**Answer:** It's a state-machine loop driven by DB-persisted steps, not an iterator — each iteration fetches the next step from the service, similar to a cursor over workflow steps.
**Reference:** `workflow_tasks.py:594-641`.

### Q75. Why is laziness important for the `stream` path vs `generate`?

**Answer:** `generate` awaits the full response — fine for batch scripts. `stream` yields tokens as they arrive, enabling real-time UI updates and early cancellation. Laziness = responsiveness + lower memory for large outputs.
**Reference:** `llm_gateway.py:287` vs `generate` methods.

## Section 4 — Context Managers (Q76–Q100)

### Diagram: where `with`/`async with` appear in the request + workflow lifecycle

```text
HTTP request ──► Depends(get_container) ──► route handler
                                                │
 lifespan (asynccontextmanager)                 ▼
   ├─ before yield: init DB/Redis/container   async with session_factory() as session
   ├─ yield: app serves requests                  │  UnitOfWork.__aenter__ → session + repos
   └─ after yield: shutdown container/engine      │  repo.create(...) ... commit or rollback
                                                  ▼ UnitOfWork.__aexit__ → close

Celery worker ──► execute_workflow_task ──► asyncio.run(_run_workflow)
                                                │
                                    async with session_factory() as session
                                    async with engine.begin() as conn   (main.py lifespan too)
                                    with/try ... finally: detach log handler
```

### Q76. `UnitOfWork` implements `__aenter__`/`__aexit__` — what does `async with uow` guarantee?

**Answer:** `__aenter__` creates the session and registers repositories; `__aexit__` rolls back on exception, otherwise leaves `commit()` to explicit call, then closes the session. The `async with` guarantees cleanup on success *and* failure.
**Reference:** `backend/src/persistence/unit_of_work.py:62-75`.

### Q77. In `__aexit__`, why does it check `exc_type is not None` to decide rollback?

**Answer:** `__aexit__` receives the exception info if the `with` block raised. `exc_type is not None` means failure → `rollback()`. On clean exit, it leaves the session for the caller's `await uow.commit()`.
**Reference:** `unit_of_work.py:69-75`.

### Q78. `main.py`'s `lifespan` uses `async with engine.begin() as conn` — what does `begin()` context-manage?

**Answer:** `engine.begin()` returns a connection with an open transaction. On `__aexit__`, it commits if no exception, rolls back if there was one, and releases the connection to the pool.
**Reference:** `presentation/main.py:65-76`.

### Q79. `async with AsyncSessionLocal() as session` in `main.py` — what does the session context manage?

**Answer:** `AsyncSession.__aenter__` returns the session; `__aexit__` closes it, rolling back any open transaction. This bounds the ORM session's DB connection to the seeding block.
**Reference:** `presentation/main.py:84-87`.

### Q80. `stock.py` does `async with httpx.AsyncClient(...) as client` — what resources does this manage?

**Answer:** The HTTP client holds a connection pool (TCP sockets). `__aenter__`/`__aexit__` open and cleanly close it, preventing socket/file-descriptor leaks per request.
**Reference:** `backend/src/ai/providers/stock.py:54`.

### Q81. `file_path.write_bytes(data)` in `local.py` — does this use a context manager internally?

**Answer:** `Path.write_bytes` opens the file, writes, and closes internally (using `with` in its own implementation). The caller doesn't need `open()`/`close()` — the method is a small resource-manager.
**Reference:** `infrastructure/storage/local.py:76-81`.

### Q82. Why does `workflow_tasks.py` use `try/finally` around `container.shutdown()` instead of a context manager?

**Answer:** `ServiceContainer` was designed with `initialize()`/`shutdown()` methods, not `__aenter__`/`__aexit__`. `try/finally` achieves the same guarantee — `shutdown()` runs even if `_create_step_output` raises.
**Reference:** `workflow_tasks.py:699` (finally block).

### Q83. `conftest.py` `test_db` does `async with engine.begin()` then `yield session` — why is `yield` inside the context?

**Answer:** It composes two resources: the engine transaction creates all tables, then the session is yielded inside that still-open block. After the test, teardown drops tables and disposes the engine — ordered resource teardown.
**Reference:** `tests/conftest.py:35-46`.

### Q84. `AsyncSessionLocal()` in `main.py` is `async_sessionmaker` — why is `session_factory()` itself a context manager?

**Answer:** `async_sessionmaker` is a factory; calling it returns an `AsyncSession` that is itself an async context manager (`async with session`). The `with` closes the session on exit.
**Reference:** `main.py:84` and `workflow_tasks.py:551`.

### Q85. `prompt_manager.py` reads files — why should prompt loading use `with open(...)`?

**Answer:** File handles are OS resources limited per process. `with open()` calls `__exit__` to close the descriptor immediately after reading, preventing leaks across many prompt loads.
**Reference:** `ai/prompts/prompt_manager.py:128-131`.

### Q86. `ServiceContainer.shutdown` iterates services and calls `await service.shutdown()` — is this a context manager?

**Answer:** No — it's a composite cleanup method, not `__aexit__`. But conceptually it plays the "post-yield shutdown" role inside `lifespan`, which *is* a context manager (`asynccontextmanager`).
**Reference:** `application/di/container.py:113-140`; used in `main.py:103`.

### Q87. `workflow_tasks` uses `try: ... finally: _detach_log_handler(...)` — why `finally` specifically?

**Answer:** The log handler must be detached whether the workflow succeeds, fails, or is cancelled. `finally` runs on all exits — return, exception, or break — making cleanup unconditional.
**Reference:** `workflow_tasks.py` — `finally` after the session block (and `_attach_project_log_handler` at `:548`).

### Q88. `contextlib.ExitStack` vs `@asynccontextmanager` — which does this project prefer and why?

**Answer:** It prefers `@asynccontextmanager` (e.g., `lifespan`) and explicit `try/finally` (workflow task) rather than `ExitStack`, because the resource graph is small and fixed. `ExitStack` would shine for dynamic resource counts (e.g., N providers to open).
**Reference:** `main.py:37`; `workflow_tasks.py:699`.

### Q89. `get_db_session` is an async generator used as a FastAPI dependency — how is that a context manager pattern?

**Answer:** FastAPI wraps the dependency in a hidden `async with`: it pulls the yielded value, runs the route, then resumes to execute post-`yield` cleanup. It's "context manager as a service provider."
**Reference:** `infrastructure/database/engine.py` `get_db_session`.

### Q90. `UnitOfWork` allows nested `begin_nested()` savepoints — how does the context manager track them?

**Answer:** It keeps `self._savepoint_stack` and pushes savepoint transactions. `__aexit__` rolls back the *outer* session on failure, unwinding savepoints automatically — LIFO cleanup managed by the `with` scope.
**Reference:** `unit_of_work.py:53` (`_savepoint_stack`), `:117-120`.

### Q91. Why does `llm_gateway.stream` use `try/except` inside the generator rather than `contextlib`?

**Answer:** It's not acquiring/releasing a resource — it's translating provider exceptions into domain errors while iterating. `try/except` is the right tool; a context manager would add ceremony without benefit.
**Reference:** `llm_gateway.py:306-336`.

### Q92. `main.py` does `try: redis.ping() except: pass` — why is `pass` acceptable here?

**Answer:** Redis is optional in dev; a failed ping only logs a warning, no cleanup needed. The exception is *consumed* intentionally because the app can run without Redis — explicit soft-fail boundary.
**Reference:** `presentation/main.py:92-97`.

### Q93. What happens if `session.commit()` inside `async with session_factory()` raises?

**Answer:** The exception propagates to `session_factory`'s `__aexit__`, which closes the session and rolls back the transaction, then continues unwinding to the outer `try/except` that marks the workflow failed.
**Reference:** `workflow_tasks.py:599` inside `async with` at `:551`; outer handler at `:680`.

### Q94. Why does `local.py` not hold the file open across `upload`/`download` calls?

**Answer:** Each method opens+closes per call via `Path.write_bytes`/`read_bytes` — short-lived handles avoid descriptor exhaustion and make the provider stateless across calls (other than `_base_path`).
**Reference:** `local.py:76-125`.

### Q95. `asyncio.create_subprocess_exec` in `ffmpeg_renderer.py` — is a subprocess a context manager?

**Answer:** The `Process` object isn't used as a context manager here; the code awaits `communicate()` and tracks `self._process` for manual termination. A future improvement could wrap it in a context manager for guaranteed kill.
**Reference:** `composition/ffmpeg_renderer.py:609-612`, `:75`.

### Q96. `engine.py`'s `dispose_engine()` is called in lifespan shutdown — what resource does it release?

**Answer:** It closes the async SQLAlchemy connection pool — all pooled DB connections — preventing leaked sockets when the app stops.
**Reference:** `presentation/main.py:104`; engine defined in `infrastructure/database/engine.py`.

### Q97. `__aexit__` in `UnitOfWork` calls `self._session.__aexit__(exc_type, exc_val, exc_tb)` — why delegate?

**Answer:** The session itself is an async context manager. Delegating passes the exception info so the session rolls back/ closes correctly — composition of context managers.
**Reference:** `unit_of_work.py:69-75`.

### Q98. What would break if `execute_workflow_task` forgot `asyncio.run` and just returned the coroutine?

**Answer:** `asyncio.run` actually runs the coroutine; omitting it returns a coroutine object that's never awaited — no workflow executes, and Celery would report success with no work done. Always bridge sync→async with `asyncio.run`.
**Reference:** `workflow_tasks.py:519`.

### Q99. `get_container` raises `RuntimeError` if `app.state.container` is missing — why fail fast in a dependency?

**Answer:** Better to fail on the request that needs the container than silently use a half-initialized app. The clear error surfaces a lifespan/startup bug immediately.
**Reference:** `application/di/dependencies.py:37-42`.

### Q100. Why is `with`/`async with` preferred over manual `open/close` in this codebase?

**Answer:** Because every I/O resource (DB session, HTTP client, file, engine, Redis) can fail mid-use. Context managers guarantee cleanup on *all* exit paths — no `try/finally` boilerplate, no leak on early return or exception.
**Reference:** backend/src/persistence/unit_of_work.py, backend/src/infrastructure/storage/local.py, backend/src/ai/providers/stock.py.

---

## Section 5 — Exceptions (Q101–Q125)

### Diagram: the project's exception hierarchy and flow

```text
Exception
 └── AppError(code, status_code)
      ├── DomainError (400)
      │    ├── EntityNotFoundError        (404)
      │    ├── EntityAlreadyExistsError   (409)
      │    ├── BusinessRuleViolationError (422)
      │    ├── InvalidStateTransitionError(409)
      │    └── InsufficientCreditsError   (402)
      └── InfrastructureError
           ├── LLMGatewayError
           ├── StorageError
           ├── ConfigurationError
           └── ProviderException

Flow: provider/lib raises OSError/ValueError
      → wrapped in domain error (StorageError/LLMGatewayError)
      → FastAPI handler app_error_handler maps code→HTTP status
      → client gets {"error": {"code": "STORAGE_ERROR", ...}}
```

### Q101. Why does `AppError` carry `code` and `status_code` as *class attributes*?

**Answer:** Class attributes let each subclass declare its HTTP mapping once. `__str__` uses `self.code` polymorphically, so `EntityNotFoundError` formats differently than `StorageError` without overriding `__str__`.
**Reference:** `core/exceptions.py:20-32`.

### Q102. `EntityNotFoundError` builds its message in `__init__` — why not let callers pass a string?

**Answer:** Callers supply `entity_name`/`entity_id`; the exception formats `"Project with id 'x' not found"`. This keeps messages consistent across the codebase — no drift between `"not found"` vs `"missing"`.
**Reference:** `core/exceptions.py:51-55`.

### Q103. `local.py` catches `OSError` and raises `StorageError(f"...: {exc}")` — what pattern is this?

**Answer:** Exception translation — converting low-level `OSError` (file not found, permission denied) into the domain `StorageError` so upper layers catch one meaningful type. The original is the message, not chained via `from`.
**Reference:** `infrastructure/storage/local.py:80-81, 103-104, 124-125`.

### Q104. `llm_gateway.stream` catches `Exception` and raises `LLMGatewayError` — why broad `except`?

**Answer:** The gateway abstracts *any* provider failure. Catching `Exception` converts provider-specific errors (SDK errors, network, quota) into the single `LLMGatewayError` contract the workflow expects.
**Reference:** `ai/gateway/llm_gateway.py:330-336`.

### Q105. `_call_with_retry` catches `(ProviderException, Exception)` and stores `last_exc` — why keep it?

**Answer:** After the retry loop ends (attempts exhausted), `raise last_exc` re-raises the *actual* last failure, preserving the real error rather than a generic "retry failed" message.
**Reference:** `llm_gateway.py:394-434`.

### Q106. `RetryPolicy.should_retry` calls `classify_error(error)` — what does error classification buy?

**Answer:** `classify_error` tags errors as `RETRYABLE`, `PROVIDER`, `VALIDATION`, etc. The policy then retries only transient/provider failures, not permanent validation bugs — avoiding useless retries.
**Reference:** `workflow/retry_policy.py:45-58` and `workflow/exceptions.py:classify_error`.

### Q107. `ServiceContainer.shutdown` wraps each service's `shutdown` in `try/except` — why isolate?

**Answer:** One failing service shouldn't prevent the rest from shutting down. Logging the error and continuing ensures maximum cleanup, then it clears attributes.
**Reference:** `application/di/container.py:129-136`.

### Q108. `workflow_tasks` outer `except` marks the workflow failed and `raise`s — why re-raise?

**Answer:** Logging+marking handles observability/state; re-raising lets Celery see the task failure (for Celery-level retry/dead-letter). Swallowing it would fake success.
**Reference:** `workflow_tasks.py:680-698`.

### Q109. `_save_workflow_state` returns `""` on error instead of raising — why the soft-fail contract?

**Answer:** State persistence is best-effort; a failed save shouldn't crash the whole workflow. Returning `""` signals "no checkpoint" to the caller (`if state_key:`) — graceful degradation.
**Reference:** `workflow_tasks.py:511-513`, used at `:634`.

### Q110. `get_container` raises `RuntimeError` when container missing — why RuntimeError, not a custom error?

**Answer:** It's an internal wiring bug, not a business/domain error — `RuntimeError` signals "programmer/environment setup mistake", distinct from `AppError` which maps to HTTP responses.
**Reference:** `application/di/dependencies.py:39-42`.

### Q111. `BusinessRuleViolationError` exists alongside `EntityNotFoundError` — why separate subclasses?

**Answer:** Each maps to a different `status_code` (422 vs 404) and `code`. The exception type encodes the API contract — clients can distinguish "entity missing" from "rule violated".
**Reference:** `core/exceptions.py:45-72`.

### Q112. `main.py` wraps `redis.ping()` in `try/except` and only logs — when is `except` without raise OK?

**Answer:** When the resource is optional. Redis is a cache/broker here; failing at startup is a warning, not fatal. The `except` is intentional graceful degradation.
**Reference:** `presentation/main.py:92-97`.

### Q113. `raise LLMGatewayError(f"...: {exc}")` inside `except` — what does `from`/`raise` do to traceback?

**Answer:** Bare `raise` inside `except` chains implicitly (`__context__`), showing both errors. The project doesn't use `from exc` explicitly, so the original is context — still visible in logs/tracebacks.
**Reference:** `llm_gateway.py:336`, `local.py:81`.

### Q114. `test_exceptions.py`/`test_exceptions_extended.py` exist — what do they verify?

**Answer:** They assert each exception's `code`, `status_code`, message format, and inheritance — contract tests for the error hierarchy that API clients depend on.
**Reference:** `backend/tests/unit/test_exceptions.py`, `test_exceptions_extended.py`.

### Q115. `workflow/exceptions.py` `classify_error` maps exceptions to `ErrorSeverity` — where is it used?

**Answer:** `RetryPolicy.should_retry` uses it to decide if the severity is in `retryable_errors` — e.g., retry `PROVIDER` (429/5xx) but not `VALIDATION` (bad prompt) or `PERMANENT`.
**Reference:** `workflow/retry_policy.py:45-58`; `workflow/exceptions.py`.

### Q116. `PromptExecutor` catches errors and stores them — how does `AgentExecutionError` differ from `OutputValidationError`?

**Answer:** `AgentExecutionError` = the agent crashed (LLM call failed). `OutputValidationError` = agent ran but output failed schema/quality checks. `QualityThresholdError` = passed validation but score too low. Different failure modes → different handling.
**Reference:** `ai/agents/base.py` imports from `ai/agents/exceptions.py`.

### Q117. `ValidationError` in `VALIDATION` retry policy allows *one* retry — why?

**Answer:** A flaky LLM JSON parse might succeed on a re-prompt. One cheap retry at zero delay can salvage it; more retries won't fix a deterministically bad schema.
**Reference:** `workflow/retry_policy.py:129-136`.

### Q118. `BaseException` vs `Exception` — which does the project catch and why?

**Answer:** It catches `Exception` (e.g., `except Exception as exc:` in `container.shutdown`, `llm_gateway`). Catching `BaseException` would also catch `KeyboardInterrupt`/`SystemExit`/`asyncio.CancelledError` — too broad and dangerous.
**Reference:** backend/src/application/di/container.py:131, backend/src/ai/gateway/llm_gateway.py:330.

### Q119. Why does `ServiceContainer._init_*` methods raise `ConfigurationError` on bad config?

**Answer:** `ConfigurationError` (an `InfrastructureError`) clearly signals "settings/env problem" — distinct from runtime provider errors. This helps operators fix `.env` vs debugging a network call.
**Reference:** `application/di/container.py` (imports `ConfigurationError` at line 37); `core/exceptions.py`.

### Q120. `workflow_tasks` marks `workflow.fail(str(exc))` — why persist the error message in DB?

**Answer:** So the UI can show *why* the workflow failed (e.g., "No LLM provider configured") without parsing logs. The DB is the durable state of record.
**Reference:** `workflow_tasks.py:693-696`.

### Q121. `ValueError(f"Project {project_id} not found")` in `workflow_tasks` — why not `EntityNotFoundError`?

**Answer:** It's inside the Celery worker before the service layer's error mapping runs; a plain `ValueError` is sufficient for a pre-flight sanity check. API-layer uses `EntityNotFoundError` for HTTP mapping.
**Reference:** `workflow_tasks.py:556`.

### Q122. `raise last_exc` after the loop — what if `last_exc` is `None`?

**Answer:** Can't happen: `last_exc` is only `None` if `retries=0` and the loop never ran — but the loop runs at least once (`range(1, retries+1)`), so `last_exc` is always set before raising.
**Reference:** `llm_gateway.py:416-434`.

### Q123. `DomainError` sets `status_code = 400` — what subclass changes it to 404 vs 409 vs 422?

**Answer:** `EntityNotFoundError` → 404, `EntityAlreadyExistsError`/`InvalidStateTransitionError` → 409, `BusinessRuleViolationError` → 422. The subclass overrides the class attribute; `__init__`/`__str__` in `AppError` uses `self.status_code` polymorphically.
**Reference:** `core/exceptions.py:45-88`.

### Q124. Why does `test_db` fixture yield `session` and then `drop_all` — what failure does this prevent?

**Answer:** If a test partially wrote data, `drop_all` guarantees a clean DB for the next test — test isolation via exception-safe teardown.
**Reference:** `tests/conftest.py:45-46`.

### Q125. In `_call_with_retry`, `except (ProviderException, Exception)` — is `ProviderException` redundant?

**Answer:** Yes — `Exception` already covers it. The explicit tuple documents intent ("provider errors retryable") but is technically redundant; a future refactor could catch only `ProviderException` once all providers raise it.
**Reference:** backend/src/ai/gateway/llm_gateway.py:421.

---

## Section 6 — Type Hints and Generics (Q126–Q150)

### Diagram: how types flow through the project

```text
pyproject.toml  ──► requires-python >=3.12
      │
      ▼  every file starts with
from __future__ import annotations   → all annotations are strings (lazy)
      │
      ▼
Type hints annotate:
  - params/returns        (generate(prompt: str) -> str)
  - generics              (AsyncIterator[str], dict[str, Any], list[SceneData])
  - unions/optionals      (UUID | None, str | None)
  - Pydantic fields       (scenes: list[SceneData] = Field(default_factory=list))
      │
      ▼
Consumers: Pydantic validates at runtime; mypy/IDE checks statically; FastAPI generates OpenAPI.
```

### Q126. Why does every file start with `from __future__ import annotations`?

**Answer:** It stores all annotations as strings (PEP 563) instead of evaluating them at import. This avoids `NameError` for forward references (e.g., `UnitOfWork -> UnitOfWork`) and makes imports slightly faster.
**Reference:** e.g., `core/interfaces.py:23`, `workflow/state.py:32`, `domain/entities/project.py:11`.

### Q127. `AsyncIterator[StreamingChunk]` in `stream()` — what does the generic parameter mean?

**Answer:** `AsyncIterator[T]` declares "an async iterator yielding items of type T". `AsyncIterator[str]` promises `async for` yields `str`; `AsyncIterator[StreamingChunk]` yields `StreamingChunk`. It's the contract for `stream()`'s lazy output.
**Reference:** `ai/gateway/llm_gateway.py:287` (`-> AsyncIterator[StreamingChunk]`), `core/interfaces.py:114` (`AsyncIterator[str]`).

### Q128. `T = TypeVar("T")` in `interfaces.py` — what is it for?

**Answer:** `TypeVar` declares a type variable so generic classes/functions can say "this returns the same type you passed in". The project defines `T` as a foundation for generic response types (e.g., `GenerationResult[str]`).
**Reference:** `core/interfaces.py:36`.

### Q129. `Generic[T]` (imported in `interfaces.py`) — what is the difference from `TypeVar`?

**Answer:** `Generic[T]` is used as a *base class* to make a class generic (`class Foo(Generic[T])`); `TypeVar` defines the variable `T` itself. `Foo(Generic[T])` then works as `Foo[str]`, `Foo[bytes]`.
**Reference:** `core/interfaces.py:28` (`Generic`, `TypeVar` imports).

### Q130. `list[str]`, `dict[str, Any]`, `UUID | None` — why does the project use the new syntax?

**Answer:** Python 3.10+ allows lowercase `list`/`dict` and `|` unions directly (PEP 585/604). It's cleaner than `List[str]`/`Optional[UUID]`/`Union`. The `|` reads "or" — `UUID | None` = "UUID or None".
**Reference:** `workflow/state.py:64` (`UUID | None`), `concurrency.py:47` (`dict[str, int]`).

### Q131. `prompt: str` vs `prompt: str | None` in `llm_gateway` — when is `| None` correct?

**Answer:** `| None` (optional) means the caller may legitimately pass `None`. Non-optional `str` means it's required — a `None` would be a bug. It encodes "is this required?" in the signature.
**Reference:** `llm_gateway.py` — e.g., `correlation_id: str | None = None` vs required `prompt: str`.

### Q132. Why does `calculate_cost(self, input_tokens: int, output_tokens: int) -> float` use `int` for tokens but `float` for cost?

**Answer:** Tokens are whole units (counts) → `int`. Money is fractional USD → `float`. The types encode the domain units, preventing "is cost in cents or dollars?" ambiguity.
**Reference:** `core/interfaces.py:137-146`.

### Q133. `metadata: dict[str, Any]` in `ResearchData` — why `Any` for values?

**Answer:** Metadata is intentionally an escape hatch for provider-specific or evolving fields that don't fit the fixed schema. `Any` disables static checking for values while keeping the dict-of-strings-keys contract.
**Reference:** `workflow/state.py:102`.

### Q134. `Field(default_factory=list)` on `scenes: list[SceneData]` — what does the type say about the container?

**Answer:** `list[SceneData]` means "a list where each element is a `SceneData`". `default_factory=list` makes the default empty *but* also documents that elements conform to `SceneData` shape — self-documenting nested collections.
**Reference:** `workflow/state.py:430`.

### Q135. `container: ServiceContainer = Depends(get_container)` in a route — how do type hints drive FastAPI?

**Answer:** FastAPI inspects the annotation (`ServiceContainer`) plus `Depends`. It calls `get_container` and injects the result as `container`. The type hint tells FastAPI *what* to inject; `Depends` tells it *how*.
**Reference:** `application/di/dependencies.py:6-14` (docstring example) and `presentation/routers/projects.py` usage.

### Q136. `session_factory: async_sessionmaker[AsyncSession]` in `workflow_tasks` — why parameterize the factory type?

**Answer:** `async_sessionmaker[AsyncSession]` says "calling this returns `AsyncSession`", so type checkers know `session_factory()` yields the right type — not a sync `Session`.
**Reference:** `workflow_tasks.py:538`.

### Q137. Why does `ProviderConfig.extra: dict[str, Any]` exist alongside typed fields like `api_key: str`?

**Answer:** Typed fields cover the common contract; `extra` is an extension point for provider-specific config (e.g., `base_path` for local storage) without changing the schema — same pattern as `metadata: dict[str, Any]`.
**Reference:** `core/interfaces.py:42-54`; used by `local.py:37` (`config.extra.get("base_path")`).

### Q138. `get_providers_by_type(self, interface_type: type) -> list[Any]` — what does `-> list[Any]` cost?

**Answer:** `Any` disables static checking on the returned providers — the caller can call any method and the type checker can't verify it. It's pragmatic for a runtime registry but loses type safety.
**Reference:** `ai/providers/registry.py` and `tests/unit/test_llm_gateway.py:22`.

### Q139. `EventDict`, `Processor` in `core/logging.py` — how are library types imported?

**Answer:** `from structlog.types import EventDict, Processor` imports the library's type aliases for annotations. `_add_app_context(_logger: Any, ..., event_dict: EventDict) -> EventDict` uses them to describe the structlog processor signature.
**Reference:** `core/logging.py:22-32`.

### Q140. `def _full_path(self, key: str) -> Path` — why annotate return type `Path` not `str`?

**Answer:** `Path` carries methods (`.exists()`, `.read_bytes()`). Returning `Path` signals callers get a filesystem object, not a plain string — preventing accidental string concatenation bugs.
**Reference:** `local.py:50-59`.

### Q141. `None` vs `| None = None` — what's the difference in `Project.__init__` params?

**Answer:** `id: UUID | None = None` means "optional, generates UUID if absent". `owner_id: UUID` (no default, no `| None`) is *required* — omitting it is a call error. The `| None` + default pair marks optionality.
**Reference:** `domain/entities/project.py:52-71`.

### Q142. Why is `cast`/`type: ignore` sometimes needed — does the project use it?

**Answer:** `# type: ignore[misc]` on `@computed_field`/`@property` in `config.py` silences mypy where Pydantic v2's decorator stack confuses the checker — an escape hatch when the type system can't express runtime truth.
**Reference:** `core/config.py:41, 51, 71`.

### Q143. `isinstance` checks in `get_container` (`container: ServiceContainer | None`) — how do hints + checks interact?

**Answer:** The annotation says "may be None"; the code checks `if container is None` to narrow the type for type-checkers and fail fast at runtime — annotation documents intent, check enforces it.
**Reference:** `application/di/dependencies.py:37-42`.

### Q144. `list[Any]` in `ServiceContainer` service attributes — why not `Any` alone?

**Answer:** Wait — they're `self.llm_gateway: Any = None` (scalar `Any`), not `list[Any]`. `Any` is chosen because the concrete gateway types vary and are resolved at runtime by `initialize()` — type-erased service registry.
**Reference:** `application/di/container.py:64-78`.

### Q145. `async_sessionmaker[AsyncSession]` vs `sessionmaker` — why does async need a different generic?

**Answer:** The async variant returns `AsyncSession` objects with `await`able methods. The generic annotation `async_sessionmaker[AsyncSession]` preserves that the produced sessions are async — type safety across the sync/async boundary.
**Reference:** `workflow_tasks.py:538` and `tests/conftest.py:39`.

### Q146. `tuple[bool, str]` return in `check_quotas` — why a tuple instead of a dataclass?

**Answer:** A 2-tuple `(allowed, reason)` is the minimal contract — readable `allowed, reason = check_quotas()`. A dataclass would add a named type for trivial data; the tuple is adequate for a private API.
**Reference:** `generation/concurrency.py:95-112`.

### Q147. `*args: Any, **kwargs: Any` in `RetryExecutor.execute` — what do the annotations permit?

**Answer:** They type variadic forwarding: any positional/keyword args. `Any` accepts everything because the executor doesn't care about the wrapped function's signature — it just forwards.
**Reference:** `workflow/retry_policy.py:177-183`.

### Q148. Why is `return "file://..."` annotated `-> str` but `upload` returns `-> str` too?

**Answer:** Both return URI strings; `upload` returns `local://...`, `get_url` returns `file://...`. `-> str` is correct — the type is the same even though the scheme differs, showing types encode shape not semantics.
**Reference:** `local.py:61-70, 132-147`.

### Q149. `Literal` type in `config.py` — where might it be used?

**Answer:** `Literal["local", "s3"]` constrains a string to exact allowed values — used for things like `storage.type`. It's tighter than `str`, catching typos at static-check time.
**Reference:** `core/config.py:19` (`from typing import Literal`).

### Q150. How do type hints make the 500-line `workflow/state.py` navigable?

**Answer:** Every model's fields are annotated (`project: ProjectInfo`, `scenes: list[SceneData]`, `metadata: WorkflowMetadata`), so an IDE can jump to definitions, autocomplete `.research.sources`, and catch `state.reaserch` typos — types are navigation + safety.
**Reference:** `workflow/state.py:425-446`.

---

## Section 7 — Dataclasses and Pydantic (Q151–Q175)

### Diagram: which model type is used where and why

```text
Need JSON validation / serialization / FastAPI/LLM output?
      │
      ├── YES ──► Pydantic BaseModel
      │            ├── WorkflowState, ResearchData, SceneData...   (workflow/state.py)
      │            ├── AgentResult                                  (ai/agents/base.py)
      │            └── DatabaseSettings/BaseSettings                (core/config.py)
      │
      └── NO ──► simple value object, hashable, immutable, no JSON needed?
                   │
                   └── @dataclass(frozen=True)
                        ├── ProviderConfig, HealthStatus            (core/interfaces.py)
                        └── RetryPolicy, RetryResult                (workflow/retry_policy.py)

Domain entity with identity (UUID) + business methods?
      └── plain class  ──► Project, Scene, Asset                    (domain/entities/*)
```

### Q151. When does this project choose `@dataclass` over `BaseModel`?

**Answer:** `ProviderConfig`, `HealthStatus`, `RetryPolicy`, `RetryResult` are dataclasses — they need immutability/hashability and no JSON schema. `WorkflowState`, `AgentResult`, settings use `BaseModel` for validation + serialization.
**Reference:** `core/interfaces.py:42-64`, `workflow/retry_policy.py:19-142`, vs `workflow/state.py:395`.

### Q152. `@dataclass(frozen=True)` on `RetryPolicy` — what does `frozen` buy a config object?

**Answer:** Immutability — `policy.max_retries = 5` raises `FrozenInstanceError`. This makes `RetryPolicies.STANDARD` a safe shared singleton; nobody can accidentally mutate global policy.
**Reference:** `workflow/retry_policy.py:19`.

### Q153. `field(default_factory=dict)` in `ProviderConfig.extra` — why not `extra: dict = {}`?

**Answer:** Same mutable-default bug as before: `{}` evaluated once at class creation would be shared by all configs. `default_factory=dict` creates a fresh dict per instance.
**Reference:** `core/interfaces.py:54`.

### Q154. `frozenset({...})` as a dataclass field default in `RetryPolicy` — why `frozenset`?

**Answer:** The default `retryable_errors` is a set literal at class-definition time — safe here because `frozenset` is immutable (it's a default *value* that's itself frozen). Also, `frozenset` is hashable, keeping `RetryPolicy` frozen+hashable.
**Reference:** `workflow/retry_policy.py:39-42`.

### Q155. `RetryResult` is a non-frozen `@dataclass` — why is it mutable while `RetryPolicy` is frozen?

**Answer:** `RetryResult` is filled *during* execution (`completed_at`, `last_error` set later) — it must be mutable. `RetryPolicy` is static configuration — frozen is right. Mutability follows lifecycle.
**Reference:** `workflow/retry_policy.py:142-160`.

### Q156. `Field(default_factory=uuid4)` on `WorkflowState.execution_id` — why a factory for UUID?

**Answer:** `uuid4()` must be called per-instance to generate a unique ID. `default=uuid4()` would evaluate once at class definition — all states would share one ID. `default_factory=uuid4` calls it fresh per `WorkflowState()`.
**Reference:** `workflow/state.py:442`.

### Q157. `BaseSettings` vs `BaseModel` in `config.py` — what extra does `BaseSettings` provide?

**Answer:** `BaseSettings` automatically reads environment variables matching field aliases (`POSTGRES_HOST`, `DATABASE_URL`), parses `.env` via `SettingsConfigDict`, and applies defaults — config from env without manual `os.getenv`.
**Reference:** `core/config.py:28-40` (`BaseSettings` + `Field(alias=...)`).

### Q158. `@computed_field @property` on `url` — how does this differ from a normal field?

**Answer:** `url` isn't stored — it's computed from `host`/`port`/`user`/`password`/`name`. `@computed_field` exposes it to `model_dump()`/`model_dump_json()` so it's serialized like a field but derived each access.
**Reference:** `core/config.py:41-49`.

### Q159. `field_validator` / `model_validator` in `config.py` — where do these run?

**Answer:** `@field_validator("port")` runs when `port` is parsed/assigned, validating or transforming a single field. `@model_validator` runs after all fields, validating cross-field rules (e.g., `url_override` consistency).
**Reference:** `core/config.py:21` import; validators throughout `config.py` and `business_dtos.py`.

### Q160. `WorkflowState.model_config = {"arbitrary_types_allowed": True}` — when is this needed?

**Answer:** When a field's type isn't a standard Pydantic-recognizable type — here, enums like `ProjectInputType`/`JobStatus` from `core/enums.py`. Without it, Pydantic tries to instantiate/validate them and fails.
**Reference:** `workflow/state.py:448`.

### Q161. Why does `AgentResult` use `BaseModel` but `RetryResult` uses `@dataclass`?

**Answer:** `AgentResult` is serialized to LangGraph/DB and carries `AIResponse`, `QualityResult`, `ValidationResult` models — needs validation + `model_dump`. `RetryResult` is internal workflow bookkeeping — dataclass suffices.
**Reference:** `ai/agents/base.py:85` vs `retry_policy.py:142`.

### Q162. `model_dump()` vs `dict()` on a Pydantic model — which does the project use?

**Answer:** The codebase uses `model_dump()` (Pydantic v2 method) for clean `dict`/JSON output — e.g., serializing `WorkflowState` for checkpoints. `dict()` is the v1 API / python builtin — v2 prefers `model_dump`/`model_dump_json`.
**Reference:** `workflow/state.py` Pydantic v2 usage; `workflow_tasks._save_workflow_state` serializes state.

### Q163. `DTOs` in `application/dto/` (`business_dtos.py`, `auth_dtos.py`) — why a separate DTO layer?

**Answer:** DTOs define API request/response contracts independent of domain entities. They use `Field(...)` for validation, `alias` for JSON keys, `computed_field` — so API shape can evolve without touching `domain/entities/`.
**Reference:** `backend/src/application/dto/business_dtos.py`, `auth_dtos.py`.

### Q164. `SceneData`/`AssetData` as `BaseModel` inside `WorkflowState` — why nested models, not flat dicts?

**Answer:** Each nested model validates its own shape (`scene_number: int`, `narration: str`) and gives typed access (`scene.scene_number`). Flat dicts would push validation to every consumer.
**Reference:** `workflow/state.py` — `SceneData`, `AssetData` classes.

### Q165. `field_validator` in `auth_dtos.py` — what might it validate?

**Answer:** Likely email format, password strength, or enum membership — field-level checks run before the DTO is constructed, returning clear 422 errors from FastAPI.
**Reference:** `application/dto/auth_dtos.py`.

### Q166. Why does `HealthStatus` need `latency_ms: int | None = None` instead of `latency_ms: int = 0`?

**Answer:** `None` means "we didn't measure" — distinct from "measured 0ms". `0` would falsely imply success timing on a failed provider; `None` is honest absence.
**Reference:** `core/interfaces.py:63`.

### Q167. `PromptExecutionOptions`/`PromptExecutionRecord` in `prompt_executor.py` — which model type and why?

**Answer:** They're likely `BaseModel` (DTO for LLM call logging to `prompt_executions` table) — needing serialization to JSON for DB persistence.
**Reference:** `ai/agents/prompt_executor.py`.

### Q168. `dataclass` vs `NamedTuple` — could `HealthStatus` be a NamedTuple?

**Answer:** Yes — NamedTuple gives immutability + tuple unpack. Dataclass chosen for named-field clarity, docstring support, and `field(default_factory)` — NamedTuple defaults are clunkier.
**Reference:** `core/interfaces.py:57-64` (frozen dataclass).

### Q169. Why does `RetryResult` have `started_at: datetime = field(default_factory=lambda: ...)`?

**Answer:** `datetime.now(timezone.utc)` must run per instance, not at class definition. `default_factory` with a lambda defers the call — each `RetryResult` gets its own creation timestamp.
**Reference:** `workflow/retry_policy.py:159`.

### Q170. `computed_field` on `sync_url` in `DatabaseSettings` — why compute from `url_override`?

**Answer:** `sync_url` derives from `url` but swaps `asyncpg` → `psycopg2` for Alembic's sync engine. Computing it keeps one source of truth (the URL parts) rather than duplicating config.
**Reference:** `core/config.py:51-60`.

### Q171. Why are `DatabaseSettings`, `RedisSettings`, `CelerySettings` separate `BaseSettings` classes?

**Answer:** Grouped config = namespaces (`settings.database.host`, `settings.redis.url`). Each is independently validatable and maps to a domain — cleaner than one giant flat `Settings`.
**Reference:** `core/config.py:28-120`.

### Q172. `model_config` dict on `WorkflowState` — what other keys could it hold?

**Answer:** `extra="forbid"`/`"ignore"`, `validate_assignment=True`, `frozen=True`, `use_enum_values`. This project only sets `arbitrary_types_allowed` — a minimal config for enum-heavy state.
**Reference:** `workflow/state.py:448`.

### Q173. Why does `Project` (plain class) have `id: UUID = uuid4()` as a param default?

**Answer:** Same default-factory rule — `uuid4()` in `__init__` signature would evaluate once at `def` time. The code actually does `id: UUID | None = None` then `self.id = id or uuid4()` — correct per-call generation.
**Reference:** `domain/entities/project.py:52, 72`.

### Q174. `GenerationResult[str]` (seen in `_try_fallback`) — what does the generic mean?

**Answer:** `GenerationResult[T]` is a typed result container where `output` is type `T`. `GenerationResult[str]` = result holding a string; `GenerationResult[bytes]` = image/video bytes. The generic preserves output type through the wrapper.
**Reference:** `llm_gateway.py:446`; likely defined in `core/interfaces.py` or `generation/schema.py`.

### Q175. Why not use `TypedDict` for `metadata: dict[str, Any]` in `ResearchData`?

**Answer:** `TypedDict` gives key-level typing for dicts, but `metadata` is an intentional *untyped* extension point. `dict[str, Any]` is honest about "any JSON-able payload" — a TypedDict would impose false structure.
**Reference:** `workflow/state.py:102`.

---

## Section 8 — Modules and Packaging (Q176–Q200)

### Diagram: the `src` package layout and import flow

```text
backend/
├── pyproject.toml            ← package metadata + pinned deps
├── src/
│   ├── __init__.py           ← makes src a package
│   ├── core/                 ← config, enums, exceptions, logging, interfaces
│   ├── domain/entities/      ← pure business objects
│   ├── application/          ← services, DTOs, DI container
│   ├── ai/                   ← agents, gateways, providers
│   ├── workflow/             ← LangGraph state, engine, retry
│   ├── generation/           ← asset generation
│   ├── composition/          ← FFmpeg pipeline
│   ├── infrastructure/       ← tasks, storage, database, cache
│   ├── persistence/          ← models, repositories, unit_of_work
│   ├── presentation/         ← FastAPI app, routers, middleware
│   └── ...
└── tests/
    ├── conftest.py           ← fixtures
    ├── mocks/providers.py    ← fake providers
    └── unit/*.py
```

### Q176. What makes `src/` a package — is `__init__.py` required?

**Answer:** In modern Python, `__init__.py` is optional (namespace packages), but this project includes them. `src/core/` etc. are regular packages; `src.core.config` imports cleanly because `src` is on `sys.path` (via editable install or PYTHONPATH).
**Reference:** `backend/src/core/__init__.py`, `pyproject.toml` package config.

### Q177. Why do files use `from src.core.config import get_settings` instead of relative `from .config import`?

**Answer:** Absolute imports (`src.core.*`) are unambiguous and survive file moves — they anchor to the package root. Relative imports (`...core`) would break if the file moves and are harder to grep/refactor.
**Reference:** Every file, e.g., `workflow/state.py:40` (`from src.core.enums import ...`).

### Q178. `pyproject.toml` `[project]` — what does `name = "ai-video-studio"` + `requires-python = ">=3.12"` do?

**Answer:** It declares this backend as an installable package. `pip install -e backend/` puts `src` on `sys.path` so `src.*` imports work everywhere (app, tests, Celery). `requires-python` enforces the runtime version.
**Reference:** `backend/pyproject.toml` — `[project]` section.

### Q179. Why does `UnitOfWork` import repositories *inside* a method, not at top?

**Answer:** Lazy imports inside `_register_repositories` avoid circular imports — repositories may import things that eventually need `UnitOfWork`. Deferring the import to runtime breaks the cycle.
**Reference:** `persistence/unit_of_work.py:77-105` (comment: "imported lazily to avoid circular imports").

### Q180. `main.py` does `from src.infrastructure.database.engine import ...` inside `lifespan` — why inside a function?

**Answer:** Deferred import: the engine creation runs only when the app starts (inside `lifespan`), not at module import. This keeps module import cheap and avoids importing DB machinery in tests/tools that only import `main`.
**Reference:** `presentation/main.py:65-76`.

### Q181. `import src.persistence.models` inside `main.py` — what does "import to register" mean?

**Answer:** Importing the package's `__init__` triggers `import` of all model modules, which registers their tables on `Base.metadata`. The `# noqa: F401` silences the unused-import warning — the side effect is the point.
**Reference:** `main.py:74` and `tests/conftest.py:17`.

### Q182. `conftest.py` has `from src.persistence.models import *` — why `*` here?

**Answer:** To force every model class to register on `Base.metadata` before `create_all`. `*` is a deliberate "import for side effects" — needed so `sqlite :memory:` has all tables.
**Reference:** `tests/conftest.py:17`.

### Q183. `if __name__ == "__main__"` — does this project use it, and where does it matter?

**Answer:** Not heavily in `src/` (it's a service, not a script), but the pattern guards executable blocks in ad-hoc scripts. For the app, `uvicorn` and `celery` are the entry points, not `python -m module`.
**Reference:** No heavy `__main__` usage; entry is `presentation/main.py` (uvicorn target) and `celery_app.py`.

### Q184. `sys.path` and `src.*` imports — why does the project work in Docker, VS Code, and tests?

**Answer:** `pip install -e backend` (or Docker's `PYTHONPATH=/app`) puts `backend/` on `sys.path`. Tests run from `backend/` so `tests/` and `src/` resolve. The editable install is the glue.
**Reference:** `backend/pyproject.toml` + AGENTS.md local-debug section.

### Q185. What is a namespace package vs regular package — which does `tests/` use?

**Answer:** `tests/` has `__init__.py` — regular package. A namespace package (no `__init__.py`) allows split-path modules; not needed here since `tests/` is self-contained.
**Reference:** `backend/tests/__init__.py`, `tests/mocks/__init__.py`.

### Q186. Why are provider files split into `ai/providers/gemini.py`, `imagen.py`, `stock.py`, `google_tts.py` etc.?

**Answer:** One module per provider = separation of concerns. Each implements a provider ABC independently — add a provider without touching others, matching the registry/plugin pattern.
**Reference:** `backend/src/ai/providers/*.py`.

### Q187. `celery_app.autodiscover_tasks([...])` — how does Celery find tasks by module?

**Answer:** `autodiscover_tasks` imports given packages and scans for `tasks.py` modules containing `@celery_app.task` functions. Import-time registration is how Celery builds its task registry.
**Reference:** `backend/src/infrastructure/tasks/celery_app.py:49`.

### Q188. `__init__.py` re-exports — does `src.core` or others re-export names?

**Answer:** Some `__init__.py` may re-export for convenience (`from src.core import X`). Check specific `__init__.py` files — the key concept is `__init__.py` controls the public package API.
**Reference:** e.g., `src/core/__init__.py`, `src/persistence/models/__init__.py`.

### Q189. What is the difference between `import a.b.c` and `from a.b import c` in this codebase?

**Answer:** `from src.core.config import get_settings` imports the name directly into the namespace; `import src.core.config` keeps the module object. The project uniformly uses `from X import Y` for callables/classes.
**Reference:** universal pattern, e.g., `config.py` consumers.

### Q190. Why does `workflow_tasks.py` import `ProjectService` inside `_run_workflow`?

**Answer:** `project_service.py` may import things that transitively need `workflow_tasks` (or heavy deps). Function-level import avoids circular import and defers the cost until the task actually runs.
**Reference:** `workflow_tasks.py:523-524` (comment: "Lazy import avoids circular imports").

### Q191. `pyproject.toml` dependencies are pinned with `>=, <` ranges — why not `*` or unpinned?

**Answer:** Bounded ranges (`>=0.111.0,<0.112`) allow patch/minor updates but prevent surprise major-version breakage. Reproducible-ish installs while still getting compatible updates.
**Reference:** `backend/pyproject.toml` — `dependencies` list.

### Q192. `tests/mocks/providers.py` is a module — why a `mocks/` package rather than inline mocks?

**Answer:** Shared fake implementations used by many tests. A package keeps them DRY, versioned, and importable (`from tests.mocks.providers import MockLLMProvider`) — better than copy-pasting mock classes per test.
**Reference:** `backend/tests/mocks/providers.py`, used by `test_llm_gateway.py:13`.

### Q193. What is the role of `__pycache__` directories seen in the tree?

**Answer:** They hold compiled `.pyc` bytecode, generated automatically on import. Python caches compilation to speed subsequent imports — irrelevant for source control (usually gitignored).
**Reference:** visible as `__pycache__` dirs under `backend/src` and `tests/`.

### Q194. Why is `unit_of_work.py` in `persistence/` but uses `application` concepts?

**Answer:** Layering: `persistence` owns DB machinery (sessions, repositories, UoW). `application` owns business services that *use* UoW. The UoW lives in persistence because it's infrastructure for transactions.
**Reference:** `backend/src/persistence/unit_of_work.py`.

### Q195. `from collections.abc import AsyncGenerator` vs `typing.AsyncGenerator` — why `collections.abc`?

**Answer:** `collections.abc.AsyncGenerator` is the runtime ABC (subclassable, `isinstance`able); `typing.AsyncGenerator` is the generic annotation alias. The project imports from `collections.abc` for runtime protocol checks where needed.
**Reference:** `conftest.py:10`, `main.py:15`.

### Q196. `getattr(container, "langfuse_client", None)` in `workflow_tasks` — what does `getattr` enable?

**Answer:** It reads an attribute by *string name* — dynamic access. `getattr(obj, "x", default)` returns `obj.x` or `default` if missing — used for optional services without `AttributeError`.
**Reference:** `workflow_tasks.py:576`.

### Q197. `hasattr(provider, "calculate_flash_cost")` in `llm_gateway` — why duck-type check?

**Answer:** Only some providers support flash pricing. `hasattr` checks capability at runtime instead of `isinstance(provider, GeminiProvider)` — decouples gateway from concrete provider classes (duck typing).
**Reference:** `llm_gateway.py:364`.

### Q198. `import asyncio` at top of many files — why is `asyncio` a module dependency for I/O?

**Answer:** `asyncio` provides the event loop, `run`, `sleep`, `wait_for`, `to_thread`, `Semaphore`, `Lock`, subprocess. It's the standard library's async runtime — every async feature builds on it.
**Reference:** `concurrency.py:15`, `llm_gateway.py`, `retry_policy.py:10`.

### Q199. `main.py` `from collections.abc import AsyncGenerator` for `lifespan` return — why annotate?

**Answer:** `asynccontextmanager` needs the wrapped function to return an async generator. Annotating `-> AsyncGenerator[None, None]` makes the generator contract explicit for readers and FastAPI.
**Reference:** `main.py:15, 38`.

### Q200. What breaks if you run `pytest` from repo root instead of `backend/`?

**Answer:** `from src.…` and `from tests.…` imports fail because `backend/` isn't on `sys.path`. Tests assume `cwd=backend/` (or installed editable package) — path context matters for imports.
**Reference:** backend/pyproject.toml (src layout), backend/tests/conftest.py (src/tests imports).

---

## Section 9 — Dependency Management & Dependency Injection (Q201–Q225)

### Diagram: the DI container wiring

```text
                ServiceContainer
                       │
   ┌───────────────────┼───────────────────────┐
   │ initialize()      │  initialize() order:  │  shutdown()
   ▼                   ▼                       ▼
_init_storage()    _init_provider_registry()   reverse order
_init_observability()  _init_prompt_manager()     for each service:
_init_langfuse_client()  _init_gateways()           if hasattr(s, "shutdown"):
_init_provider_registry()  _init_prompt_executor()      await s.shutdown()
_init_prompt_manager()   _init_cost_tracker()
_init_gateways()         _init_token_tracker()
_init_prompt_executor()  _init_event_bus()
                       ▼
            app.state.container = container   (main.py)
                       │
            Depends(get_container) ──► get_llm_gateway() ──► container.llm_gateway
                       │
                   route handler uses injected service
```

### Q201. Why does `ServiceContainer` exist instead of module-level service globals?

**Answer:** Globals are untestable (shared across tests, can't swap mocks) and hard to order-initialize. `ServiceContainer` centralizes creation, makes dependencies explicit in `__init__`, and allows per-test replacement.
**Reference:** `application/di/container.py:41-78`.

### Q202. `initialize()` runs `_init_*` methods in a strict order — why does order matter?

**Answer:** `_init_gateways` needs `provider_registry`; `_init_prompt_executor` needs gateways+prompt_manager. Dependencies first, dependents second — a topological ordering encoded imperatively.
**Reference:** `container.py:94-111`.

### Q203. Why are service attributes pre-initialized to `None` in `__init__`?

**Answer:** It declares the container's full surface for type checkers and readers, and prevents `AttributeError` when code checks `if self.llm_gateway is not None` before init.
**Reference:** `container.py:63-78`.

### Q204. `get_container(request)` reads `app.state.container` — where does `app.state` come from?

**Answer:** `main.py` sets `app.state.container = container` in `lifespan`. `Request.app` gives access to the app, so per-request `Depends(get_container)` reaches the singleton container without globals.
**Reference:** `main.py:59`; `dependencies.py:37`.

### Q205. Each `get_llm_gateway` calls `get_container(request).get_service("llm_gateway")` — why a string lookup?

**Answer:** `get_service("name")` is a registry method on the container — it resolves the attribute by name, returning the instance or erroring. String indirection allows a single generic accessor.
**Reference:** `dependencies.py:51-53`; `container.py` `get_service`.

### Q206. Why is `ServiceContainer` created inside `lifespan` and not at module scope?

**Answer:** Creating it in `lifespan` means it exists only while the app runs — fresh per process. Module-scope would make it a global at import time (before config/env ready) and untestable.
**Reference:** `main.py:57-60`.

### Q207. `shutdown()` iterates a hardcoded attr list and calls `await service.shutdown()` — why not `__aexit__`?

**Answer:** Same cleanup goal, imperative style. The explicit list gives ordered shutdown (reverse dependency order) and skips `None`/`hasattr` checks per service — simple, readable, no decorator machinery.
**Reference:** `container.py:113-140`.

### Q208. `setattr(self, attr_name, None)` after shutdown — what does this do?

**Answer:** It clears the reference so the service isn't accidentally reused after shutdown and lets GC reclaim it — explicit cleanup of the container's registry.
**Reference:** `container.py:137`.

### Q209. Why does `workflow_tasks` create `ServiceContainer()` fresh per task, not share `app.state`?

**Answer:** Celery workers run in separate processes (or `solo` threads) — `app.state` doesn't exist there. Each task builds its own container with its own DB engine/connections bound to that task's event loop.
**Reference:** `workflow_tasks.py:545`.

### Q210. `ConfigService` is injected into `ServiceContainer(config)` — why inject config?

**Answer:** DI allows tests to pass a mock config (e.g., `MockConfig`) instead of real env vars. Constructor injection makes the dependency explicit and overridable.
**Reference:** `container.py:52-59`; `tests/unit/test_llm_gateway.py:29-40` (MockConfig).

### Q211. `get_llm_gateway` etc. are *functions* — why not class-based DI?

**Answer:** FastAPI's `Depends` works with any callable; simple functions suffice because the lookup logic is trivial (read `app.state` + `getattr`). Classes would add boilerplate for no benefit.
**Reference:** `dependencies.py` — all `get_*` are plain functions.

### Q212. `ProviderRegistry` in `container.provider_registry` — how does it implement DI for AI providers?

**Answer:** The registry holds provider instances keyed by interface type. `get_providers_by_type(LLMProvider)` returns matching providers — a service-locator pattern letting gateways pick providers polymorphically.
**Reference:** `ai/providers/registry.py` and `llm_gateway._get_primary_provider`.

### Q213. Why does `LLMGateway.__init__` take `registry` and `config` instead of creating providers itself?

**Answer:** Constructor injection: the gateway is given its collaborators rather than building them. This lets tests inject `MockRegistry`/`MockConfig` and keeps the gateway decoupled from provider construction.
**Reference:** `test_llm_gateway.py:58-60` (`LLMGateway(registry=mock_registry, config=mock_config)`).

### Q214. `hasattr(service, "shutdown")` in container shutdown — why duck-type instead of interface check?

**Answer:** Not all services define `shutdown` (e.g., config objects). `hasattr` checks capability at runtime — calls it only if present. It avoids forcing a `shutdown` method on every service interface.
**Reference:** `container.py:128`.

### Q215. `main.py` `lifespan` is where DB+Redis+container are wired — why is lifespan the DI root?

**Answer:** Lifespan runs once at app start and once at stop — the natural composition root. All singletons (engine, redis, container) are created here and stored on `app.state`, then torn down symmetrically.
**Reference:** `main.py:37-109`.

### Q216. `Depends(get_llm_gateway)` in routers — how does FastAPI know the service lifetime?

**Answer:** `get_llm_gateway` is a *request-scoped* dependency called per request, but it returns the *same* container-held singleton. So the gateway instance is app-scoped while the dependency resolution is per-request.
**Reference:** `dependencies.py:51-53`; routers import these functions.

### Q217. Why does `ServiceContainer` use `_init_storage` etc. as *private* methods?

**Answer:** `_init_*` are internal implementation details; the public API is `initialize()`/`shutdown()`. Private-by-convention (`_`) keeps the container's public surface minimal.
**Reference:** `container.py:145-148` and onward.

### Q218. `test_llm_gateway` creates `LLMGateway(registry=mock_registry, config=mock_config)` directly — why not use `ServiceContainer`?

**Answer:** Unit tests bypass the heavy container to test the gateway in isolation. Constructor injection makes this possible — pass fakes directly, no app/lifespan needed.
**Reference:** `test_llm_gateway.py:58-60`.

### Q219. `get_settings()` + `lru_cache` + `ConfigService` — how do these three collaborate?

**Answer:** `get_settings()` parses env once (cached). `ConfigService` wraps/validates settings and adds helpers (`is_development`, `is_feature_enabled`). `ServiceContainer` receives `ConfigService` — env → settings → config → container.
**Reference:** `core/config.py` (`get_settings`), `core/config_service.py`, `container.py:52-59`.

### Q220. Why does `dependencies.py` raise `RuntimeError` if container missing — why not return `None`?

**Answer:** `None` would cascade a confusing `AttributeError` later. Raising `RuntimeError` with a clear message ("lifespan has run") turns a silent bug into an observable startup failure — fail fast.
**Reference:** `dependencies.py:39-42`.

### Q221. `MockStorageProvider` implements `StorageProvider` — how does DI enable swapping real→mock storage?

**Answer:** `ServiceContainer._init_storage` picks `LocalStorageProvider` or S3 by config. In tests, you'd set `container.storage_gateway = MockStorageProvider()` — same interface, different impl. The router code never knows the difference.
**Reference:** `container.py:145-148`, `tests/mocks/providers.py:187-229`.

### Q222. `celery` worker creates `ServiceContainer` — why is DI still needed in a worker?

**Answer:** The worker needs the same services (storage, gateways, providers) as the API. DI gives the same wiring graph in both processes — the container is process-agnostic.
**Reference:** `workflow_tasks.py:545`.

### Q223. `initialize()` checks `if self._initialized: return` — why idempotent init?

**Answer:** Calling `initialize()` twice (e.g., lifespan + manual) would double-register or double-connect. The guard makes it safe to call repeatedly — idempotent lifecycle.
**Reference:** `container.py:88-91`.

### Q224. `app.state.config` is also stored — why does `dependencies.py` get config via container?

**Answer:** `get_config` calls `get_container(request).config` — config lives *on* the container, so there's one source of truth. `app.state.config` is set at startup for direct access, but DI prefers container-consistency.
**Reference:** `dependencies.py:46-48`; `main.py:60`.

### Q225. What happens to `app.state.container` if `lifespan` startup fails before setting it?

**Answer:** `get_container` raises `RuntimeError` — requests fail fast. This is correct: a half-initialized app should 500 loudly rather than serve with missing services.
**Reference:** `dependencies.py:37-42`; `main.py:57`.

---

## Section 10 — File and Network I/O (Q226–Q250)

### Diagram: where I/O happens and how it's bounded

```text
Local filesystem (LocalStorageProvider)
  upload(data) ──► Path.write_bytes ──► /app/storage/<key>
  download(key)──► Path.read_bytes  ──► bytes
  list_files   ──► os.walk          ──► lazy dir traversal

Network
  stock provider ──► async with httpx.AsyncClient ──► GET image bytes
  Gemini/Veo/TTS ──► asyncio.to_thread(sync_SDK_call) ──► wrapped in wait_for
  FFmpeg ──► asyncio.create_subprocess_exec ──► stdout/stderr pipes

All long I/O is async or threaded so the event loop never blocks.
```

### Q226. `local.py` uses `Path` throughout instead of string paths — why?

**Answer:** `Path` gives `.exists()`, `.mkdir(parents=True)`, `read_bytes()`, `write_bytes()`, `/` joining, and OS-agnostic handling. Strings would need `os.path` functions and manual joins — error-prone.
**Reference:** `infrastructure/storage/local.py:23, 38-59, 76-81`.

### Q227. `self._base_path / key` in `_full_path` — what does `/` do on a `Path`?

**Answer:** `Path.__truediv__` is overloaded to join path segments. `Path("/app/storage") / "a/b.png"` → `Path("/app/storage/a/b.png")` — safer and more readable than string concat.
**Reference:** `local.py:50-59`.

### Q228. `file_path.parent.mkdir(parents=True, exist_ok=True)` in `upload` — what do the kwargs do?

**Answer:** `parents=True` creates all missing intermediate directories (like `mkdir -p`); `exist_ok=True` doesn't error if it already exists — idempotent directory creation.
**Reference:** `local.py:74`.

### Q229. Why does `upload` catch `OSError` and raise `StorageError`?

**Answer:** `OSError` covers disk-full, permission-denied, path-too-long — the caller shouldn't need to know filesystem details. Translating to `StorageError` keeps the `StorageProvider` contract uniform.
**Reference:** `local.py:76-81`.

### Q230. `async with httpx.AsyncClient(...) as client` in `stock.py` — what does the client manage?

**Answer:** `AsyncClient` holds a connection pool (TCP keep-alive sockets). `async with` opens it for the block and closes on exit — no leaked sockets, and pooling reuses connections across requests.
**Reference:** `ai/providers/stock.py:54`.

### Q231. `httpx.AsyncClient(timeout=self._timeout, follow_redirects=True)` — why set timeout at client level?

**Answer:** Per-client default timeout bounds every request made through it — no forgotten per-request timeout. `follow_redirects=True` handles CDN redirect chains automatically.
**Reference:** `stock.py:54`.

### Q232. Why is `download` `async def` but uses `Path.read_bytes()` (blocking)?

**Answer:** The method is `async` to satisfy the `StorageProvider` ABC, but `read_bytes` is blocking file I/O. For small local files it's acceptable; true non-blocking would use `aiofiles` or `asyncio.to_thread`.
**Reference:** `local.py:83-104`.

### Q233. `gemini.py` uses `asyncio.to_thread(...)` around SDK calls — why is sync SDK work offloaded?

**Answer:** The Google SDK is synchronous and would block the event loop (freezing all tasks). `to_thread` runs it in a worker thread, returning an awaitable — async compatibility without rewriting the SDK.
**Reference:** `ai/providers/gemini.py:121, 183, 253`.

### Q234. `asyncio.wait_for(asyncio.to_thread(...), timeout)` in `imagen.py` — what does `wait_for` add?

**Answer:** `wait_for` cancels/raises `TimeoutError` if the coroutine exceeds `timeout`. It wraps the threaded call so a hung SDK request can't block forever — async timeout around sync work.
**Reference:** `ai/providers/imagen.py:127-128`.

### Q235. `asyncio.create_subprocess_exec` in `ffmpeg_renderer.py` — how is subprocess I/O async?

**Answer:** `create_subprocess_exec` launches FFmpeg and returns a `Process` with async `communicate()`/`wait()`. `stdout=PIPE`/`stderr=PIPE` stream output without blocking the loop — the OS-level process runs truly in parallel.
**Reference:** `composition/ffmpeg_renderer.py:609-612`; also `workflow_tasks.py:842`.

### Q236. `prompt_manager.py` loads `.txt`/`.yaml` prompt files — why file-based prompts?

**Answer:** Prompts are version-controlled content, not code — storing them as files lets non-programmers edit and allows hot-reloading without redeploying Python. `Path.read_text()`/`open()` reads them.
**Reference:** `ai/prompts/prompt_manager.py:128-131, 178, 244`.

### Q237. `os.walk` vs `Path.rglob`/`iterdir` in `list_files` — why `os.walk`?

**Answer:** `os.walk` lazily yields `(dirpath, dirnames, filenames)` per level — memory-efficient recursive traversal. The code builds relative keys and stops at `limit` — bounded laziness.
**Reference:** `local.py:149-177`.

### Q238. `redis.ping()` in `main.py` — what kind of I/O is this?

**Answer:** A network round-trip to Redis over TCP. It's `await`ed inside lifespan — if it fails, the app logs and continues (optional dependency).
**Reference:** `main.py:93-95`.

### Q239. `httpx` vs `requests` — why does the project use `httpx`?

**Answer:** `httpx.AsyncClient` is natively async — non-blocking HTTP. `requests` is blocking, which would stall the event loop. Async I/O is required for concurrent provider calls.
**Reference:** `pyproject.toml` includes `httpx`; `stock.py:20` imports it.

### Q240. `SessionLocal()` / `async_sessionmaker` DB I/O — why async SQLAlchemy?

**Answer:** `AsyncSession` + `asyncpg` driver makes DB queries awaitable — a slow query doesn't block other coroutines. This is essential for a FastAPI app serving many requests.
**Reference:** `workflow_tasks.py:537-543`; `conftest.py:35-41`.

### Q241. `file_path.unlink()` in `delete` — what does `Path.unlink` do?

**Answer:** `unlink()` removes a file (POSIX-style name). `missing_ok` isn't set, but `exists()` was checked first — a delete that returns `False` on missing file.
**Reference:** `local.py:106-125`.

### Q242. `workflow_tasks.py` writes `workflow_state.json` via `open()`/`Path` — where?

**Answer:** Lines ~170-244 handle state serialization to storage/JSON — file I/O for checkpointing. The exact `open` calls write serialized `WorkflowState` to storage keys.
**Reference:** `workflow_tasks.py:170, 210, 241` (file/JSON writes), `:837, 907, 944`.

### Q243. `shutil` imported in `local.py` — what would it be used for?

**Answer:** `shutil` provides higher-level file ops (copy, move, `rmtree`). Imported but the shown methods don't use it — likely for future cleanup or directory ops.
**Reference:** `local.py:10` (`import shutil`).

### Q244. Why is `content_type` accepted in `upload` but ignored for local storage?

**Answer:** The `StorageProvider` interface includes it for S3/GCS (object metadata). Local filesystem doesn't store MIME types — the param exists to satisfy the shared interface.
**Reference:** `local.py:61` (param) — docstring notes it's unused locally.

### Q245. `await session.commit()` in `workflow_tasks` — what I/O does commit trigger?

**Answer:** `commit()` flushes pending ORM changes and issues SQL `COMMIT` over asyncpg — a network round-trip to Postgres. It's awaited so the loop stays free during the DB call.
**Reference:** `workflow_tasks.py:599, 677`.

### Q246. `engine.begin()` in `main.py` — what does `async with` + `conn.execute(text("SELECT 1"))` verify?

**Answer:** It's a connectivity check: `SELECT 1` is a trivial query that fails fast if Postgres is unreachable/credentials wrong. `run_sync(create_all)` runs DDL inside the same transaction context.
**Reference:** `main.py:65-76`.

### Q247. `aiofiles` is in `pyproject.toml` — is it used in `src/`?

**Answer:** `aiofiles` provides `aiofiles.open` for truly non-blocking file I/O, but `local.py` uses blocking `Path` methods — acceptable for small local files, but `aiofiles`/`to_thread` would be better for large media.
**Reference:** `pyproject.toml` dep; `local.py` uses `Path` (sync) methods.

### Q248. `get_db_session` yields an `AsyncSession` — what I/O boundary does it manage?

**Answer:** It creates a session from the pooled engine, yields it to the route, then closes it — bounding the DB connection checkout to the request lifetime via a generator dependency.
**Reference:** `infrastructure/database/engine.py` `get_db_session`.

### Q249. `stream()` providers write chunks to callers — how does LLM streaming differ from `generate()`?

**Answer:** `stream` yields partial `StreamingChunk`s as tokens arrive — I/O pipelined to the consumer. `generate` awaits the full response. Streaming is lower-latency perceived I/O for long outputs.
**Reference:** `llm_gateway.py:287-336` vs `generate` methods.

### Q250. Why are all provider `upload`/`download`/`generate` methods `async` even when using sync file I/O?

**Answer:** Uniform async interface (`StorageProvider` ABC) lets callers `await` everything consistently. Blocking calls inside are acceptable when fast, and can be upgraded to `to_thread`/`aiofiles` later without changing signatures.
**Reference:** `core/interfaces.py` — `StorageProvider` async methods; `local.py` implements them.

---

## Section 11 — Threading vs Multiprocessing (Q251–Q275)

### Diagram: where threads, processes, and the event loop split work

```text
FastAPI process (1 event loop, asyncio)
 ├── async coroutines: API routes, DB, HTTP, LLM calls
 ├── asyncio.to_thread ──► worker thread pool ──► sync SDK (google-generativeai, TTS)
 └── asyncio.create_subprocess_exec ──► FFmpeg (separate OS process)

Celery worker process (--pool=solo)
 └── each task: asyncio.run(_run_workflow) → its own event loop + task-local engine

PostgreSQL / Redis / providers → separate servers (networked)

Threads  → I/O-bound (network, blocking SDKs), share memory, GIL-limited for CPU
Processes→ CPU-bound or separate runtime (FFmpeg render), isolated memory, no GIL
```

### Q251. Why does Celery use `--pool=solo` on Windows?

**Answer:** Celery's default `prefork` pool uses `fork()` + multiprocessing, which is unreliable on Windows. `solo` runs all tasks in one process/thread — the only workable Windows option.
**Reference:** AGENTS.md "Known Gotchas" — `--pool=solo`.

### Q252. `asyncio.to_thread(self._generate_image_sync, ...)` in `imagen.py` — why threads, not processes?

**Answer:** The SDK call is I/O-bound (network to Imagen API). Threads share memory, cheap, and the GIL doesn't block I/O waits. `to_thread` runs the sync function in the executor pool while the coroutine awaits.
**Reference:** `ai/providers/imagen.py:128`.

### Q253. `asyncio.create_subprocess_exec` for FFmpeg — why a process, not a thread?

**Answer:** FFmpeg is a separate binary — it must run as an OS process. Plus video rendering is CPU/memory-heavy; a subprocess gives true parallel CPU cores and isolation from the app's GIL.
**Reference:** `composition/ffmpeg_renderer.py:609`; `rendering/ffmpeg.py:80`.

### Q254. `_run_workflow` creates a *new* `create_async_engine` per task — why not share the app's engine?

**Answer:** asyncpg connections are bound to the event loop that created them. A Celery task runs a fresh `asyncio.run` loop; reusing the app's engine gives "attached to a different loop" errors. A task-local engine is loop-safe.
**Reference:** `workflow_tasks.py:526-543` (comment explains exactly this).

### Q255. `asyncio.Lock()` in `render_queue.py`/`queue.py`/`queue_manager.py` — what does it protect?

**Answer:** Shared mutable state (a queue dict, counters) accessed by many coroutines. The lock serializes critical sections — only one coroutine mutates at a time, preventing lost updates.
**Reference:** `composition/render_queue.py:39`, `publishing/queue.py:42`, `generation/queue_manager.py:36`.

### Q256. `asyncio.Semaphore(max_workers)` in `ConcurrencyManager` — semaphore vs lock?

**Answer:** A semaphore allows N concurrent holders (rate limiting); a lock allows exactly 1. The semaphore limits concurrent generation jobs — e.g., max 4 at once globally, 2 per provider.
**Reference:** `generation/concurrency.py:46, 67, 78`.

### Q257. Why does `ConcurrencyManager` have *three* semaphore levels (global, provider, project)?

**Answer:** Multi-level rate limiting: global caps total concurrency, provider respects API rate limits, project ensures fairness. `acquire()` must win all three before running a job.
**Reference:** `concurrency.py:122-153`.

### Q258. `asyncio.to_thread` vs `run_in_executor` — is the project using the modern API?

**Answer:** `asyncio.to_thread` (3.9+) is the modern, simpler API — the project uses it throughout (`gemini.py`, `imagen.py`, `veo.py`, `google_tts.py`, `langfuse_client.py:199`). `run_in_executor` is the older equivalent.
**Reference:** `ai/providers/*.py`, `infrastructure/observability/langfuse_client.py:199`.

### Q259. Why can't you share an `asyncio.Semaphore` between the API process and Celery worker?

**Answer:** `asyncio` primitives are tied to a specific event loop *and* process memory. Separate processes can't share them — you'd need Redis-based distributed locks for cross-process coordination.
**Reference:** semaphores are per-process in `concurrency.py`.

### Q260. `asyncio.run` in `execute_workflow_task` — what does it create and destroy?

**Answer:** `asyncio.run` creates a new event loop, runs the coroutine, then closes the loop. Each Celery task gets a fresh loop — clean, no stale task/loop contamination.
**Reference:** `workflow_tasks.py:519`.

### Q261. Why is `await asyncio.sleep(delay)` used instead of `time.sleep`?

**Answer:** `time.sleep` blocks the whole thread/event loop, freezing other tasks. `asyncio.sleep` yields control back to the loop — other coroutines run during the delay.
**Reference:** `retry_policy.py:84`, `llm_gateway.py:432`, `concurrency.py`.

### Q262. `asyncio.gather(*handlers)` in `event_bus.py` — what concurrency does it give?

**Answer:** `gather` schedules all handler coroutines concurrently on one loop — they interleave at `await` points. It's cooperative multitasking (not threads), so all must be `async` I/O.
**Reference:** `application/services/event_bus.py:148`.

### Q263. `asyncio.wait_for` wraps provider calls — what does the timeout prevent?

**Answer:** It caps how long a coroutine may run; on timeout it cancels the task and raises `TimeoutError`. This bounds provider latency — a hung Gemini call can't stall the workflow.
**Reference:** `ai/providers/imagen.py:127`, `veo.py:66`, `gemini.py:120`, `engine.py:259`.

### Q264. `threading` isn't imported in `src/` — why does the project use `asyncio.to_thread` instead of `threading.Thread`?

**Answer:** `to_thread` integrates a blocking call into the existing event loop with an awaitable result — no manual thread management, `join`, or result-passing. Cleaner for "run one sync thing without blocking".
**Reference:** `ai/providers/imagen.py:128` vs no `import threading` in `src/`.

### Q265. Celery prefork vs `--pool=solo` — what changes in concurrency?

**Answer:** Prefork spawns N worker processes (true parallelism, process isolation); `solo` runs one task at a time in the worker process. Solo avoids Windows fork issues but loses parallelism — fine for this project's single-GPU/API budget.
**Reference:** AGENTS.md + `celery_app.py` config.

### Q266. `asyncio.subprocess.PIPE` on stdout/stderr — why pipe FFmpeg output?

**Answer:** Piping captures FFmpeg's logs/progress without blocking. `communicate()`/`readline()` let the app stream stderr, detect completion, and surface render errors — controlled process I/O.
**Reference:** `composition/ffmpeg_renderer.py:609-612`.

### Q267. Why is a per-task `async_sessionmaker` created rather than a global session pool?

**Answer:** Sessions and connections bind to their event loop. A global factory shares connections across loops → "loop is closed" crashes. Task-local factory + task-local engine = loop-consistent DB access.
**Reference:** `workflow_tasks.py:537-543`.

### Q268. `langfuse_client.py` uses `asyncio.to_thread(self._client.flush)` — why thread a flush?

**Answer:** `langfuse` SDK's `flush` is synchronous network I/O — threading prevents blocking the event loop while sending trace data.
**Reference:** `infrastructure/observability/langfuse_client.py:199`.

### Q269. `publishing/youtube.py` polls with `await asyncio.sleep(0.1)`/`sleep(0.05)` — why async polling?

**Answer:** YouTube upload status polling is I/O-bound. `asyncio.sleep` yields during the wait, letting other tasks progress — cooperative polling without busy-waiting a thread.
**Reference:** `publishing/youtube.py:196-213, 366`.

### Q270. `asyncio.Semaphore` vs `asyncio.BoundedSemaphore` — which does the project use and why it matters?

**Answer:** Plain `Semaphore`. `BoundedSemaphore` raises if released more than acquired (catches double-release bugs). The project manually releases in `release()` — BoundedSemaphore would catch over-release.
**Reference:** `concurrency.py:46`.

### Q271. Why do `acquire()`/`release()` need `try/except` to unwind nested semaphores?

**Answer:** If `project_semaphore.acquire()` fails after `provider` and `global` succeeded, the `except` releases them — preventing semaphore leak. Nested acquire needs explicit cleanup on partial failure.
**Reference:** `concurrency.py:140-153`.

### Q272. When would this project need `multiprocessing` instead of `to_thread`?

**Answer:** For CPU-bound work in Python code (e.g., image encoding, heavy text processing) where the GIL blocks parallelism. `to_thread` can't parallelize CPU work; `multiprocessing` uses separate processes with separate GILs.
**Reference:** backend/src/ai/providers/imagen.py:128 (to_thread), backend/src/composition/ffmpeg_renderer.py (subprocess).

### Q273. `asyncio.run` inside a Celery task — why is creating a new loop per task safe?

**Answer:** `asyncio.run` creates *and closes* a fresh loop in the task's thread, avoiding the "different loop" connection-bound issue. The task-local engine pairs with this loop.
**Reference:** `workflow_tasks.py:519, 526-543`.

### Q274. `process.communicate()` vs `process.wait()` in subprocess handling — what's the difference?

**Answer:** `communicate()` reads all stdout/stderr and waits for exit — prevents deadlock when pipes fill. `wait()` only waits for exit — can deadlock if child writes lots to a full pipe.
**Reference:** `ffmpeg_renderer.py` — reads process output.

### Q275. Why does the project avoid `threading`/`multiprocessing` in `src/` but use `asyncio` heavily?

**Answer:** The workload is I/O-bound (DB, HTTP, provider APIs, file I/O). asyncio's cooperative model on one thread is simpler and lighter than threads/processes — no locks on shared Python objects, no GIL contention for I/O.
**Reference:** pervasive `async def`/`await`/`asyncio.*` throughout `src/`; zero `threading`/`multiprocessing` imports.

---

## Section 12 — `asyncio`, Coroutines, Tasks, and Event Loops (Q276–Q300)

### Diagram: the event loop driving a workflow

```text
Celery worker thread
 │
 asyncio.run(_run_workflow)          ← creates + owns event loop
 │
 event loop
   ├─► _run_workflow coroutine
   │      ├─► await session_factory()  → suspends, loop free
   │      ├─► await provider.generate() → task yields on network I/O
   │      ├─► await asyncio.sleep(backoff)  → timer schedules resume
   │      ├─► asyncio.to_thread(sync_sdk)   → offload to thread pool
   │      ├─► asyncio.gather(h1,h2,h3)      → concurrent handlers
   │      └─► await session.commit()        → DB I/O, loop stays free
   │
   └── loop runs ONE coroutine at a time, switching at each await
```

### Q276. What does `async def` + `await` actually mean in `llm_gateway.generate`?

**Answer:** `async def` makes it a coroutine function. `await provider.generate()` suspends the coroutine at the network call, returning control to the loop — other coroutines run until the response arrives.
**Reference:** `ai/gateway/llm_gateway.py` `generate`/`stream`.

### Q277. `asyncio.run(_run_workflow(...))` — what does `asyncio.run` set up?

**Answer:** It creates an event loop, runs the top coroutine to completion, handles cleanup (pending tasks, generators), then closes the loop. It's the single entry point for async programs.
**Reference:** `workflow_tasks.py:519`.

### Q278. Why can't you call `asyncio.run` inside an already-running loop?

**Answer:** `asyncio.run` raises "event loop is already running" — it wants to own loop lifecycle. Inside a loop (e.g., a FastAPI handler), you just `await` the coroutine or `create_task`.
**Reference:** Celery (no loop) → `asyncio.run`; FastAPI (loop exists) → direct `await`.

### Q279. `await` vs calling a coroutine without await — what happens if you forget `await`?

**Answer:** Calling `coro()` returns a coroutine object — the body never runs. Forgetting `await` silently skips the work (and warns "coroutine was never awaited"). Always `await` or `create_task` it.
**Reference:** Risk exists in any `async` caller; caught by linters/tests.

### Q280. `asyncio.create_task` vs `await` — when does the project schedule background work?

**Answer:** `await` runs to completion inline. `create_task` schedules it on the loop to run concurrently — e.g., `event_bus` could `create_task` non-critical notifications so the response doesn't wait.
**Reference:** `event_bus.py` uses `gather` (concurrent); `create_task` pattern available.

### Q281. `asyncio.gather(h1, h2, h3)` in `event_bus.py` — what does it return?

**Answer:** It returns a list of results in input order after all complete (or raises on first failure with `return_exceptions=False`). All handlers run concurrently on the loop.
**Reference:** `application/services/event_bus.py:148`.

### Q282. `asyncio.wait_for(coro, timeout)` — what does cancellation look like inside the coroutine?

**Answer:** `wait_for` cancels the task; the coroutine receives `asyncio.CancelledError` at its current `await`. `try/except CancelledError`/`finally` inside the coroutine can clean up. Provider timeouts rely on this.
**Reference:** `ai/providers/imagen.py:127`, `engine.py:259`.

### Q283. `asyncio.Semaphore.acquire()`/`release()` — how does the semaphore suspend tasks?

**Answer:** When the count hits 0, `acquire()` suspends the coroutine in a wait queue. When another task `release()`s, a waiter wakes and proceeds — backpressure for concurrency limiting.
**Reference:** `concurrency.py:46, 140-153`.

### Q284. `asyncio.Lock` in `render_queue.py` — why async lock and not `threading.Lock`?

**Answer:** `threading.Lock.acquire()` blocks the whole thread — bad in async. `asyncio.Lock` suspends the coroutine instead, keeping the loop free. Only one coroutine holds it at a time.
**Reference:** `composition/render_queue.py:39`.

### Q285. `asyncio.Queue` — where would a producer-consumer queue fit in this project?

**Answer:** For a render/asset job queue inside a process: producers `queue.put(job)`, worker coroutines `queue.get()` — decouples production from consumption with backpressure. The project uses Celery (Redis) for cross-process queuing instead.
**Reference:** `composition/render_queue.py`, `generation/queue_manager.py` (in-process queues with `Lock`).

### Q286. `yield` in async generators (`stream`) vs `await` — how do they interact?

**Answer:** An `async def` generator can `await` (suspend for I/O) *and* `yield` (produce a value). `stream` awaits provider chunks and yields them — interleaving suspension and production.
**Reference:** `llm_gateway.py:287-336`.

### Q287. Why does `workflow_tasks` sleep `asyncio.sleep(_STEP_DELAY_SECONDS)` between steps?

**Answer:** The delay gives the UI time to poll/display step transitions and lets the loop breathe between heavy steps — cooperative pacing, not CPU spin.
**Reference:** `workflow_tasks.py:678`.

### Q288. `asyncio.to_thread` — where does the work actually run?

**Answer:** In the loop's default `ThreadPoolExecutor`. The coroutine awaits a Future that completes when the thread finishes — bridging blocking code into the async world.
**Reference:** `ai/providers/gemini.py:121`.

### Q289. `await conn.run_sync(Base.metadata.create_all)` in `main.py` — why `run_sync`?

**Answer:** SQLAlchemy's `create_all` is sync DDL. `conn.run_sync` runs it on the connection's sync executor within the async context — necessary because metadata operations aren't async-native.
**Reference:** `main.py:74-76`.

### Q290. What is a coroutine vs a task vs a future in this codebase?

**Answer:** Coroutine = `async def` object (suspended function). Task = a coroutine scheduled on the loop (concurrent). Future = a placeholder for a result (`gather` returns them). `await` unwraps any of these.
**Reference:** used throughout; `gather`/`wait_for`/`create_task` create tasks/futures.

### Q291. Why does `_run_workflow` commit after each step (`await session.commit()`)?

**Answer:** So the UI polling sees step progress immediately and a crash doesn't lose already-completed steps — checkpointing via DB commits between long-running steps.
**Reference:** `workflow_tasks.py:677`.

### Q292. `asyncio.Semaphore` blocking in `acquire` — why is `await` needed to acquire?

**Answer:** If slots are exhausted, `acquire()` must suspend until a release — suspension requires `await`. A sync acquire would either block the thread or fail immediately.
**Reference:** `concurrency.py:140-144`.

### Q293. `engine.py` `async with engine.begin()` — how is async DB transaction different from sync?

**Answer:** `async with` uses `__aenter__`/`__aexit__` with awaitable commit/rollback — the transaction's network calls don't block the loop. Sync `with engine.begin()` would block.
**Reference:** `main.py:65`; `infrastructure/database/engine.py`.

### Q294. `asyncio.sleep` in `retry_policy.wait` — why async sleep between retries?

**Answer:** The retry backoff wait shouldn't block the loop. `await asyncio.sleep(delay)` suspends the retry coroutine while other work proceeds — async-friendly backoff.
**Reference:** `retry_policy.py:77-84`.

### Q295. What happens if a coroutine in `asyncio.gather` raises?

**Answer:** `gather` propagates the first exception (with default `return_exceptions=False`) — other tasks keep running but the caller sees the error. `return_exceptions=True` would collect them as results.
**Reference:** `event_bus.py:148` (uses default propagate behavior).

### Q296. `AsyncSessionLocal()` context manager in `main.py` — how does it differ from `engine.begin()`?

**Answer:** `AsyncSessionLocal()` gives an ORM session (identity map, ORM objects, `commit`/`rollback` methods). `engine.begin()` gives a raw connection + transaction. Different abstraction levels — ORM vs connection.
**Reference:** `main.py:84` vs `:65`.

### Q297. Why is `asyncio.run` called *once* per Celery task rather than once per worker?

**Answer:** Each task is an independent unit; a fresh loop per task avoids leaking tasks/connections across jobs and matches the task-local engine lifetime. Clean isolation.
**Reference:** `workflow_tasks.py:519`.

### Q298. `getattr(container, "langfuse_client", None)` — how does optional service access interact with await?

**Answer:** `getattr` is sync — it just reads the attribute. The async part is later `await`ing `langfuse.start_trace`/`update_trace`. Sync attribute access doesn't need await.
**Reference:** `workflow_tasks.py:576`.

### Q299. `await asyncio.to_thread` for SDK calls — why is `await` still needed on `to_thread`?

**Answer:** `to_thread` returns an awaitable — the thread runs concurrently but you must `await` to get its result and let the loop interleave. Without `await`, the thread runs but you never get the value back to the coroutine.
**Reference:** `imagen.py:127-128` (`await asyncio.wait_for(asyncio.to_thread(...))`).

### Q300. What breaks if two coroutines write `self._cache` in `llm_gateway` without a lock?

**Answer:** A race — interleaved awaits could double-write or miss keys. `llm_gateway` has `self._cache.clear()` in `shutdown` — a dict mutation that's safe only because access isn't concurrent-critical or is naturally serialized.
**Reference:** backend/src/ai/gateway/llm_gateway.py:374-376 (self._cache), backend/src/generation/concurrency.py (shared counters).

## Section 13 — Memory Model and Mutable Objects (Q301–Q325)

### Diagram: how `WorkflowState` and mutable defaults behave

```text
LangGraph node              WorkflowState (one shared object)
     │                        ┌──────────────────────────────┐
     │  state.research = ...  │ project, research, scenes[], │
     │───────────────────────►│ assets[], execution.errors[] │
     │  state.cost.add(...)   │ metadata.custom{}            │
     │                        └──────────────┬───────────────┘
     │                                       │
     │   ALL nodes share ONE object — mutation is the mechanism
     ▼
next node sees the same mutated state

danger: Field(default_factory=list) per instance ✓
        but nodes share the SAME state object intentionally
```

### Q301. `WorkflowState` is mutated by every node — is this shared mutable state a bug?

**Answer:** It's intentional here — LangGraph's state pattern. Each node mutates and returns the same object, accumulating `research`, `scenes`, `assets`, `cost`. Shared mutation is the design; per-node copies would break accumulation.
**Reference:** `workflow/state.py:26-29` (usage doc), `:395-448`.

### Q302. `Field(default_factory=list)` on `scenes`/`assets`/`errors` — what does the factory fix?

**Answer:** Without a factory, `scenes: list = []` would evaluate `[]` once at class definition — all `WorkflowState`s share one list, so one workflow's scenes leak into another. `default_factory=list` gives each instance a fresh list.
**Reference:** `workflow/state.py:430-431, 337-339`.

### Q303. `Project.__init__` takes `tags: list[str] | None = None` then `tags or []` — what trap does this dodge?

**Answer:** The mutable-default trap. `def __init__(self, tags=[])` shares one list across all `Project`s. `None` + `or []` creates a fresh list per call.
**Reference:** `domain/entities/project.py:63`.

### Q304. `metadata.custom["langfuse_trace_id"] = trace_id` mutates a nested dict — is this safe?

**Answer:** `metadata` is `WorkflowMetadata` with `custom: dict[str, Any]` — the dict is intentionally mutable shared state for cross-cutting trace data. Safe because it's a designated extension point, not a schema field.
**Reference:** `workflow/state.py:320` (`custom` field); `workflow_tasks.py:590`.

### Q305. `RetryResult` fields like `completed_at` are set later — why mutable here?

**Answer:** The result object is built incrementally during `RetryExecutor.execute` — `completed_at`/`last_error` filled at the end. A mutable dataclass fits "result accumulated over time".
**Reference:** `workflow/retry_policy.py:142-160`, `execute` at `:177+`.

### Q306. `self._provider_semaphores` dict is mutated by `set_provider_limit` — what does mutability enable?

**Answer:** Runtime reconfiguration — replacing `self._provider_semaphores[provider]` with a new `Semaphore(limit)` updates limits without rebuilding the manager.
**Reference:** `generation/concurrency.py:67, 85, 92`.

### Q307. `llm_gateway` keeps `self._cache` and clears it in `shutdown` — what memory concern does this show?

**Answer:** A long-lived gateway accumulates cached responses in `self._cache` — reachable, so GC won't free them. `shutdown()` explicitly clears it — manual release of retained references.
**Reference:** `ai/gateway/llm_gateway.py:374-376`.

### Q308. `CostData.add(amount)` mutates `self.total_cost_usd` — why a method instead of direct field write?

**Answer:** The method encapsulates the invariant (e.g., categorizing cost, updating timestamp). Direct `state.cost.total_cost_usd += x` would bypass any bookkeeping logic — methods centralize mutation rules.
**Reference:** `workflow/state.py:450-452` (`add_cost`), `CostData.add`.

### Q309. `self._daily_counts: dict[str, int]` in `ConcurrencyManager` — why a mutable dict of counters?

**Answer:** Quota tracking needs per-date counters that grow and mutate over time — a dict is the natural mutable map. `record_job` increments `self._daily_counts[date_key]` in place.
**Reference:** `generation/concurrency.py:55-56, 114-120`.

### Q310. `research.sources: list[ResearchSource]` — what does a mutable nested list mean for nodes?

**Answer:** Nodes can `state.research.sources.append(source)` to accumulate sources as research proceeds — mutability lets the list grow within the shared state object across nodes.
**Reference:** `workflow/state.py:96`.

### Q311. `ExecutionStatus.completed_agents: list[AgentType]` — why check `if agent not in ...` before append?

**Answer:** Prevents duplicate entries on retry/re-run — the list should be a set of completed agents. `mark_agent_complete` guards against re-adding, keeping the history accurate.
**Reference:** `workflow/state.py:356-359`.

### Q312. Why is `WorkflowState.metadata.custom` a dict instead of typed fields?

**Answer:** Escape hatch — langfuse trace IDs, step_input/output, final_video_path are dynamic keys that don't deserve schema fields. `dict[str, Any]` trades type-safety for flexibility.
**Reference:** `workflow/state.py:320`; used at `workflow_tasks.py:590, 661-662`.

### Q313. `frozenset` for `retryable_errors` default — why immutable for a "config" set?

**Answer:** Frozen set prevents mutation of the shared default and makes `RetryPolicy` (frozen) hashable — required because `RetryPolicies.*` are class-level shared instances.
**Reference:** `retry_policy.py:39-42, 90-136`.

### Q314. `self._session_factory` stored on `UnitOfWork` — what does instance-state mean for reuse?

**Answer:** Each `UnitOfWork` instance holds its own session factory reference — creating sessions per `async with`. The instance is short-lived (one transaction), so its state doesn't leak across transactions.
**Reference:** `unit_of_work.py:50, 64`.

### Q315. `workflow_state = await _create_step_output(...)` reassigns each step — is `workflow_state` being replaced or mutated?

**Answer:** `_create_step_output` mutates fields on the passed `workflow_state` and returns it — the name is rebound to the same object. Mutation-in-place, not replacement.
**Reference:** `workflow_tasks.py:651-659`.

### Q316. `MockLLMProvider._call_count += 1` — why track call count on the mock?

**Answer:** Tests assert `call_count` to verify the gateway actually called the provider N times (e.g., retry count verification) — mutable counter for behavioral assertions.
**Reference:** `tests/mocks/providers.py:44, 54, 78-79`.

### Q317. `self._history` list in `PromptExecutor` — why is a shared mutable list OK per-instance?

**Answer:** Each `PromptExecutor` owns its history — the mutable list accumulates execution records within that executor's lifetime. No cross-instance leak because it's instance state, not a class attribute.
**Reference:** `ai/agents/prompt_executor.py` (`_history` field).

### Q318. `del self._data[key]` in `MockStorageProvider` — what does mutating the dict simulate?

**Answer:** `self._data` is an in-memory dict standing in for S3/local storage. `del` simulates file deletion — the mock stores bytes in a dict keyed by storage key.
**Reference:** `tests/mocks/providers.py:212-216`.

### Q319. `loop.close()` after `yield loop` in `conftest.py` — what does closing prevent?

**Answer:** It releases the event loop's resources (pending task watchers, I/O selectors) so pytest doesn't leak loops per session — deterministic cleanup via fixture teardown.
**Reference:** `tests/conftest.py:20-25`.

### Q320. `field(default_factory=lambda: datetime.now(timezone.utc))` — why lambda?

**Answer:** `default_factory` needs a *callable* that returns the value. `datetime.now` isn't called at class-definition time (that would freeze the timestamp); the lambda defers the call to each instance creation.
**Reference:** `retry_policy.py:159`, `workflow/state.py:334`.

### Q321. `list(self.node_history)` in `get_node_history` — why return a copy?

**Answer:** Returning the internal list would let callers mutate `self.node_history` (append/clear), breaking encapsulation. `list(...)` shallow-copies — callers see the data but can't corrupt the internal history.
**Reference:** `workflow/state.py:384`.

### Q322. `self._responses` list in `MockLLMProvider` is indexed cyclically — why a list of canned responses?

**Answer:** `responses[i % len]` cycles through configured responses — lets tests script "first call returns A, second returns B" deterministically without a real LLM.
**Reference:** `tests/mocks/providers.py:39, 55`.

### Q323. Why does `workflow/state.py` import `Field` for `default_factory` instead of relying on defaults?

**Answer:** Pydantic validates and needs `Field` metadata (descriptions, factories, aliases). `default_factory` specifically tells Pydantic to call a factory per instance — required for correct mutable/derived defaults in models.
**Reference:** `workflow/state.py:38` (`Field` import), usage throughout.

### Q324. `if self._initialized:` checks on `LocalStorageProvider`/`ConcurrencyManager` — why an init flag?

**Answer:** Two-phase init: `__init__` is cheap, `initialize()` does real setup (mkdir, connect). The flag lets methods guard "not ready yet" — prevents use-before-init bugs via `_ensure_initialized()`.
**Reference:** `local.py:25, 46-48`.

### Q325. `metadata: dict[str, Any] | None = None` in `Project` — why `| None` then `or {}`?

**Answer:** `metadata or {}` — `None` → fresh dict. Same mutable-default fix: each `Project` gets its own metadata dict, not a shared class-level `{}`.
**Reference:** `domain/entities/project.py:64`.

---

## Section 14 — Testing with `pytest` (Q326–Q350)

### Diagram: the test architecture

```text
backend/tests/
├── conftest.py              ← fixtures: event_loop, test_db (async SQLite)
├── factories.py             ← object mothers for entities
├── mocks/providers.py       ← MockLLMProvider, MockStorageProvider (fake impls)
└── unit/
    ├── test_llm_gateway.py  ← LLMGateway + MockRegistry + MockConfig
    ├── test_exceptions.py   ← AppError hierarchy contract tests
    ├── test_config.py       ← Settings/env parsing
    └── ... (~50 files)

Flow: pytest collects test_* → resolves fixtures (dependency-injected)
      → runs async tests via pytest-asyncio → yields/teardowns fixtures
```

### Q326. What does `@pytest.fixture` do to `test_db` and `event_loop` in `conftest.py`?

**Answer:** It registers them as injectable fixtures. pytest sees a test param `test_db`, calls the fixture, injects the yielded `AsyncSession`, then runs post-`yield` teardown — dependency injection for tests.
**Reference:** `backend/tests/conftest.py:20-46`.

### Q327. `scope="session"` on `event_loop` vs `scope="function"` on `test_db` — what do scopes mean?

**Answer:** `session` = created once for the whole run (event loop shared). `function` = fresh per test (each test gets isolated SQLite DB). Scope controls fixture lifetime/cost.
**Reference:** `conftest.py:20` (`scope="session"`), `:28` (`scope="function"`).

### Q328. `yield session` inside `test_db` — what two phases does the fixture have?

**Answer:** Setup (create engine, `create_all`, yield session) → test runs → teardown (`drop_all`, `dispose`). The `yield` splits setup/teardown like a context manager.
**Reference:** `conftest.py:35-46`.

### Q329. `create_async_engine("sqlite+aiosqlite:///:memory:")` — why in-memory SQLite for tests?

**Answer:** An ephemeral `:memory:` DB is fast, requires no Docker/Postgres, and is destroyed with the engine. `async_sessionmaker` + `run_sync(create_all)` build the schema per test.
**Reference:** `conftest.py:35-37`.

### Q330. `@pytest.mark.asyncio` on `test_generate` — why is it needed?

**Answer:** `pytest` runs sync functions; `async def` tests need the asyncio runner plugin. The marker tells pytest-asyncio to run the coroutine on the event loop.
**Reference:** `tests/unit/test_llm_gateway.py:66-67`.

### Q331. `MockRegistry` in `test_llm_gateway.py` is a tiny class — why not use `unittest.mock.Mock`?

**Answer:** A hand-written stub (`MockRegistry`) gives precise control over `get_providers_by_type` return — clearer than configuring `Mock(return_value=...)` and documents the registry contract.
**Reference:** `test_llm_gateway.py:16-26`.

### Q332. `mock_registry`/`mock_config` fixtures inject into `llm_gateway` fixture — what pattern is this?

**Answer:** Fixture composition — `llm_gateway` depends on `mock_registry` and `mock_config` fixtures; pytest resolves the dependency graph automatically, ordering fixture setup.
**Reference:** `test_llm_gateway.py:43-62`.

### Q333. `assert result.success is True; assert result.cost_usd >= 0` — why assert multiple fields?

**Answer:** The test verifies the full `GenerationResult` contract — not just "it didn't crash" but success flag, output, token counts, cost, latency — contract completeness.
**Reference:** `test_llm_gateway.py:67-75`.

### Q334. `factories.py` exists — what is a factory in tests?

**Answer:** A helper that builds valid domain objects with sensible defaults (e.g., `make_project(owner_id=...)`). It removes boilerplate object construction from every test — the "object mother" pattern.
**Reference:** `backend/tests/factories.py`.

### Q335. Why does `test_db` run `create_all` per test instead of once?

**Answer:** `scope="function"` + in-memory DB = each test gets a pristine schema. Any leftover rows/constraints from a prior test can't leak — complete isolation.
**Reference:** `conftest.py:28-37, 45-46`.

### Q336. `from src.persistence.models import *` in `conftest.py` — why is this needed for tests?

**Answer:** It ensures all ORM models register on `Base.metadata` before `create_all` runs — otherwise `create_all` only creates tables for models imported so far, causing missing-table errors.
**Reference:** `conftest.py:17`.

### Q337. `pytest_asyncio.fixture` vs `pytest.fixture` — when do you need the async variant?

**Answer:** `async def` fixtures (like `test_db`) need `pytest_asyncio.fixture` so pytest-asyncio can await them. `pytest.fixture` suffices for sync fixtures (like `event_loop`, `mock_registry`).
**Reference:** `conftest.py:28` (`pytest_asyncio.fixture`) vs `:20` (`pytest.fixture`).

### Q338. `test_exceptions.py` asserts `EntityNotFoundError("X", "1").status_code == 404` — why test error contracts?

**Answer:** These constants map to HTTP responses and client-visible codes — a contract. Testing prevents accidental changes (e.g., a subclass flipping 404→400) that would break the API.
**Reference:** `backend/tests/unit/test_exceptions.py`, `core/exceptions.py:45-72`.

### Q339. `test_config.py` — what would it verify about `get_settings()`/`lru_cache`?

**Answer:** That env vars map to fields, `computed_field`s produce correct URLs, defaults apply — and possibly that `get_settings.cache_clear()` refreshes after env changes.
**Reference:** `backend/tests/unit/test_config.py`; `core/config.py`.

### Q340. Why is `MockRegistry` minimal (only 2 methods) instead of implementing the full registry?

**Answer:** Tests only exercise the methods the gateway calls (`get_providers_by_type`, `get_provider_names_by_type`). A minimal stub tests the contract surface the SUT uses — no over-mocking.
**Reference:** `test_llm_gateway.py:16-26`.

### Q341. What does `LLMGateway(registry=mock_registry, config=mock_config)` in the fixture show about DI?

**Answer:** Constructor injection enables substituting dependencies in tests — the gateway is tested against its *interface*, not the real registry/config. Same DI that the container uses in production.
**Reference:** `test_llm_gateway.py:58-60` vs `container.py` injection.

### Q342. `test_auth_*`, `test_api_key_service.py`, `test_business_repositories.py` — how are domain tests structured?

**Answer:** Unit tests per domain module (auth DTOs, entities, exceptions, repositories) — mirroring `src/` layout. Repository tests likely use `test_db` (real SQLite) to test SQL without mocking the DB.
**Reference:** `backend/tests/unit/` file list.

### Q343. `test_db` uses `expire_on_commit=False` in `sessionmaker` — why for tests?

**Answer:** With async sessions, accessing attributes after commit triggers lazy-load errors. `expire_on_commit=False` keeps attributes loaded — convenient for tests asserting on objects post-commit.
**Reference:** `conftest.py:40` and `workflow_tasks.py:541`.

### Q344. Why is `event_loop` a session fixture with `loop.close()` teardown?

**Answer:** All async tests share one loop (session-scoped) to avoid per-test loop creation overhead. `close()` after yield prevents "Task was destroyed but it is pending" warnings.
**Reference:** `conftest.py:20-25`.

### Q345. `mock_config.is_feature_enabled` returns `flag != "provider_fallback"` — why this logic?

**Answer:** It disables provider fallback by default in tests — so tests assert the primary-path behavior deterministically, enabling fallback only in specific fallback tests.
**Reference:** `test_llm_gateway.py:39-40`.

### Q346. What does `assert result.provider == "gemini"` verify?

**Answer:** The provider name returned by `MockLLMProvider.provider_name` (`AIProvider.GEMINI`) propagates through the gateway's result — verifying provider attribution in the response envelope.
**Reference:** `test_llm_gateway.py:71`; `tests/mocks/providers.py:47-48`.

### Q347. `test_correlation.py`, `test_metrics.py`, `test_event_bus.py` — what do cross-cutting tests cover?

**Answer:** They test the observability/support systems independently — correlation IDs propagate, metrics collect, event bus fans out — without needing the full pipeline.
**Reference:** `tests/unit/test_correlation.py`, `test_metrics.py`, `test_event_bus.py`.

### Q348. Why might `test_asset_generation_flow.py` exist separately from `test_llm_gateway.py`?

**Answer:** Different layers — gateway tests verify LLM call mechanics; flow tests verify orchestration across scenes→assets (higher-level integration), probably using mocks for providers.
**Reference:** `tests/unit/test_asset_generation_flow.py` vs `test_llm_gateway.py`.

### Q349. `tests/unit/` naming — how is test organization a convention?

**Answer:** `unit/` (vs `integration/`) groups isolated tests; file names `test_<module>.py` mirror source modules so a `test_llm_gateway.py` obviously covers `src/ai/gateway/llm_gateway.py`.
**Reference:** `backend/tests/unit/` file list.

### Q350. Why is `pytest` + `pytest-asyncio` the right test stack for this async codebase?

**Answer:** Native async fixture/test support (`pytest-asyncio`), rich fixtures, markers, parametrize — essential because nearly every unit under test is `async def` and needs an event loop.
**Reference:** `pyproject.toml` deps (`pytest-asyncio`); `conftest.py` async fixtures.

---

## Section 15 — Mocking and Dependency Injection in Tests (Q351–Q375)

### Diagram: real vs mocked dependency graph

```text
Production wiring:
  route → Depends(get_llm_gateway) → ServiceContainer.llm_gateway → GeminiProvider → Google API

Test wiring:
  test → LLMGateway(registry=MockRegistry, config=MockConfig) → MockLLMProvider → canned str

The gateway code is identical — only the injected collaborators differ.
That's the power of constructor injection + interface-based design.
```

### Q351. Why do `MockLLMProvider` etc. *inherit* the ABC instead of using `unittest.mock`?

**Answer:** Inheriting `LLMProvider` forces the mock to implement every abstract method — a contract check at instantiation. `unittest.mock.Mock` wouldn't guarantee the interface; the hand-written fake also tracks `call_count` for assertions.
**Reference:** `tests/mocks/providers.py:24-79`.

### Q352. `MockLLMProvider.generate` returns `self._responses[i % len]` — what does this enable?

**Answer:** Deterministic, scripted responses — test assert `result.output == "Test response 1"` without an LLM call. `call_count` lets tests verify retry behavior (e.g., fail once, succeed).
**Reference:** `tests/mocks/providers.py:39, 53-55`.

### Q353. `MockStorageProvider._data: dict[str, bytes]` — how does an in-memory dict mock S3/local storage?

**Answer:** It stores bytes by key in a plain dict — same `StorageProvider` interface (`upload`, `download`, `delete`, `exists`, `list_files`) but no filesystem/network. Tests run instantly and don't touch `/app/storage`.
**Reference:** `tests/mocks/providers.py:187-229`.

### Q354. Why does `MockConfig` use a nested `_Gemini` class for `gemini.max_retries`?

**Answer:** The real config has `settings.gemini.max_retries` (nested). The mock mimics the *shape* — `mock_config.gemini.max_retries` resolves — so `LLMGateway._call_with_retry` reads `config.gemini.max_retries` transparently.
**Reference:** `test_llm_gateway.py:29-40`; used by `llm_gateway.py:415`.

### Q355. `MockRegistry.get_providers_by_type(LLMProvider)` returns `self._providers` — why a custom registry mock?

**Answer:** The gateway calls this method to find providers. The stub returns the configured list (e.g., `[MockLLMProvider()]`) — isolating the gateway from the real provider discovery/config.
**Reference:** `test_llm_gateway.py:16-26`.

### Q356. How does `is_feature_enabled("provider_fallback")` → `False` in MockConfig control the test?

**Answer:** It disables the fallback-provider branch so the test exercises only the primary path — deterministic behavior, no hidden fallback masking a mock failure.
**Reference:** `test_llm_gateway.py:39-40`.

### Q357. Why is `MockLLMProvider.call_count` a `@property`?

**Answer:** It exposes read-only access to `_call_count` — tests assert `provider.call_count == N` without mutating it. Property keeps it a computed view over private state.
**Reference:** `tests/mocks/providers.py:77-79`.

### Q358. `MockLLMProvider.stream` yields words — why implement streaming in the mock?

**Answer:** The gateway's `stream` path iterates chunks. The mock's async generator satisfies the `AsyncIterator[str]` contract so `async for` tests the streaming aggregation logic.
**Reference:** `tests/mocks/providers.py:61-63`.

### Q359. Why does `MockImageProvider` return `f"mock_image_{w}x{h}".encode()` bytes?

**Answer:** The `ImageProvider` interface returns `bytes` (image data). The mock returns deterministic bytes matching the contract — downstream code can process "bytes" without a real image API.
**Reference:** `tests/mocks/providers.py:97-101`.

### Q360. `unittest.mock` is available but the project uses hand-written mocks — when is `Mock` better?

**Answer:** `unittest.mock.Mock`/`AsyncMock` are good for asserting call args or single method stubs. Hand-written fakes are better when the collaborator needs *state* (call_count, response cycling, dict storage) — as here.
**Reference:** backend/tests/mocks/providers.py (hand-written fakes), backend/tests/unit/test_llm_gateway.py (MockRegistry).

### Q361. Why is `tests/mocks/` a shared package and not per-test-file mocks?

**Answer:** Reusability — `MockLLMProvider` is used by gateway tests, agent tests, flow tests. Centralizing avoids 50 copies and keeps the fake's contract aligned with the real interface.
**Reference:** `tests/mocks/providers.py` (imported by `test_llm_gateway.py:13`).

### Q362. `factories.py` vs `mocks/providers.py` — what's the difference between a factory and a mock?

**Answer:** A factory builds real domain objects for tests (`Project(...)`). A mock is a fake implementation of a service interface. Factories make data; mocks replace collaborators.
**Reference:** `tests/factories.py` vs `tests/mocks/providers.py`.

### Q363. `test_llm_gateway` doesn't use `pytest-mock`/`mocker.patch` — why is that fine?

**Answer:** Because the gateway takes dependencies by constructor — no need to patch module globals. Injection is cleaner than monkeypatching `src.ai.providers.gemini.GeminiProvider`.
**Reference:** `test_llm_gateway.py:58-60`.

### Q364. `MockStorageProvider.get_url` returns `f"mock://{key}"` — why a fake URI?

**Answer:** Callers store the returned URI in asset records. The `mock://` scheme signals "this is test data" while satisfying the `-> str` contract — distinguishable from `local://`/`s3://`.
**Reference:** `tests/mocks/providers.py:221-222`.

### Q365. `test_db` is a *real* SQLite DB, not a mock — why not mock repositories too?

**Answer:** Repository tests need real SQL behavior (constraints, queries) — an in-memory SQLite exercises the ORM layer truthfully. Mocking the DB would only test the mocks.
**Reference:** `conftest.py:35-46`.

### Q366. `MockConfig._Gemini.max_retries = 2` — why set retries to 2 specifically?

**Answer:** It controls the retry loop bound (`range(1, retries+1)`). `2` means one failure + one retry — a deterministic, small number for asserting retry-count logic.
**Reference:** `test_llm_gateway.py:35`; `llm_gateway.py:415, 418`.

### Q367. Why does `MockLLMProvider` implement `initialize`/`shutdown`/`health_check` even though tests may not call them?

**Answer:** They're `@abstractmethod` on `LLMProvider` — the class can't instantiate without them. Implementing them (even trivially) satisfies the ABC contract.
**Reference:** `core/interfaces.py:70-158`; `tests/mocks/providers.py:50, 71-75`.

### Q368. How does `Depends(get_llm_gateway)` enable swapping real→mock in integration tests?

**Answer:** FastAPI's `dependency_overrides` can replace `get_llm_gateway` with a function returning a mock — routes then use the mock without touching production wiring.
**Reference:** `dependencies.py:51-53` (the hook point).

### Q369. `MockLLMProvider(json_responses=[{"result": "test"}])` — why a separate JSON response channel?

**Answer:** `generate_json` expects `dict`, `generate` expects `str`. Separate lists let a test script different text vs JSON responses, matching the two method contracts.
**Reference:** `tests/mocks/providers.py:35, 57-59`.

### Q370. `test_llm_gateway` class `TestLLMGateway` groups tests — why a class?

**Answer:** Classes namespace related tests (`TestLLMGateway.test_generate`, `test_generate_json`) and share fixtures — organizational, not behavioral. pytest collects methods regardless.
**Reference:** `test_llm_gateway.py:65-80`.

### Q371. `MockVoiceProvider.generate_speech` returns `f"mock_audio_{len(text)}chars".encode()` — why encode?

**Answer:** The interface returns `bytes` (audio data). `str.encode()` produces bytes matching the contract — a deterministic stand-in for real TTS audio.
**Reference:** `tests/mocks/providers.py:167-171`.

### Q372. Why does `MockLLMProvider` track `_initialized` flag?

**Answer:** To mirror the real provider's lifecycle (`initialize()`/`shutdown()` set it). Tests can assert the gateway initialized the provider — matching the `_ensure_initialized` pattern in real providers.
**Reference:** `tests/mocks/providers.py:43, 50-51, 74-75`.

### Q373. `MockLLMProvider` `health_check` returns `HealthStatus(healthy=True, ...)` — why return the real DTO?

**Answer:** `HealthStatus` is the frozen dataclass the interface returns — the mock returns a real instance so downstream code (which reads `.healthy`, `.latency_ms`) works identically.
**Reference:** `tests/mocks/providers.py:71-72`; `core/interfaces.py:57`.

### Q374. What does the `provider_name` property returning `AIProvider.GEMINI` prove about mocking?

**Answer:** The mock *impersonates* the Gemini provider's identity — `provider_name.value` = `"gemini"` — so gateway result `provider` field asserts correctly. Mocks can fake identity, not just behavior.
**Reference:** `tests/mocks/providers.py:46-48`; `test_llm_gateway.py:71`.

### Q375. Why is `MockStorageProvider.shutdown` clearing `_data` important?

**Answer:** Tests may reuse the mock across cases; `shutdown()` clearing `_data` resets state — preventing test pollution where a prior upload leaks into the next test.
**Reference:** `tests/mocks/providers.py:227-229`.

---

## Section 16 — Logging and Debugging (Q376–Q400)

### Diagram: the structured logging pipeline

```text
your code:  logger.info("agent_started", agent="research", project_id=uuid)
                    │
        get_logger(__name__)  → structlog BoundLogger (named per module)
                    │
   shared_processors (core/logging.py):
      contextvars.merge_contextvars ─► correlation ids from async context
      add_logger_name / add_log_level
      TimeStamper(iso)
      _add_app_context  ─► injects app_name, env from settings
      StackInfoRenderer / format_exc_info / UnicodeDecoder
                    │
        ┌───────────┴────────────┐
   dev: ConsoleRenderer    prod: JSONRenderer
   (colored, readable)     (one-line JSON for Datadog/Loki)
```

### Q376. Why `structlog` instead of stdlib `logging`?

**Answer:** structlog produces *structured* logs — `logger.info("event", key=value)` → JSON `{"event":..., "key":...}` — machine-parseable for aggregation. Stdlib `logging` emits unstructured text lines.
**Reference:** `core/logging.py` — whole file uses `structlog`.

### Q377. `get_logger(__name__)` per module — why pass `__name__`?

**Answer:** It names the logger after the module (`src.ai.gateway.llm_gateway`). Logs are attributable to source files, and you can filter/level per module. `__name__` is the idiomatic name.
**Reference:** `core/logging.py:84-91`; call sites pass `__name__`.

### Q378. `configure_logging()` chooses `ConsoleRenderer` vs `JSONRenderer` by `is_development` — why?

**Answer:** Humans read colored console logs in dev; production log aggregators (Datadog, Loki) need one-JSON-per-line. Environment-driven renderer = same code, different output format.
**Reference:** `core/logging.py:56-61`.

### Q379. `structlog.contextvars.merge_contextvars` — what does it add to logs?

**Answer:** It merges contextvars-bound values (like `correlation_id` set by `CorrelationIdMiddleware`) into every log — so all logs in a request/task carry the trace ID automatically.
**Reference:** `core/logging.py:46`; `presentation/middleware/correlation.py`.

### Q380. `_add_app_context` processor injects `app`/`env` — why stamp every log?

**Answer:** Multi-service/multi-env logs are aggregated centrally; `app="ai-video-studio"`, `env="production"` let you filter and attribute logs across deployments.
**Reference:** `core/logging.py:27-32, 50`.

### Q381. `logger.info("workflow_failed", project_id=..., workflow_id=..., error=str(exc))` — why keyword args?

**Answer:** structlog turns kwargs into JSON fields — queryable (`error:"No LLM provider"`). Better than f-strings (`f"failed {exc}"`) which bake values into unstructured text.
**Reference:** `workflow_tasks.py:680-686` and throughout.

### Q382. `logging.getLogger("uvicorn.access").setLevel(WARNING)` — why quiet a specific logger?

**Answer:** Uvicorn's access log is noisy (one line per request). Raising it to WARNING removes per-request noise while keeping warnings/errors — targeted log-level control.
**Reference:** `core/logging.py:80-81`.

### Q383. `_attach_project_log_handler(project_id, workflow_id)` in `workflow_tasks` — what is it?

**Answer:** A per-workflow handler that routes logs for that run into a project-specific destination (file/DB) — so each workflow's logs are isolated and downloadable.
**Reference:** `workflow_tasks.py:548` (attach) and `finally` detach.

### Q384. Why log `workflow_running_step` with `step=current_step` before each step?

**Answer:** Observability into the step state machine — you can trace "RESEARCH → SCRIPTING → ..." transitions in logs and correlate with timing/cost per step.
**Reference:** `workflow_tasks.py:643-648`.

### Q385. `self._logger.error("service_shutdown_error", service=attr_name, error=str(exc))` — why structured error in shutdown?

**Answer:** If a service's `shutdown` fails, you want *which* service and *what* error in logs — structured fields make postmortems fast without grepping stack traces.
**Reference:** `application/di/container.py:131-136`.

### Q386. `logger.info("container_initialized")` vs `warning("container_already_initialized")` — why different levels?

**Answer:** `info` for normal lifecycle events; `warning` for "initialize called twice" (recoverable but noteworthy). Level communicates severity to operators.
**Reference:** `container.py:89-92, 110-111`.

### Q387. `stack_info`/`format_exc_info` processors — when are they added?

**Answer:** `format_exc_info` renders exception tracebacks into the log when `exc_info` is passed; `StackInfoRenderer` adds call-stack info on demand — richer debugging context.
**Reference:** `core/logging.py:51-52`.

### Q388. `llm_gateway` logs `llm_retry` with `attempt`, `max_retries`, `backoff_seconds` — why structured retry logs?

**Answer:** Retry loops can flood logs; structured fields let you count retries per provider/query and detect provider instability without parsing text.
**Reference:** `llm_gateway.py:425-431`.

### Q389. Why does the project log `local_storage_initialized` with `base_path`?

**Answer:** Confirming where files land is a common debug question — logging the resolved path prevents "where did my files go" mystery and catches config errors (e.g., wrong `STORAGE_LOCAL_PATH`).
**Reference:** `local.py:41-44`.

### Q390. `structlog.make_filtering_bound_logger(log_level)` — what does it do?

**Answer:** It bakes the level threshold into the logger wrapper — `logger.debug` calls below the level are dropped early (cheap filtering at the logger level).
**Reference:** `core/logging.py:65`.

### Q391. `logging.basicConfig(force=True)` in `configure_logging` — why `force`?

**Answer:** `force=True` removes existing handlers so your structlog config wins — prevents double-logging when something else (uvicorn/sqlalchemy) already configured stdlib logging.
**Reference:** `core/logging.py:73-78`.

### Q392. `logger.error` in `workflow_state_save_failed` returns `""` after logging — why log *and* soft-fail?

**Answer:** The log preserves evidence of the failure for debugging/alerting; returning `""` lets the workflow continue. Observability without crashing — the log is the safety net.
**Reference:** `workflow_tasks.py:511-513`.

### Q393. `CorrelationIdMiddleware` + `merge_contextvars` — how do they produce request-scoped log IDs?

**Answer:** Middleware binds a `correlation_id` contextvar per request; `merge_contextvars` injects it into every log emitted in that async context — automatic trace correlation.
**Reference:** `presentation/middleware/correlation.py`; `core/logging.py:46`.

### Q394. `logger.info("workflow_finished", total_cost_usd=..., total_tokens=...)` — why log totals at completion?

**Answer:** Cost/token totals are business metrics — logging them at completion gives an audit trail and lets you aggregate cost per workflow without DB queries.
**Reference:** `workflow_tasks.py:600-606`.

### Q395. `time.sleep` vs `asyncio.sleep` and logging timing — how do they relate to debugging?

**Answer:** Structured logs with `TimeStamper` show when each step ran; combining with `workflow_state.node_history` timing fields (`execution_time_ms`) lets you correlate log timestamps to step durations.
**Reference:** `core/logging.py:49` (`TimeStamper`); `workflow/state.py:297`.

### Q396. `hasattr(service, "shutdown")` in container shutdown — how does logging help debug missing shutdown?

**Answer:** If a service lacks `shutdown`, it's skipped silently — but if shutdown errors, `service_shutdown_error` logs the name. Logging *around* the dynamic `hasattr`/call makes the "skipped vs failed" distinction visible.
**Reference:** `container.py:128-136`.

### Q397. Why is `get_logger(__name__)` stored as `self._logger` rather than called per-method?

**Answer:** Creating a bound logger is cheap but `self._logger` avoids repeated calls and keeps a consistent logger reference for the instance's lifetime — a minor efficiency/cleanliness choice.
**Reference:** `local.py:24`, `container.py:60`, `llm_gateway.py:68`.

### Q398. `test_correlation.py` — what does it verify about logging/tracing?

**Answer:** That correlation IDs propagate through requests into logs — the `CorrelationIdMiddleware` + contextvars + structlog pipeline produces attributable, traceable logs.
**Reference:** `tests/unit/test_correlation.py`.

### Q399. Why does `main.py` log `application_starting` with `app`, `env`, `port`?

**Answer:** Startup logs confirm the running config — seeing `env=production, port=8000` immediately surfaces "am I running the right config" and catches env-mismatch bugs.
**Reference:** `main.py:44-49`.

### Q400. `logger.info("container_shutdown_complete")` after the loop — why confirm completion?

**Answer:** Shutdown is invisible success — logging it closes the loop in observability ("started → initialized → shutdown complete"), so a missing log signals a hang or crash during teardown.
**Reference:** `container.py:140`.

---

# Cross-Cutting Mastery Checklist

After studying, verify you can explain each **with a file reference**:

- [ ] Why `execute_workflow_task` wraps `asyncio.run` (`workflow_tasks.py:516-519`)
- [ ] How `@celery_app.task` decorates a function into a queueable Task
- [ ] Why `lru_cache` on `get_settings()` and its test cache risk
- [ ] The `@asynccontextmanager` lifespan startup/shutdown split (`main.py:37-109`)
- [ ] How `UnitOfWork.__aenter__/__aexit__` guarantee session cleanup + rollback (`unit_of_work.py:62-75`)
- [ ] The `AppError` hierarchy mapping `code`/`status_code` to HTTP (`core/exceptions.py`)
- [ ] `default_factory=list` / `uuid4` / `frozenset` mutable-default fixes (`state.py`, `retry_policy.py`)
- [ ] When the project chooses `@dataclass` vs `BaseModel` vs plain class (`interfaces.py` vs `state.py` vs `project.py`)
- [ ] `from __future__ import annotations`, `AsyncIterator`, `Generic`, `TypeVar`, `|` unions
- [ ] How `ServiceContainer` + `app.state` + `Depends` implement DI (`container.py`, `dependencies.py`, `main.py`)
- [ ] `Path` file I/O and `httpx.AsyncClient` context-managed network I/O (`local.py`, `stock.py`)
- [ ] `asyncio.to_thread`, `create_subprocess_exec`, `Semaphore`, `Lock`, `gather`, `wait_for` — and when each is used
- [ ] Why `asyncio.run` is per-Celery-task and engines are task-local (`workflow_tasks.py:519, 537`)
- [ ] Shared mutable `WorkflowState` as the LangGraph state pattern (`state.py`)
- [ ] `pytest` fixtures with `yield` teardown and `pytest.mark.asyncio` (`conftest.py`)
- [ ] Hand-written fakes (`MockLLMProvider`) vs `unittest.mock`, and constructor DI in tests (`test_llm_gateway.py`)
- [ ] `structlog` pipeline: contextvars → processors → ConsoleRenderer/JSONRenderer (`core/logging.py`)

## Suggested Deep-Dive Order

1. **Week 1:** Sections 1–5 (functions→exceptions) — read `config.py`, `main.py`, `unit_of_work.py`, `exceptions.py`
2. **Week 2:** Sections 6–8 (types→modules) — read `interfaces.py`, `state.py`, `pyproject.toml`, lazy imports
3. **Week 3:** Sections 9–12 (DI→asyncio) — read `container.py`, `dependencies.py`, `concurrency.py`, `llm_gateway.py`
4. **Week 4:** Sections 13–16 (memory→logging) — read `state.py` mutability, `conftest.py`, `mocks/providers.py`, `logging.py`

Each week: open the referenced file, trace the flow, then answer the questions aloud before reading the answer.





# Task Scheduler & Job Manager

Abstract, reusable base class package for scheduling tasks and managing background jobs. Provides a unified interface so that concrete implementations only need to define **what** a job does — scheduling, execution, retries, persistence, logging, and notifications are handled by the framework.

## Why This Package

Building a job scheduler from scratch means re-implementing the same patterns every time: retry logic, lifecycle management, persistence, concurrency. This package extracts all of that into an abstract foundation:

- **Write less code** — a concrete job is ~10 lines, not 100.
- **Swap strategies** — change from cron to interval by swapping one trigger. Change from threads to processes by swapping one executor.
- **Optional integrations** — plug in caching, structured logging, or notifications without coupling to them.

## Quick Start

```python
from job_manager import (
    BackgroundScheduler, MemoryJobStore, ThreadPoolExecutor,
    BaseJob, IntervalTrigger, JobContext,
)

class MyJob(BaseJob):
    def execute(self, context: JobContext):
        print(f"Running {context.job_name}")
        return "done"

store = MemoryJobStore()
executor = ThreadPoolExecutor(max_workers=4)
scheduler = BackgroundScheduler(store, executor)
scheduler.add_job(MyJob(name="hello"), IntervalTrigger(seconds=10))
scheduler.start()
```

## Core Components

| Component | Base Class | Concrete Implementations |
|-----------|-----------|------------------------|
| **Jobs** | `BaseJob` | Subclass and implement `execute(context)` |
| **Triggers** | `BaseTrigger` | `CronTrigger`, `IntervalTrigger`, `DateTrigger`, `ImmediateTrigger`, `DependencyTrigger`, `EventTrigger` |
| **Executors** | `BaseExecutor` | `ThreadPoolExecutor`, `ProcessPoolExecutor`, `AsyncExecutor` |
| **Stores** | `BaseJobStore` | `MemoryJobStore`, `DatabaseJobStore`, `CachedJobStore` |
| **Schedulers** | `BaseScheduler` | `BackgroundScheduler`, `AsyncScheduler` |
| **Listeners** | `JobListener` | `CallbackListener`, `NotificationListener` |

## Triggers

```python
from job_manager import (
    CronTrigger, IntervalTrigger, DateTrigger,
    ImmediateTrigger, DependencyTrigger, EventTrigger,
)

# Cron: 9 AM on weekdays
scheduler.add_job(job, CronTrigger("0 9 * * MON-FRI"))

# Every 30 seconds
scheduler.add_job(job, IntervalTrigger(seconds=30))

# Once at a specific time
from datetime import datetime, timezone
scheduler.add_job(job, DateTrigger(datetime(2026, 12, 31, tzinfo=timezone.utc)))

# Immediately
scheduler.add_job(job, ImmediateTrigger())

# DAG: run after jobs "a" and "b" succeed
dep = DependencyTrigger(upstream_job_ids={"a", "b"}, store=store)
scheduler.add_job(job, dep, job_id="c")

# Event-driven: fire on external signal
trigger = EventTrigger("file_uploaded", max_fires=10)
scheduler.add_job(job, trigger)
trigger.fire(payload={"path": "/data/file.csv"})  # signal the event
```

## Retry Policy

```python
from job_manager import RetryPolicy, BackoffType

policy = RetryPolicy(
    max_retries=5,
    backoff_type=BackoffType.EXPONENTIAL_JITTER,
    base_delay=1.0,
    max_delay=300.0,
    retry_on=(ConnectionError, TimeoutError),
)

scheduler.add_job(
    MyJob(name="flaky", retry_policy=policy),
    IntervalTrigger(minutes=5),
)
```

## Job Lifecycle Events

```python
from job_manager import CallbackListener, EventType

def on_failure(event):
    print(f"Job {event.job_name} failed: {event.error_message}")

scheduler.add_listener(
    CallbackListener(on_failure, event_types={EventType.JOB_FAILED})
)
```

Available events: `JOB_SUBMITTED`, `JOB_QUEUED`, `JOB_STARTED`, `JOB_SUCCEEDED`, `JOB_FAILED`, `JOB_RETRYING`, `JOB_CANCELLED`, `JOB_PAUSED`, `JOB_RESUMED`, `JOB_SKIPPED`, `JOB_TIMEOUT`, `SCHEDULER_STARTED`, `SCHEDULER_STOPPED`.

## Persistent Storage

```python
from job_manager import DatabaseJobStore

# Using DB_Package sibling
store = DatabaseJobStore.from_config(
    db_type="sqlite",
    connection_details={"database": "jobs.db"},
)
scheduler = BackgroundScheduler(store, executor)
```

## Optional Integrations

All integrations are optional — they degrade gracefully if the sibling package is not installed.

### Structured Logging (Logger_Package)

```python
from job_manager import LoggingMixin, BackgroundScheduler, setup_job_logging

setup_job_logging()

class LoggedScheduler(LoggingMixin, BackgroundScheduler):
    pass

scheduler = LoggedScheduler(store, executor)
# All lifecycle events are now logged with job_id, scheduler_id context
```

### Read-Through Caching (Cache_manager)

```python
from cache_manager import get_cache
from job_manager import CachedJobStore, MemoryJobStore

inner = MemoryJobStore()
cache = get_cache("memory", max_size=500)
store = CachedJobStore(inner, cache, namespace="jobs", ttl=60)
```

### Notifications (Notification_manager)

```python
from job_manager import NotificationListener, EventType

listener = NotificationListener(
    manager=notification_manager_instance,
    recipient_id="ops-team",
    channel="slack",
    event_types={EventType.JOB_FAILED, EventType.JOB_TIMEOUT},
)
scheduler.add_listener(listener)
```

## Async Support

```python
import asyncio
from job_manager import AsyncScheduler, AsyncExecutor, MemoryJobStore

async def main():
    store = MemoryJobStore()
    executor = AsyncExecutor(max_concurrent=50)
    scheduler = AsyncScheduler(store, executor)
    scheduler.add_job(my_job, IntervalTrigger(seconds=10))
    await scheduler.start_async()
    # ...
    await scheduler.shutdown_async()

asyncio.run(main())
```

## Project Structure

```
job_manager/
├── __init__.py           # Public API (42 exports)
├── config.py             # SchedulerConfig
├── enums.py              # JobState, Priority, BackoffType
├── exceptions.py         # Domain exceptions
├── models.py             # RetryPolicy, JobResult, JobContext, JobDescriptor
├── jobs/                 # BaseJob ABC
├── triggers/             # BaseTrigger + 6 concrete triggers
├── executors/            # BaseExecutor + 3 concrete executors
├── stores/               # BaseJobStore + 3 concrete stores
├── schedulers/           # BaseScheduler + 2 concrete schedulers
├── events/               # JobEvent, JobListener, CallbackListener
└── integrations/         # Logger, Cache, Notification integrations
```

## Sibling Package Dependencies

| Package | Required? | Used For |
|---------|-----------|----------|
| `error-exception-handler` | Optional | Domain exceptions extend `BaseAppException` |
| `db-accessor` | Optional | `DatabaseJobStore` persistence |
| `logger-pkg` | Optional | Structured logging via `LoggingMixin` |
| `cache-manager` | Optional | Read-through caching via `CachedJobStore` |
| `notification-manager` | Optional | Alerts via `NotificationListener` |

All integrations include graceful fallbacks — the core package works with zero external dependencies.

## Roadmap — Future Enhancements

The following enhancements are planned to bring the package closer to production-grade. See `plan.md` section 8 for detailed design notes on each item.

### Distributed Scheduling & Multi-Instance Coordination
Enable multiple scheduler instances to run simultaneously without double-executing jobs. Requires a distributed locking backend (Redis, PostgreSQL advisory locks) so only one instance claims each due job.

### Job Prioritization Queue with Preemption
Replace the current flat priority sort with a heap-backed priority queue. Optionally preempt running low-priority jobs when a critical job arrives, freeing up executor capacity.

### Job Result Storage & History
Persist full execution history (return values, errors, durations, attempt counts) in a dedicated result backend. Enables auditing, debugging, and analytics queries like "show me all failures for job X in the last 24 hours".

### REST / CLI Management Interface
Expose the scheduler's public API over HTTP (FastAPI/Flask) or as a CLI tool, so operators can inspect, pause, resume, and cancel jobs at runtime without code changes or restarts.

### Metrics & Observability Dashboard
Export numeric metrics (throughput, duration histograms, failure rates, queue depth) via Prometheus or OpenTelemetry. Enables SLA alerting and capacity planning.

### Job Middleware / Interceptors
A composable middleware chain around `execute()` for cross-cutting concerns — timing, validation, rate limiting, auditing — without modifying job code. Mirrors the `MiddlewareChain` pattern from `API_Base_cl`.

### Cron Expression Builder & Validation
A fluent builder API (`CronBuilder().every_weekday().at(hour=9).build()`) and a plain-English explainer (`"Every weekday at 9:00 AM UTC"`) to reduce cron string errors.

### Dead Letter Queue (DLQ)
Capture permanently failed jobs (max retries exceeded) with full error context. Operators can inspect, fix, and manually re-enqueue them instead of losing failed work silently.

### Job Versioning & Rolling Deploys
Tag job classes with a version so that deployments can drain old-version jobs before activating new ones, avoiding mid-flight logic changes during rolling updates.

### Rate Limiting per Job Type
Throttle job execution per type to respect external service rate limits (API calls, email sending). Uses a token-bucket or sliding-window algorithm to queue excess jobs until capacity is available.

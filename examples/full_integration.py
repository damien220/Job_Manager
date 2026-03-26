"""Full integration example — all sibling packages wired together.

Demonstrates:
    - LoggingMixin for structured logging
    - CachedJobStore for read-through caching
    - NotificationListener for alerts on failures
    - EventTrigger for event-driven jobs
    - Retry with exponential backoff

Requires optional sibling packages:
    pip install logger_pkg cache_manager notification_manager
If any are missing the example still runs (features degrade gracefully).
"""

import time

from job_manager import (
    BackgroundScheduler,
    BaseJob,
    CachedJobStore,
    CallbackListener,
    EventTrigger,
    EventType,
    IntervalTrigger,
    JobContext,
    LoggingMixin,
    MemoryJobStore,
    NotificationListener,
    RetryPolicy,
    BackoffType,
    ThreadPoolExecutor,
    setup_job_logging,
)


# --- Custom scheduler with logging -------------------------------------------

class LoggedScheduler(LoggingMixin, BackgroundScheduler):
    """BackgroundScheduler with built-in structured logging."""
    pass


# --- Jobs ---------------------------------------------------------------------

class HealthCheckJob(BaseJob):
    """Periodic health check."""

    def execute(self, context: JobContext):
        print(f"  [health-check] System OK at attempt {context.attempt}")
        return {"healthy": True}


class ProcessFileJob(BaseJob):
    """Processes a file uploaded via event trigger."""

    _call_count = 0

    def execute(self, context: JobContext):
        ProcessFileJob._call_count += 1
        path = context.parameters.get("path", "unknown")
        print(f"  [process-file] Processing: {path}")
        # Simulate occasional failure for retry demo
        if ProcessFileJob._call_count == 1:
            raise RuntimeError(f"Transient error processing {path}")
        return {"processed": path}


# --- Main --------------------------------------------------------------------

def main():
    # 1. Setup logging
    setup_job_logging()

    # 2. Build store with caching layer
    inner_store = MemoryJobStore()
    try:
        from cache_manager import get_cache
        cache = get_cache("memory", max_size=200)
        store = CachedJobStore(inner_store, cache, namespace="jobs", ttl=60)
        print("Cache: enabled (cache_manager found)")
    except ImportError:
        store = CachedJobStore(inner_store)  # pass-through, no caching
        print("Cache: disabled (cache_manager not installed)")

    # 3. Build executor and scheduler
    executor = ThreadPoolExecutor(max_workers=4)
    scheduler = LoggedScheduler(store, executor)

    # 4. Add notification listener (no-op if notification_manager missing)
    notif_listener = NotificationListener(
        manager=None,  # Replace with a real NotificationManager instance
        event_types={EventType.JOB_FAILED, EventType.JOB_TIMEOUT},
    )
    scheduler.add_listener(notif_listener)

    # 5. Add a console event listener
    scheduler.add_listener(
        CallbackListener(
            lambda e: print(f"  EVENT: {e.event_type.value} | {e.job_name} | attempt={e.attempt}"),
        )
    )

    # 6. Schedule jobs
    # Periodic health check every 3 seconds
    scheduler.add_job(
        HealthCheckJob(name="health-check"),
        IntervalTrigger(seconds=3),
    )

    # Event-driven file processor with retry
    file_trigger = EventTrigger("file_uploaded", max_fires=3)
    scheduler.add_job(
        ProcessFileJob(
            name="file-processor",
            retry_policy=RetryPolicy(
                max_retries=3,
                backoff_type=BackoffType.EXPONENTIAL,
                base_delay=0.5,
            ),
        ),
        file_trigger,
    )

    # 7. Start
    print("\nStarting scheduler...")
    scheduler.start(install_signal_handlers=False)
    time.sleep(1)

    # 8. Simulate file upload events
    print("\nSimulating file upload...")
    file_trigger.fire(payload={"path": "/data/report.csv"})
    time.sleep(3)

    print("\nSimulating another file upload...")
    file_trigger.fire(payload={"path": "/data/metrics.json"})
    time.sleep(3)

    # 9. Shutdown
    print("\nShutting down...")
    scheduler.shutdown()
    print("Done.")


if __name__ == "__main__":
    main()

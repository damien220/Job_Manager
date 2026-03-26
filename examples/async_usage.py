"""Async usage — asyncio scheduler with async jobs."""

import asyncio

from job_manager import (
    AsyncExecutor,
    AsyncScheduler,
    BaseJob,
    IntervalTrigger,
    ImmediateTrigger,
    JobContext,
    MemoryJobStore,
)


class AsyncFetchJob(BaseJob):
    """Simulates an async I/O-bound task."""

    def execute(self, context: JobContext):
        # In a real app this would be an async HTTP call, DB query, etc.
        print(f"[{context.job_name}] Fetching data... (attempt {context.attempt})")
        return {"status": "fetched"}


async def main():
    store = MemoryJobStore()
    executor = AsyncExecutor(max_concurrent=10)
    scheduler = AsyncScheduler(store, executor)

    scheduler.add_job(AsyncFetchJob(name="data-fetcher"), IntervalTrigger(seconds=3))
    scheduler.add_job(AsyncFetchJob(name="one-shot"), ImmediateTrigger())

    print("Starting async scheduler... (Ctrl+C to stop)")
    await scheduler.start_async()

    try:
        while True:
            await asyncio.sleep(1)
    except (KeyboardInterrupt, asyncio.CancelledError):
        pass
    finally:
        await scheduler.shutdown_async()
        print("Done.")


if __name__ == "__main__":
    asyncio.run(main())

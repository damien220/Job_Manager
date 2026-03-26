"""Basic usage — threaded scheduler with interval and one-shot jobs."""

import time

from job_manager import (
    BackgroundScheduler,
    BaseJob,
    IntervalTrigger,
    ImmediateTrigger,
    JobContext,
    MemoryJobStore,
    ThreadPoolExecutor,
)


class GreetJob(BaseJob):
    """Prints a greeting every time it runs."""

    def execute(self, context: JobContext):
        print(f"[{context.job_name}] Hello! (attempt {context.attempt})")
        return "greeted"


class OneTimeSetup(BaseJob):
    """Runs once at startup."""

    def execute(self, context: JobContext):
        print(f"[{context.job_name}] One-time setup complete.")
        return "setup done"


def main():
    store = MemoryJobStore()
    executor = ThreadPoolExecutor(max_workers=4)
    scheduler = BackgroundScheduler(store, executor)

    # Run once immediately
    scheduler.add_job(OneTimeSetup(name="init"), ImmediateTrigger())

    # Run every 5 seconds
    scheduler.add_job(GreetJob(name="greeter"), IntervalTrigger(seconds=5))

    print("Starting scheduler... (Ctrl+C to stop)")
    scheduler.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nShutting down...")
        scheduler.shutdown()
        print("Done.")


if __name__ == "__main__":
    main()

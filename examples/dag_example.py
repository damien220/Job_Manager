"""DAG example — job C depends on A and B completing first."""

import time

from job_manager import (
    BackgroundScheduler,
    BaseJob,
    DependencyTrigger,
    ImmediateTrigger,
    JobContext,
    MemoryJobStore,
    ThreadPoolExecutor,
    CallbackListener,
    EventType,
)


class StepJob(BaseJob):
    """A simple job that announces its execution."""

    def execute(self, context: JobContext):
        print(f"  [{context.job_name}] Running...")
        time.sleep(0.5)  # simulate work
        print(f"  [{context.job_name}] Done.")
        return f"{context.job_name} complete"


def main():
    store = MemoryJobStore()
    executor = ThreadPoolExecutor(max_workers=4)
    scheduler = BackgroundScheduler(store, executor)

    # Log events
    scheduler.add_listener(
        CallbackListener(
            lambda e: print(f"  EVENT: {e.event_type.value} -> {e.job_name}"),
            event_types={EventType.JOB_SUCCEEDED, EventType.JOB_FAILED},
        )
    )

    # Step A and B run immediately (independent)
    scheduler.add_job(StepJob(name="Step-A"), ImmediateTrigger(), job_id="a")
    scheduler.add_job(StepJob(name="Step-B"), ImmediateTrigger(), job_id="b")

    # Step C depends on A and B
    DependencyTrigger.validate_dag({"c": {"a", "b"}})
    dep_trigger = DependencyTrigger(upstream_job_ids={"a", "b"}, store=store)
    scheduler.add_job(StepJob(name="Step-C"), dep_trigger, job_id="c")

    print("DAG: A, B -> C")
    print("Starting scheduler...")
    scheduler.start(install_signal_handlers=False)

    time.sleep(5)
    scheduler.shutdown()

    # Verify
    for jid in ("a", "b", "c"):
        desc = store.get(jid)
        print(f"  {desc.name}: {desc.state.value}")

    print("Done.")


if __name__ == "__main__":
    main()

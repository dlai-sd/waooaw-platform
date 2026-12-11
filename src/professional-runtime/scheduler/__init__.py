# Implements: architecture/reference/components/dma-group-k-scheduler-build-pack.md §8 (WC216-R028)
# Constitutional basis: C-023, C-059, C-063, ADR-015
"""The scheduler: slot planning, the booking record and the settings they read. Temporal wiring lives in workflows/."""

# The one task queue of the scheduler's own Worker (platform architect request 1, item 1.1). It sits beside the
# conversation task queue and is created by the first poll, so nothing is provisioned for it.
SCHEDULER_TASK_QUEUE = "scheduler-queue"
# A scheduled workflow lives at most the planner horizon plus one day of margin (platform architect item 1.6).
SCHEDULE_HORIZON_DAYS = 14
SCHEDULE_RUN_TIMEOUT_DAYS = SCHEDULE_HORIZON_DAYS + 1

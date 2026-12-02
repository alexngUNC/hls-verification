# Controlled final-load reconciliation

**Paused after attempt 1.** See the [current checkpoint and exact resume steps](RECONCILIATION-WIP.md).

- First six native controls finished: three fully qualified, three rejected by
  the experimental net-label checker. All six native physical/electrical checks
  are clean; rejected rows still need routed replay/power.
- [Preserved results and diagnosis](../published-results/reconciliation-attempt-1-2026-12-01/README.md).
- Schema-2 checker correction has 94 passing software tests; native qualification
  remains pending. It checks typed endpoint partitions and actual load attachments.
- The [fresh six-case plan](reconciliation-controls-v2-plan.json) is ready and not
  launched. Existing approval: low priority, one native EDA job at a time, at most
  four logical cores. No full cohort rerun or automatic density search is planned.
- No compiler/source/library changes or target-specific repairs. Match parent
  inputs and required loads, and keep starting-placement limitations explicit.

# Controlled final-load reconciliation

**Native execution stopped after a 2 December AFS startup stall.** See the [current checkpoint and exact resume steps](RECONCILIATION-WIP.md).

- First six native controls finished: three fully qualified, three rejected by
  the experimental net-label checker. All six native physical/electrical checks
  are clean; rejected rows still need routed replay/power.
- [Preserved results and diagnosis](../published-results/reconciliation-attempt-1-2026-12-01/README.md).
- Schema-2 checker correction has 94 passing software tests; full six-case
  qualification remains pending. It checks typed endpoint partitions and actual load attachments.
- Schema-2 pingpong routed replays pass in all three flows; bundled covered power
  also qualifies. Balsa DR named power timed out in an OS helper during slow AFS
  lookups; later jobs were held. See the [evidence and fresh-label retry](NATIVE-STARTUP-STALL-2026-12-02.md).
- The [retry plan](reconciliation-controls-v2-retry-plan.json) is ready and not
  launched. Existing approval: low priority, one native EDA job at a time, at most
  four logical cores. No full cohort rerun or automatic density search is planned.
- No compiler/source/library changes or target-specific repairs. Match parent
  inputs and required loads, and keep starting-placement limitations explicit.

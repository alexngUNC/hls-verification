# Pause and resume checkpoint — 1 December 2026

Historical snapshot. The [current investigation checkpoint](INVESTIGATION-CHECKPOINT.md) records the completed batch and subsequent work.

The user requested a token-usage pause. No new reconciliation experiment was
launched. The already-approved, finite reference batch continues cubic in the
background and exits after its prescribed workloads; it is not a retry service.

## Results at this checkpoint

- Runner: **27/33 rows completed all declared checks**, three routing rejections,
  three cubic rows pending. Dot product now passes all three flows, including full
  816-case typical/slow/fast replay and the explicit covered power workload.
- All quadratic variants pass: bundled 0.82624 mm² / 301.66201 µW; Balsa DR
  3.42536 / 1909.16572; FlaxC DR 0.89384 / 306.83407. Architectures differ.
- Rejections: Balsa DR ALU, Balsa DR GCD, FlaxC GCD. Each has one native MT1
  short. Structural checks pass; rejected layouts have no qualified routed/power
  comparison values. Do not reinterpret them as compiler functional failures.
- The independently curated [reference snapshot](../published-results/reference-v2-2026-12-01/README.md)
  is still **24 accepted / three rejected / six pending**. The three new dot rows
  await aggregate independent collection. Live status is newer than that snapshot.
- Cubic was still running in Balsa DR at the final host liveness check. Its final
  outcome is **unverified here**; read the status after resuming.
- These are finite checks with accepted negative-delay clamping and modeled
  power. Full timing-model/analog/bending and physical signoff are not claimed.

## Active original checkout

The primary `hls-verification` checkout remains on main with its physical helpers
unchanged. Read:

- `runs/reference-v2-20261201/status.json`, `RESULTS.md` and `results.csv`.
- `runs/reference-v2-20261201.driver.json` and `.driver.log`.
- `docs/reference-v2-plan.json` and [rollout protocol](REFERENCE-V2-ROLLOUT.md).

The detached driver's PID/start identity was confirmed alive on the **host**.
Sandbox process namespaces cannot establish host liveness. Only one native job
runs at once, at low priority, on at most four logical cores. The plan ends after
cubic and its named power workloads. No further experimental batch is queued.
Do not start a second driver while this one or its native lease is alive.

## Main findings recorded

- [Concise physical-differences summary](PHYSICAL-DIFFERENCES-SUMMARY.md): shared
  loop-buffer/load artifacts, source architecture and actual synthesis methods.
- [Completion comparison](COMPLETION-ACROSS-CIRCUITS.md): per-write-site versus
  shared-interface completion; Balsa tree comparator minterms versus FlaxC AIGs.
  The tree has 392 computational C3 minterms; FlaxC expression statistics report
  20 AIG AND nodes, with different indication assumptions.
- [Source artifact audit](SOURCE-ARTIFACT-AUDIT.md): IIR copied fields and retained
  unused accumulator storage; source normalization is still needed.
- [Routing failures and next experiments](REFERENCE-V2-FAILURES.md): GCD's first
  observed router DRC changes from zero to one after late load replacement/
  placement/routing. ALU already has a violation earlier. ECO-placement warnings
  also occur in accepted cases, so they alone do not prove a cause.
- The six-case saved-data load-reconciliation prototype exactly reproduces the
  current final desired load multisets. It is **not** a native routing repair.

## Separate experimental checkout

The sibling checkout `hls-verification-flow-control` is on branch
`reconcile-final-loads`, commit **2b71ce7**, pushed to GitHub. Its
`docs/RECONCILIATION-WIP.md` on that branch
records the implementation and missing validation. It reuses installed pinned
compilers through ignored local configuration; no build or installation ran.
Current reports are available locally; see [research snapshot and execution scope](RESEARCH-REPORT-SNAPSHOT.md).
No compiler checkout, including the teammate's async-hls, was modified.

The opt-in integration retains exact old load matches, removes surplus loads and
adds deficits. It adds final non-load graph and desired-load receipt checks.
**It has never run in Innovus/Xcelium.** Existing 59 public plus 18 common software
tests pass, but dedicated tests for the new native receipt/Tcl path remain to do.
The code is checkpointed as WIP, not merged into main. No PR was created.

## Resume in this order

1. Read the original runner status and verify host driver/native lease liveness.
   If still active, let its bounded approved queue finish. Do not overlap EDA.
   If it ended unexpectedly, investigate logs before the documented cached resume.
2. In the original checkout, independently collect the complete cohort before
   changing its frozen physical helpers. Use fresh output names:

   ```bash
   source scripts/_env.sh
   python3 flow/reference_collect.py docs/reference-v2-plan.json \
     runs/reference-v2-20261201 --output runs/reference-v2-final-new
   python3 flow/reference_publish.py runs/reference-v2-final-new \
     --output runs/reference-v2-publication-final-new
   taskset -c 0 ./scripts/plot-reference \
     runs/reference-v2-publication-final-new/results.json \
     --output runs/reference-v2-publication-final-new/figures
   ```

   Compare prior qualified values/hashes unchanged, preserve old collections and
   supplemental AND/tree/route/prototype evidence, then update the curated folder
   and index. Failed rows keep blank primary measurements; no compilation-only
   passes. The latest intermediate raw collection is checkpoint-09 (24 rows).
3. Continue the experimental branch separately. Add dedicated file-generation and
   receipt tests: missing/truncated/stale bindings, wrong loads, consumed outputs,
   changed non-load wiring/ports, native markers, reported counts and zero-addition
   behavior. Review Tcl commands and complete diff. Existing tests do not qualify
   native execution.
4. After that concrete preparation, ask before an **additional** physical batch,
   per the shared-server constraint. Suggested controls are GCD and pingpong in
   all three flows, same density/sources and explicit covered workloads. Use new
   IDs, one low-priority job, at most four cores. This extra batch is not queued.
5. Require unchanged pre-treatment graphs/exact final load multisets plus native
   geometry/electrical, full three-corner replay and covered power. If shorts
   persist, investigate native saved-database pin access/routing; do not apply
   hand-written net repairs or assume lower density is the cause.
6. Address the ALU's earlier short separately. Qualify a general policy before a
   uniform new reference sweep or merge. Source-normalized IIR/accumulator controls
   and arithmetic architecture controls follow; do not assign remaining gaps
   solely to the language/compiler.

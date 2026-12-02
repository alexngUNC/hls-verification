# Controlled native qualification of final load reconciliation

The candidate changes shared load placement, with no compiler, source, library,
minimum-capacitance rule, bundled delay margin or timing waiver change. Keep only
old unused-output loads that exactly match the current net/type/input required by
the freshly recomputed all-corner plan. Thus the desired final load multiset is
unchanged; retaining sites reduces avoidable deletion/reinsertion.

## Ready for a controlled test, not yet qualified

- 67 public-flow and 18 common software tests pass.
- Eight new synthetic-view tests cover full plan/receipt generation, stale exports,
  incomplete bindings/markers, wrong counts/inventory, functional wiring/ports,
  consumed outputs, wrong load types and zero additions.
- Tcl files are syntactically complete; legacy and zero-addition guards were
  exercised using ordinary Tcl. This does not validate Cadence DB APIs.
- The user approved these six controls on 1 December: up to four logical cores, one low-priority native job at a time. No new native experiment has run yet.

## Six-case plan

[Immutable-input plan](reconciliation-controls-plan.json): pingpong first, then
GCD, each in Balsa bundled, Balsa DR and FlaxC DR. Both use 50% utilization,
explicit feedback cuts, ungrouped placement, original presets and comparison-v2
activity. Pingpong uses two cores, GCD at most four; only one native EDA job,
low priority, existing independent watchdogs/shared cross-checkout locks.

The original bulk-rebuild parents remain immutable in the original checkout.
GCD's two DR parents have one native short; they have no qualified physical
comparison metrics. All three pingpong parents are qualified. Compare pre-
intervention sized pin/port graphs and exact desired final load multisets, not
merely total area. Retain failed attempts and any differing pre-treatment graph
as an explicit limitation rather than claiming a one-factor comparison.

For every new case require native electrical/DRC/connectivity, the final unchanged
non-load graph receipt, full typical/slow/fast functional replay, preserved real
SDF cut-input arcs, the explicit covered nominal workload and known load inputs.
No per-net manual repair, automatic density retry or relabeling of failure.

After explicit additional-batch approval, record it in the plan before launch:

```bash
./scripts/launch-reference-study docs/reconciliation-controls-plan.json \
  --output runs/reconciliation-controls-20261201
```

Check host driver/native lease liveness before launch. Never infer host liveness
from sandbox /proc. Do not edit frozen inputs while this experiment runs.

If reconciliation does not fix GCD, inspect native saved-database geometry and
routing at the reported markers. The Balsa ALU and cubic DR already had router
violations before reconstruction; this policy is not assumed to fix those.
FlaxC cubic's rejection is two dangling-wire warnings, not a reported open;
it needs its own general route-cleanup diagnosis, with no warning waiver.

Additional receipt regressions reject unexpected loads, incomplete planning
bindings, duplicate restored loads and repeated corner files. All native
qualification remains pending; no additional EDA job has been launched.

# Corrected-reference rejections and next investigation

The original failed directories are retained. A structural pass, completed export
or area report never overrides a native rejection. The corrected-reference
publication excludes area/power values for failed rows.

## Balsa dual-rail ALU: one MT1 short at 50%

- Structural Xcelium replay passed all 1,348 transactions.
- Innovus electrical checks passed at typical, slow and fast under the accepted
  negative-delay-clamping comparison policy. Connected min/max-capacitance and
  slew checks passed. The reported minimum-load entries belong to unused outputs;
  they are not connected-load failures.
- Connectivity check passed. Native geometry failed with exactly one MT1 metal
  short between two distinct signal nets. Both have dedicated minimum-load inputs
  attached; this observation does not identify the load policy as the cause.
- The native certificate reports `PRECHECK_FAIL` and `drc_passed: false`.
  Three-corner routed replay, activity and power were therefore not launched.
- Retained run: `runs/demos/reference-v2-alu8-20261201/alu8/balsa-dual-rail/`.
  Inspect `out/reports/drc_gen3.rpt`, `out/electrical.json` and
  `innovus-console.log`. Licensed/full reports stay in ignored runs.
- This establishes a physical routing rejection, not a demonstrated Balsa HLS
  functional bug. The underlying route/placement cause has not been isolated.
  No density retry, per-net ECO or violation waiver was applied.

## Balsa dual-rail GCD: one MT1 tie-net/storage-pin short at 50%

- Structural replay passed all 369 transactions. All three electrical-limit
  checks and connectivity passed under the accepted comparison assumptions.
- Native geometry reports one MT1 short between a tie-low net and a storage-cell
  pin. This differs from the ALU's wire-to-wire short; it is not evidence of one
  shared root cause yet.
- Retained run: `runs/demos/reference-v2-gcd8-20261201/gcd8/balsa-dual-rail/`.
  The evidence is in the same DRC/electrical report locations as above.
- No routed replay or power was run for the rejected row. No target repair or
  density retry was attempted. Pin access, tie insertion/routing and placement
  are candidates to investigate after the immutable queue finishes.

## FlaxC GCD: one MT1 signal-wire/cell-pin short at 50%

- Structural replay passed all 369 transactions. Native connectivity passed;
  the electrical/geometry certificate rejects the layout for DRC.
- The native DRC report identifies one MT1 short between a signal wire and a
  C-element feedback gate pin. It differs from the Balsa GCD tie-net short.
- Retained run: `runs/demos/reference-v2-gcd8-20261201/gcd8/flaxc/`.
  No routed replay or power was run, and no density/net-specific repair was made.
- Thus these routing rejections affect both toolchains in this cohort. They do
  not demonstrate a functional HLS bug in either compiler. A general route/pin-
  access/placement investigation is still needed before assigning root causes.

## Next investigation after the immutable cohort finishes

- Collect every original row first; do not edit the frozen physical helpers or
  start a competing EDA job while the approved serial queue is active.
- Inspect the routed database and whether the short arises from local congestion,
  pin access, signal-load placement or a systematic router/policy problem.
- If capacity is the issue, evaluate an explicitly named lower-utilization control
  with the same policy in all compared flows. Preserve the failed 50% reference.
  A density change is a new physical experiment, not a functional compiler fix.
- If a general script problem is found, document the mechanism, add a relevant
  check and use a new versioned cohort/plan. Do not patch a list of target nets.
- Improve the general failure message in a later flow revision: the current
  summary says “Unresolved tool errors … []” because it sees the stage-failure
  marker, even when no unrecognized Cadence error code exists. The actual native
  rejection is already present in the electrical/geometry certificate. This
  reporting weakness did not turn the failed run into a pass.


## Read-only follow-up before launching a repair experiment

Saved connectivity snapshots place the ALU short between the `any` and
complemented-next-state nets of one C3 feedback gate. FlaxC GCD's reported signal
is the output of its named C-element feedback gate; Balsa GCD's tie-low net feeds
the named storage gate's A1 input. The DRC text does not identify the other pin,
so those connections alone cannot establish a cause.

A small offline GDS/LEF bounding-box diagnostic did not establish reliable
matching to the reported pin locations. It is explicitly inconclusive, not a
qualified geometry checker, and remains in ignored investigation outputs.
After the native queue finishes, query the saved Innovus databases for exact
instance placement/orientation and transformed pin shapes at each marker. Check
whether the signal/tie wire reaches the wrong pin, whether the violation predates
late load placement, and whether routing constraints or LEF access cause it.
Use one low-priority native query job at a time; preserve original databases.
Do not infer a PDK mismatch or fix the named nets from this incomplete diagnosis.


## The late sequence is now localized; the exact cause remains open

[Repeatable route-stage audit](../published-results/reference-v2-2026-12-01/route-stage-audit.json)
([CSV](../published-results/reference-v2-2026-12-01/route-stage-audit.csv)) records
native router summaries before/after load reconstruction, the final native
geometry verdict, and hashes. Its current snapshot covers 27 terminal rows.

| Rejected implementation | Last router DRC count before reconstruction | After late placement/routing | New unplaced-instance ratio |
|---|---:|---:|---:|
| Balsa DR ALU | 1 | 1 | 36.32% |
| Balsa DR GCD | 0 | 1 | 37.92% |
| FlaxC GCD | 0 | 1 | 37.88% |

This localizes the first observed GCD violation to the late load-replacement /
placement / routing sequence. It does not identify the specific offending command
or prove the same checking scope at every router summary. ALU already had a
violation; equal counts do not prove that the same short persisted throughout.

Innovus warns (`IMPSP-2717`) that this much unplaced logic favors full placement
rather than `ecoPlace`. The warning also occurs in accepted cases (all 24 accepted
rows in this diagnostic snapshot), so it is not sufficient to establish a cause.
Do not replace it with an unsupported claim that ECO placement always fails.

### A concrete general improvement to test

Reconstructing the final desired load multiset need not mean physically deleting
and recreating every old load. Retain old cells where the **current native net,
cell type and input pin** already match the desired plan; remove surplus cells
and add only deficits. This is a hypothesis for reducing late placement/routing
churn, not a completed repair or predicted area/power saving.

| Rejected implementation | Existing loads | Desired final loads | Exact reuse candidates | New cells needed if reused |
|---|---:|---:|---:|---:|
| Balsa DR ALU | 2,390 | 2,390 | 1,791 | 599 |
| Balsa DR GCD | 2,266 | 2,268 | 1,736 | 532 |
| FlaxC GCD | 1,529 | 1,529 | 1,380 | 149 |

- The pre/post snapshots have identical non-load native pin graphs and primary
  ports. Matching uses actual native input-pin nets, not obsolete import-manifest
  net labels. A regression specifically covers renaming.
- The proposed final load **type/count/net multiset stays identical** to the
  existing plan, retaining all library minimum-load requirements. No loads or
  functional gates would be deleted just to improve a score.
- Actual physical reuse also needs native placement/ownership/output checks.
  The proposed policy must be implemented and verified separately after the
  immutable cohort, with retained original failures and a distinct policy/run ID.
- First compare the two GCD failures plus a previously passing control under the
  same utilization, sources and final load plan. Check final native DRC, unchanged
  non-load connectivity, all three routed replays and explicit covered power.
- This may help GCD's late rejection; it cannot be assumed to fix the ALU's
  pre-existing route failure. ALU still needs its own general pin-access/routing
  diagnosis. No hand-written target-net repairs are proposed.

Reproduce the read-only audit (no EDA or PDK access):

```bash
python3 flow/route_stage_audit.py runs/reference-v2-20261201 \
  --output runs/route-stage-audit-new
```


### Prototype implemented; native repair is still unverified

`flow/load_reconcile_plan.py` is deliberately outside the frozen physical
helpers. It validates import ownership and unused outputs with the existing
all-corner validator, removes owned loads **only from an in-memory pin graph**,
computes the fresh desired plan with the existing library planner, and partitions
old cells into keep/remove/add actions. It never invokes EDA or edits a database.

[Six saved-data checks](../published-results/reference-v2-2026-12-01/load-reconciliation-prototype.json)
reproduce the existing final load multiset exactly for the three rejected cases
and all three passing pingpong controls. Hashes bind inputs, all three libraries,
the prototype, planner and ownership validator. Two unit regressions also cover
surplus duplicates, changed cell types, renamed nets and instance-name collisions.

**This is a planner prototype result, not a physical or functional pass.**
No live flow selects the prototype, and no native repair run has happened.

Reproduce one saved-data check on the original configured host:

```bash
source scripts/_env.sh
taskset -c 0 nice -n 15 python3 flow/load_reconcile_plan.py \
  runs/demos/reference-v2-gcd8-20261201/gcd8/flaxc \
  --output runs/reconciliation-prototype-new
```

Keep the per-instance `actions.json` in ignored runs. Its aggregate evidence is
safe to curate separately. The existing settings and three library views must
match; otherwise the command rejects the diagnostic rather than generating a
substitute plan.

Bulk deletion/recreation was **our shared infrastructure choice** for reconstructing
loads; physical churn is not required by either HLS method. Retaining exact
matches is a general way to avoid that churn. Cells whose required type changes
still need replacement; keeping every old inverter would violate the intended
all-corner plan. In FlaxC GCD, the load on the reported shorted signal itself
requires a type change, so retaining other loads cannot be assumed to cure it.
The Balsa GCD tie-low net has no dedicated load; neighborhood routing may matter.
These observations strengthen the need for a controlled physical test, not a
promise that the prototype fixes every short.


## Final cubic outcomes

The original immutable cohort is complete: **28 accepted and five rejected**.
Cubic bundled passes; its DR pair adds two rejections:

- **Balsa DR cubic:** one MT2 wire-to-wire short. All three electrical-limit
  checks and connectivity pass. Router summaries report one DRC before and
  after reconstruction; this is not localized as a newly introduced late short.
  No routed replay/power was run for the rejected row.
- **FlaxC cubic:** native DRC passes, but connectivity reports **two dangling-wire
  warnings**. The report does not identify opens or missing endpoint connections.
  The maintained strict clean-connectivity requirement rejects this case; no
  warning was waived and no routed replay/power was launched. Whether load
  replacement left the stubs has not been isolated.
- Raw runs are `runs/demos/reference-v2-cubic-20261201/cubic/BACKEND/`.
  Inspect `out/reports/drc_gen3.rpt`, `conn_gen3.rpt` and `out/electrical.json`.
  Raw licensed reports remain ignored. The final route-stage audit covers all
  33 terminal rows, replacing the earlier partial diagnostic snapshot.

The original driver has exited and its native lease is absent. Final independent
collection accepts 28 rows; failed rows have no primary area/power values.
No compiler functional bug has been established by these physical rejections.
The separate reconciliation candidate passes 83 software tests but still needs
additional-batch resource approval and real Innovus/Xcelium qualification.

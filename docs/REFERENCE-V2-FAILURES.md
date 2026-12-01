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

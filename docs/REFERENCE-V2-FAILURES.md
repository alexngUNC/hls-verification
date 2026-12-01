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

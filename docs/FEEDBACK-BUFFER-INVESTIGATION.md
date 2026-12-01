# Feedback-buffer investigation — December 1, 2026

This records the initial diagnostic phase. The subsequent
[physical qualification](FEEDBACK-CUTS-QUALIFICATION.md) and
[controlled methodology study](../published-results/methodology-2026-12-01/README.md)
complete the small-circuit experiments below without changing the historical data.

**Confirmed root cause:** the shared Genus script removes automatic timing-loop
breakers **before** generating timing reports. The next `report_timing` command
recreates loop breakers, which are subsequently exported as mapped library
buffers. The cleanup command works; its placement in the command sequence is
insufficient. This affects FlaxC and both Balsa modes in the tested `pingpong`.

This is a **shared synthesis-flow issue**, interacting with the different
feedback networks produced by the HLS flows. It is not evidence that either
language inherently requires these particular physical buffers. It also does
not prove that all remaining area differences are flow artifacts.

## Experiment and results

The diagnostic builds fresh `pingpong` inputs from the pinned compilers, checks
all 288 structural transactions, then instruments a private copy of the Genus
script. It counts total leaf instances and instances whose names contain
`cdn_loop_breaker` at each boundary. The experiment changes no HLS sources,
cell mappings, constraints, or production scripts. A second cleanup is added
only inside the diagnostic copy.

| Observed boundary | FlaxC: total / loop-named | Balsa DR: total / loop-named | Balsa bundled: total / loop-named |
|---|---:|---:|---:|
| After `syn_opt`, before cleanup | 798 / 184 | 725 / 96 | 208 / 7 |
| After original cleanup | 614 / 0 | 629 / 0 | 201 / 0 |
| After `report_timing` | 816 / 202 | 725 / 96 | 208 / 7 |
| After all subsequent reports | 816 / 202 | 725 / 96 | 208 / 7 |
| After first Verilog export | 816 / 202 | 725 / 96 | 208 / 7 |
| After diagnostic second cleanup | 614 / 0 | 629 / 0 | 201 / 0 |
| After second Verilog export | 614 / 0 | 629 / 0 | 201 / 0 |

These counts reproduce the loop-buffer counts in the reference physical
inventory: 202, 96 and 7 respectively. The exported reference netlists use real
`CLKBUF_X2PC_T5` library instances for these buffers; this is not just a report
counting invisible timing annotations.

For FlaxC versus Balsa DR, the reference buffer-area difference is
`0.06464 - 0.03072 = 0.03392 mm²`, about 74% of the total active-area gap
`0.40872 - 0.36272 = 0.046 mm²`. That remains **area accounting**, not a measured
saving from a corrected flow. Removing buffers changes loading and may change
subsequent sizing, placement, routing, and required load cells.

The first three successful Genus diagnostics took approximately 12.45, 10.40,
and 7.40 seconds respectively. They ran sequentially, on one logical core at
nice +15, under the shared native-job lock and a 300-second watchdog. These
times are recorded tool wall times, not a controlled runtime comparison.

## Why this happens

- The circuits contain intentional feedback for state and request/acknowledge
  protocols. A conventional timing graph cannot simply traverse these loops
  indefinitely.
- The constraints disable selected cell-local feedback arcs. Larger handshake
  loops remain, as the existing constraints explicitly anticipate.
- Genus inserts automatic loop breakers during timing analysis. Its saved logs
  explicitly describe this behavior and recommend `remove_cdn_loop_breaker`
  followed by appropriate manual timing cuts.
- Our inherited shared script calls that removal command, then calls
  `report_timing` before `write_hdl`. The fresh counts isolate reinsertion to
  `report_timing` in these experiments.
- The resulting physical overhead depends on the feedback topology. Therefore
  using the same script for both compilers does not cancel this contribution.

## What is and is not verified

- **PASS:** all 288 original structural vectors for each fresh implementation.
- **Confirmed:** removal, reinsertion during timing reporting, and a clean
  immediate Verilog export after the diagnostic second cleanup.
- **Not established:** functional correctness, electrical limits, or area/power
  of the second-cleanup physical variant. No new APR jobs have been run here.
- The published reference layouts and their previous verification remain
  unchanged. No replacement measurements have been inserted into their tables.
- Moving cleanup is a candidate flow correction, not a fully qualified fix.
  The extended FlaxC probe **also confirms reinsertion during SDF export**:
  after the clean second Verilog export and `write_sdc`, counts remain 614 / 0;
  after `write_sdf`, they become 815 / 201. The SDF contains 201 loop-named
  instance entries absent from that clean Verilog. Merely moving cleanup before
  `write_hdl` would therefore leave inconsistent synthesis simulation collateral.
  The entire export sequence must be qualified before promotion.

## Reproduction and evidence

Use a new ignored run directory each time, with local tools configured:

```bash
source scripts/_env.sh
python3 flow/feedback_probe.py pingpong flaxc \
  --run runs/investigations/my-feedback-probe/flaxc
# Repeat sequentially with balsa-dual-rail and balsa-bundled-data if needed.
```

The [diagnostic runner](../flow/feedback_probe.py) performs structural verification
before Genus and fails if either stage fails. Each directory contains
`DIAGNOSTIC-ONLY.txt`, a hash-bound `probe-provenance.json`, the unchanged
preparation receipt, structural evidence, instrumented script, phase counts in
`out/feedback-probe.tsv`, native logs, execution receipt and two Verilog exports.
**Do not resume these diagnostic directories through the production pipeline.**
They have no routed or power qualification.

On the lab workspace, evidence is under the ignored directory
`runs/investigations/feedback-2026-12-01/`:

- `flaxc-counts`, `balsa-dual-rail-counts`, `balsa-bundled-data-counts`: successful
  phase-count experiments tabulated above.
- `flaxc-export-check`: extended probe checking SDC/SDF boundaries separately.
- `flaxc`: rejected before synthesis because the initial diagnostic omitted the
  structural prerequisite. The runner now executes it explicitly.
- `flaxc-verified`: structural PASS; diagnostic failed because its Tcl procedure
  omitted `global OUT`. Corrected in the runner; failed logs remain preserved.

Machine paths and native/PDK artifacts are excluded from Git. The experiment
script and this summary are portable; receipts retain the exact hashes of the
actual instrumented versions used for each attempt.

## Next steps

1. Resolve the observed SDF-export reinsertion and audit constraints/delay
   annotations against the exact exported netlist. SDC did not reinsert cells in
   the extended FlaxC probe; repeat the full export-boundary audit for Balsa.
2. Develop a separately named candidate flow with deliberate timing cuts or a
   consistent export sequence, instead of deleting instance names from Verilog.
   Preserve the baseline and fail visibly if cleanup fails.
3. Start with `pingpong` in all three modes: structural verification, fresh
   synthesis/APR, native connectivity/electrical checks, three-corner routed
   replay, and checked-activity power. Retain the accepted clamping assumption.
4. Compare actual area, loading, power and protocol behavior. Extend to arithmetic
   circuits only after the small variants qualify. Keep architecture/template
   experiments separate so any measured improvement has an identifiable cause.

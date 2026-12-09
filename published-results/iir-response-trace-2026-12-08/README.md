# IIR saved-waveform response trace

[Explanation, measurements and root cause](../../docs/IIR-RESPONSE-TIME-TRACE.md)
· [Phase means CSV](summary.csv) · [Full traces and hashes](results.json)
· [Exact selected comparison](comparison-input.json)

Read-only extraction from two previously qualified routed activity VCDs:
Balsa dual rail preset and copy-free FlaxC default DR. Four warmups precede
64 recorded/checked operations per implementation, 16 per command. All 128
measured budgets close and decoded boundary words match the oracle and PASS logs.
No EDA jobs were run; no implementation was modified. Negative SDF clamping
remains accepted, not qualified for physical timing or bending.

![Measured phase budgets](figures/01_phase_budget.png)

![Actual saved clear handshakes](figures/02_clear_handshakes.png)

Phase means describe the balanced activity workload; they are not an additive
breakdown of full-fixture medians. Native interfaces and stimulus timing differ
in role despite identical logical vectors. These are existing-design event
intervals, not isolated optimization savings or a generic compiler ranking.

## Reproduce

From the repository root, use a fresh output directory:

```sh
python3 flow/iir_response_trace.py \
  published-results/current-comparison-2026-12-02/results.json \
  --artifact-root /path/to/checkout/with/saved/runs \
  --output runs/new-iir-response-trace
python3 flow/iir_response_trace_plots.py \
  runs/new-iir-response-trace/results.json \
  --output runs/new-iir-response-trace/figures
```

`--artifact-root` is repeatable. The report records each run-relative path under
`provenance`; a run must be present in exactly one supplied root. Extraction needs
only Python and saved local artifacts, not a PDK or EDA license. Plotting needs
Matplotlib. Raw VCDs, SDFs and netlists stay outside Git.

## Open the actual waveforms

Under each resolved run directory, open
`verification/route-typical-activity-source-copy-v1/activity.vcd` in a VCD viewer
(for example `gtkwave path/to/activity.vcd`, if installed). Frame 5 is:

| Implementation | Absolute start µs | Output valid µs | Suggested viewing range µs |
|---|---:|---:|---|
| Balsa DR | 735.757270 | 750.751100 | 735–758 |
| FlaxC copy-free DR | 817.971390 | 855.454190 | 817–857 |

For Balsa add `tb.dut.raw.raw.c25_a` (command stored), `c23_r` (mode read),
`c6_r` (clear request), `c6_a` (clear ack), `I8.inp_0a` (case ack), `c5_r`
(output send), and boundary `tb.dut.raw.C_0r`/data rails and output rails.

For FlaxC add boundary `tb.dut.raw.C_a` (command ack) and
`tb.dut.raw.i_p.n88` (receive activation), `n154` (selector write request),
`n195` (selector ack), `n203` (clear request), `n219` (clear ack), `n537`
(case ack), `n538` (output send), plus input/output rails.

Look for the ack rising to indicate the work completed and falling to indicate
handshake cleanup completed. In Balsa, the next outer stage starts before the
prior ack falls; in FlaxC it starts after. The plotted green output-valid edge
is reconstructed from all eight output bits becoming valid and matches the log.
The final output is held for 100 µs, beyond most of the plotted window. Raw VCD
time units are 1 ps; the figures and this table use µs.

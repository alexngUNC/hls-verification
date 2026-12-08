# Showing a handshake

For the full context, see [how functional verification works](HOW-VERIFICATION-WORKS.md):
what the bench drives, how expected outputs are checked, and why Balsa/FlaxC
native handshakes differ.

Run a small preset with actual signal capture:

```bash
./scripts/demo pingpong --flows all --through verify --waves
```

Open the printed SUMMARY.md. It gives each VCD path and the actual first three
transaction timestamps/expected results. From that demo directory, run its
`simvision ".../waveforms.vcd"` command (or open the VCD in another viewer).

## Signals and phases

Add `tb.orq`, `tb.oa`, `tb.od`, `tb.i`, `tb.rst` and `tb.start`.
Set the timescale to ns. Reset releases at 200,000 ns and start rises at
250,000 ns. Zoom around the first **valid** time reported in SUMMARY.md;
different flows complete at different times.

At the normalized output interface, look for:

1. `orq` rises: output valid/request. Read `od`; it should match that transaction's
   expected result. For pingpong, byte x produces (x+1) modulo 256.
2. `oa` rises: the testbench acknowledges after holding the valid output.
3. `orq` falls: the circuit withdraws the request or returns the rails to spacer.
4. `oa` falls: the testbench completes the four-phase exchange.

`od` must stay stable while output-valid is held. The self-checking bench checks
that condition, the values/order/count and stalled-handshake timeout. A waveform
is an illustration; the PASS certificate is stronger than looking at a few edges.

Structural output hold is 20 ns. Routed workload capture holds output for
100,000 ns, so zoom separately on the valid interval and acknowledgement return.
The structural VCD starts at time zero; routed power VCD begins after warm-up.

## Native signals differ

For Balsa bundled counter, the wrapper exposes count_0r, count_0a, count_0d.
For pingpong, use result_0r/result_0a/result_0d. For Balsa DR, use the corresponding
_0r0d/_0r1d output rail buses and _0a acknowledgement. Valid DR words have one
active rail per bit; spacer has both rails zero.

For FlaxC counter, use R_t, R_f and R_a below tb.dut.raw; pingpong uses Y_t/Y_f/Y_a.
The normalized orq signal decodes valid output rails. For inputs, normalized
ir/ia include protocol adaptation: do not interpret FlaxC ia as its native
acknowledgement. Look at native input rails and native _a when explaining FlaxC.

Pingpong contains Ping and Pong source modules linked by req/resp channels.
This packaged pipeline validates end-to-end behavior/external handshakes. It
does not claim that a routed internal-channel monitor was attached; the earlier
lab-only internal-monitor regressions are a separate historical result.

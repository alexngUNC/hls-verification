# Waveforms for the qualified source controls

All nine local workload VCDs are listed in [index.csv](index.csv). Raw waves stay
outside Git; rerunning the recorded study/workload regenerates them. Commands
below run from the repository root containing those run directories, using an
available SimVision GUI. No new simulation is needed to view existing waves.

```bash
module load xcelium
simvision "runs/demos/source-copy-iir8-direct-fields-20261202/iir8/flaxc/verification/route-typical-activity-source-copy-v1/activity.vcd"
```

Set display units to **ns**. For this direct-field IIR example, the first
measured transaction starts at **817971.390 ns**, output becomes valid at
**855454.190 ns**, and the transaction completes at **957377.320 ns**.
Its expected output is **0**. View that whole interval to see input acquisition,
output validity/holding, acknowledgement and return to spacer. The CSV provides
the corresponding actual timestamps and expected output for every other case.
VCD capture begins after warmup; transaction-complete time includes bench cleanup
and is not the exact instant a particular rail falls.

## What to look at

- Start at physical DUT scope `tb.dut.raw`. For FlaxC IIR, inspect `C_t`, `C_f`,
  `C_a`, `Y_t`, `Y_f`, `Y_a`. For the accumulator, output names are `R_t`,
  `R_f`, `R_a`. Internal cells are present in the workload capture as well.
- A valid dual-rail bit has exactly one rail high. The true rail gives its binary
  value. **Zero is valid when true=0 and false=1**; it is not the spacer. Spacer
  is true=0 and false=0 for every bit. Both rails high is illegal.
- At output validity all bits have one asserted rail. The consumer holds its
  acknowledgement low for 100,000 ns; data must remain stable. Ack then rises,
  both data rails return to spacer, and ack returns low. That is the four-phase
  output handshake. The self-checking bench checks the result, stability, legal
  encoding, transaction counts and stalls; the waveform illustrates those checks.
- In bundled Balsa, use the output request, acknowledgement and data signals
  instead: IIR `Y_0r`, `Y_0a`, `Y_0d`; accumulator `result_0r`, `result_0a`,
  `result_0d`. Request rises, data stays stable through acknowledgement, then
  request/acknowledgement return low.
- Balsa DR outputs use `Y_0r0d`/`Y_0r1d` and `Y_0a`, or accumulator
  `result_0r0d`/`result_0r1d` and `result_0a`. Observe both rails for validity.
- Native input roles differ. Balsa IIR requests through `C_0r` and receives
  `C_0a0d`/`C_0a1d` (DR) or `C_0a`/`C_0d` (bundled). Accumulator uses the
  `command_` prefix. FlaxC receives pushed C rails and returns `C_a`; this is
  an acknowledgement, not Balsa's native input request. The harness adapter
  creates its supplier-request view from `start && !ack` for FlaxC.

The flows pass the same transaction fixtures; their pin waveforms and absolute
latencies need not match. Current timing uses accepted negative-delay clamping
and synthetic supplier/output stalls; this viewing guide does not establish
chip throughput, delay-insensitivity or bending behavior.

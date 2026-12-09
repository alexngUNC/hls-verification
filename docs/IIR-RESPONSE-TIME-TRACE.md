# IIR response time: traced from saved routed waveforms

**The saved IIR waveforms now support a concrete sequencing explanation.** In
this circuit, Balsa advances to the next outer operation before the previous
operation's acknowledgement returns low. FlaxC waits for the full return-to-zero
handshake and also performs a separate stored-selector operation before entering
the branch. Much of the extra response time is already present before any
state-update computation begins.

This is a trace of **Balsa dual rail versus copy-free FlaxC default DR**, using
the exact routed implementations selected in the current physical comparison.
No compiler, source, physical policy or simulation was changed. No new EDA job
was run. Bundled Balsa and FlaxC DIMS are outside this trace.

[Derived data and provenance](../published-results/iir-response-trace-2026-12-08/README.md)
· [Per-operation trace](../published-results/iir-response-trace-2026-12-08/results.json)
· [Phase means](../published-results/iir-response-trace-2026-12-08/summary.csv)

## What was available and checked

- Full 4,737-operation typical-corner functional replays retain checked outputs
  and transaction timestamps, but do not retain internal VCDs in these runs.
- The qualified power-workload replays retain full internal `activity.vcd`
  files: four warmup operations, then **64 measured operations**, comprising
  16 each of clear, load, average-update and hold. VCD recording starts after
  warmup. Both implementations receive exactly the same ordered commands and
  have the same expected state/output sequence.
- The extractor binds the selected configuration and power certificate to
  the saved activity certificate and VCD hash. It checks routed netlist, SDF,
  bench, adapter, fixture and source-structure identities. It checks the full
  oracle/PASS logs and verifies boundary input/output words and output-valid
  timestamps directly against the VCD. Every measured phase budget closes.
- Results use typical routed SDF with negative delays clamped as previously
  accepted. The activity logs report zero clamp-warning messages for Balsa DR
  and three for FlaxC. This is not timing-model, analog or bending qualification.

## Concrete example: clear, with no arithmetic

Frame 5 clears state from 128 to zero in both implementations. Each timestamp
below is in **µs relative to that implementation's own transaction start**.

| Observed event | Balsa DR | FlaxC DR, copy-free |
|---|---:|---:|
| Input word valid at DUT boundary | 2.36509 | 1.75200 |
| Command storage acknowledges capture | 4.78221 | 12.22456 |
| Read mode / start selector assignment | 6.12175 | 18.17620 |
| Separate selector storage acknowledges | No separate selector write | 21.26231 |
| Command-storage acknowledgement returns low | 8.65112 | 17.38875 |
| Selector-storage acknowledgement returns low | No separate selector write | 25.47124 |
| Clear branch starts | 7.73049 | 27.22337 |
| State clear-write acknowledges | 11.88695 | 30.94255 |
| Case merged acknowledgement rises | 12.69359 | 31.40205 |
| Output send starts | 14.33651 | 37.10022 |
| Output becomes valid | **14.99383** | **37.48280** |
| Case merged acknowledgement returns low | 20.79011 | 36.05222 |

The table groups events by meaning; it is not sorted chronologically. In
particular, Balsa reads the mode **before** the command acknowledgement returns
low, and begins sending the answer **before** the case acknowledgement returns
low. FlaxC waits for those acknowledgements to return low before advancing.
FlaxC's input data arrives earlier here, so a later supplier arrival does not
explain its longer response.

![Saved clear handshakes](../published-results/iir-response-trace-2026-12-08/figures/02_clear_handshakes.png)

The clear operation takes 22.48897 µs longer in FlaxC. An additive partition is:

| Interval, frame 5 | Balsa DR µs | FlaxC DR µs | FlaxC − Balsa µs |
|---|---:|---:|---:|
| Bench start → command stored | 4.78221 | 12.22456 | +7.44235 |
| Command stored → clear branch starts | 2.94828 | 14.99881 | +12.05053 |
| Clear branch starts → state-write ack | 4.15646 | 3.71918 | −0.43728 |
| State-write ack → output valid | 3.10688 | 6.54025 | +3.43337 |
| **Total** | **14.99383** | **37.48280** | **+22.48897** |

Approximately **87% of the extra response in this example is already accumulated
before the clear branch starts**. The clear write itself is slightly faster in
FlaxC in this transaction. This is strong evidence against explaining this
example's delay gap using a slower adder or multiplier.

These are measured intervals in existing circuits, not predicted savings from
changing one compiler feature. The first interval also includes receive-readiness
and loop/sequencer recovery from the preceding transaction. For frame 5, Balsa
asserts its receive request at +0.61309 µs; FlaxC's internal receive activation
rises at +5.86416 µs, even though the adapter has supplied data at +1.75200 µs.
The native pull/push interfaces and their adapter roles remain different.

## What the branch-selection interval contains

For the same clear frame:

- **Balsa:** command stored → mode read starts takes 1.33954 µs; mode read →
  selected branch takes 1.60874 µs. The prior command ack remains high during
  part of this work.
- **FlaxC:** command stored → selector assignment starts takes 5.95164 µs,
  including waiting for command ack to return low. Selector request → selector
  write ack takes 3.08611 µs. Ack → return low takes another 4.20893 µs, and
  dispatch to the selected branch takes a further 1.75213 µs.

The separate selector interval includes guard-expression evaluation, storage,
completion, return to zero and dispatch. It is not a pure latch delay. Its
standalone removal benefit has not been measured.

## The behavior repeats across the saved workload

Across **all 64 measured operations**, Balsa starts the mode read before the
command-storage ack returns low, and starts output send before the case ack
returns low. FlaxC does neither. All 64 also exhibit selector-write ack returning
low before branch activation.

| Command | Balsa mean response µs | FlaxC mean response µs | Extra receive µs | Extra selection µs | Extra branch work µs | Extra finish µs |
|---|---:|---:|---:|---:|---:|---:|
| Clear | 15.183 | 37.773 | 7.442 | 12.051 | −0.337 | 3.433 |
| Load | 14.158 | 38.420 | 7.637 | 12.308 | 0.418 | 3.899 |
| Average-update | 27.327 | 56.391 | 7.602 | 11.405 | 2.742 | 7.315 |
| Hold | 10.663 | 31.584 | 7.580 | 12.224 | 0.000 | 1.117 |

Each command has 16 matched measured operations. Extra intervals are FlaxC minus
Balsa. Means are used so the phase differences add to the mean response gap;
rounding can affect the displayed sum. Hold performs no state write: its branch
request is also its branch completion, so branch work is zero.

![Measured phase means](../published-results/iir-response-trace-2026-12-08/figures/01_phase_budget.png)

Average-update includes computing/storing the nine-bit sum and then storing its
upper eight bits into state. Balsa uses a conventional **S** sequence between
those two assignments. It does **not** overlap every operation universally;
FlaxC is not uniquely required to wait for reset at every internal boundary.

The saved activity workload is balanced, whereas the full fixture has 23 clear,
1,574 load, 1,568 update and 1,572 hold operations. The phase means above must not
be presented as a decomposition of the overall full-fixture medians of
14.301 µs and 39.042 µs. Full-fixture per-command medians corroborate the broad
pattern, but those full replays have no saved internal VCD for this analysis:

| Command | Balsa full-fixture median µs | FlaxC full-fixture median µs |
|---|---:|---:|
| Clear | 15.768 | 38.607 |
| Load | 14.299 | 39.074 |
| Average-update | 26.614 | 56.213 |
| Hold | 10.220 | 31.348 |

An acknowledgement rising means the operation has completed its work; returning
low means its handshake cleanup has completed. Balsa is not using an unfinished
command: its command-storage acknowledgement rises before the mode read starts.
It overlaps cleanup only where the compiler's access analysis permits the next
operation to proceed. This trace does not identify a correctness failure in
either implementation.

## Root cause in the generated control, not an APR repair

Balsa's generated Breeze describes the outer receive → case → send sequence as
`$BrzSequence (3 "TT")`. Its update branch uses `(2 "S")` for sum → state.
The selected DR style reuses the four-phase sequence implementation:

- [Balsa sequence optimizer](../third_party/balsa/src/balsa-c/optimise.c),
  `OptimiseSequenceComponent`, examines accesses and chooses **S** when it finds
  write-after-write/write-after-read hazards or unknown accesses, otherwise **T**.
- [DR style mapping](../third_party/balsa/share/style/dual_b/startup.scm) maps
  `Sequence` to `four_b_rb`.
- [Sequence template](../third_party/balsa/share/style/four_b_rb/Sequence.abs)
  uses the conservative sequencing element for **S** and a resettable
  overlapping sequencing element for **T**, unless conventional sequencing is
  explicitly selected. The actual routed outer IIR controller contains
  `BALSA_TELEMR` instances.
- [FlaxC sequence construction](../third_party/async-hls/flaxc/src/build_netlist.cpp),
  `ctl()` / `Node::Kind::Seq`, generates a sequencer stage for each statement;
  [the control documentation](../third_party/async-hls/flaxc/docs/06-control.md)
  specifies waiting for the child's full handshake before starting the next.
- [FlaxC conditional lowering](../third_party/async-hls/flaxc/docs/04-lowering.md)
  additionally stores the branch selector before executing `Case`.

Thus the stage organization exists in compiler-generated control before APR.
The **exact numerical durations** additionally depend on physical mapping,
sizing, routing, loading, the timing model and the bench environment. The trace
does not separate those electrical contributions or prove a counterfactual
compiler optimization is correct.

## Talking point now supported

> In IIR, Balsa's compiler selects control that overlaps handshake cleanup
> between receiving the command, executing its branch and sending the answer.
> FlaxC waits for complete handshakes and also stores a branch selector. Saved
> internal waveforms show that much of the extra response time occurs in this
> control sequence, before the state update begins.

This upgrades the earlier overlap explanation from a hypothesis **for this IIR
implementation**. Do not generalize it to threshold, accumulator, counter,
pingpong or decision tree without tracing their control too. It does not prove
that per-assignment completion counts, C-element tree arity or selector storage
alone explains an entire delay bar.

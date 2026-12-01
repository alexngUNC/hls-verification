# What each result means

| Result | Evidence required | What it does not establish |
| --- | --- | --- |
| Source/netlist generated | Compiler produced expected files | Functional correctness |
| Structural PASS | Independent oracle, complete expected value/count/order, protocol/stability/rail checks and watchdogs in Xcelium | Final technology mapping or physical netlist correctness |
| Native physical PASS | Innovus DRC/connectivity and connected min/max capacitance/slew checks at the requested policy | Routed simulation, Calibre or analog signoff |
| Routed PASS | Full fixture on exact routed Verilog/SDF at typical, slow and fast views; complete path/available timing-check annotation; no detected violations | Formal proof or faithful negative-delay modeling |
| Power ESTIMATED | All preceding gates, checked VCD workload, full effective activity coverage and required characterization | Measured silicon, peak power or IR-drop signoff |

Structural simulation uses the compiler's abstract cell models, with matched
numeric contracts and backend-specific protocol adapters. It is not the same
as simulating technology-mapped cells. Genus is blocked unless the structural
certificate matches the input. Physical reports cannot be published from a
successful compiler or APR exit alone.

Balsa bundled-data and dual-rail are separate generated circuits. FlaxC is tested
in dr evaluation style. The adapters normalize transactions; they do not make
raw handshaking directions or electrical waveforms identical.

The physical Balsa mapping includes technology reset and protected
write-acknowledgement delays where required. Both mappings preserve asynchronous
feedback/structure. The runner uses general load planning and audits, rather
than replaying instance-specific ECO lists.

## Timing policy

Default `--timing-model clamped` uses the study's explicit modeling assumption:
Xcelium negative-delay clamping is acceptable for this functional/metrics study.
The original SDF is retained. Unknown classifications and connected electrical
violations still reject. `strict` rejects negative-delay cases; it is not a
complete qualification of all asynchronous timing assumptions.

Typical is 1.50 V /25 C, slow 1.35 V /-10 C, fast 1.65 V /55 C. The kit supplies
one RC technology file, not a bending model. The inherited 75,000 ns port-path
objective can affect sizing; it is not a clock period or a proved achieved delay.

## Metrics/workload

Area counts active standard cells, reset/storage/completion, buffers, ties,
required loads and delays; fillers are excluded. Core/die area is separate.
Power uses nominal Liberty plus extracted RC and a checked 64-transaction subset.
Two operations warm up the state; 62 operations contribute to the estimate.
Stateful circuits preserve their command prefix. Stateless sampling is seeded.

The routed bench has a 1,750 ns supplier response, 2 ns data setup and a
100,000 ns output acknowledgement wait. These waits are included in modeled
energy/service time. These are serial closed-loop workload observations, not
isolated arithmetic energy, qualified throughput or a field sensor trace.

Quadratic/cubic/dot arithmetic architectures differ between supplied languages.
Balsa uses explicit iterative arithmetic helpers; FlaxC uses native multiplication.
Balsa does not fundamentally require bit serialization. Compare implementations,
not a supposedly isolated compiler efficiency score.

Tests are finite. Calibre, transistor-level/analog timing, bending qualification,
a synchronous reference and the planned custom FlaxC C-element remain separate
work. No custom C-element is selected by this demo.

## Tool runtime

Wall-clock timing is separate from functional verification and simulated circuit
time. The summary includes per-stage current elapsed time, per-flow elapsed time,
and the total invocation from demo entry (after shell/site configuration) through
final report assembly. One-time compiler installation is outside this timer. Flow totals also include
orchestration; stage durations need not sum exactly to the enclosing total.
Prerequisites/setup and final physical-report checks are identified separately.

REUSED stages perform no new tool execution. Their elapsed time records the
current lookup/validation overhead; a separate earlier-tool column reads the
saved execution sidecar. Older generation durations may be unknown. No time is
inferred from file modification dates, and historical times are not added to a
resumed invocation. NOT RUN/unknown durations are blank, not zero.

Wall time includes startup, file I/O, license waits and shared-server contention.
Structural Xcelium and power use one core; synthesis/APR respect the invocation's
reported native core limit. Earlier tool times may use other limits; their
original execution sidecars retain those settings. These timings are not controlled compiler benchmarks,
CPU utilization measurements, or hardware latency/throughput measurements.

Each invocation has its own ID and preserved invocations/<id>.json record.
Per-stage timing records are saved as stages progress, including failures. An
interrupted RUNNING stage without a final duration remains unknown. Timing
metadata does not determine the circuit's functional PASS/fail verdict.

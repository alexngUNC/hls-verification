# How our Balsa and FlaxC verification works

**We test generated circuits by supplying input transactions, waiting for their
handshakes, and comparing every returned result with an independently computed
expected result.** We do this in Cadence Xcelium, first before physical synthesis
and, for a qualified physical comparison, again after placement and routing.

Balsa and FlaxC use the same circuit contract, test vectors and numerical oracle.
Their generated circuits and native channel protocols differ, so a small adapter
connects each implementation to the common testbench. Equal test results do not
mean equal internal waveforms or identical timing/indication guarantees.

This guide describes the packaged pipeline and the saved research comparisons.
It documents the existing implementation; no new simulations were run to write
it. See [the current results](../published-results/current-comparison-2026-12-02/README.md)
and [research snapshot/execution scope](RESEARCH-REPORT-SNAPSHOT.md).

## 1. What is a testbench testing?

A **testbench** is simulation code that acts as the circuit's environment. It
is not part of the manufactured circuit. The generated hardware is the **device
under test**, or DUT.

For example, pingpong accepts an unsigned byte and should return that byte plus
one, wrapping at 255:

| Input supplied by the bench | Expected output | What would fail |
|---:|---:|---|
| 0 | 1 | A different value, no response, unstable output, or an extra result |
| 255 | 0 | Returning 256 instead of performing the specified byte wrap |

For the dot product, one transaction contains four pairs of bytes. The bench
sends four pairs before expecting one result. For `[1,2,3,4]` and `[5,6,7,8]`,
the expected result is `1*5 + 2*6 + 3*7 + 4*8 = 70`. Returning four separate
products would not satisfy this contract.

The contract lives in each design's `design.json`; inputs and expected outputs
are in its `vectors.json`. Examples:
[pingpong contract](../designs/pingpong/design.json),
[pingpong vectors](../designs/pingpong/vectors.json),
[dot contract](../designs/dot4_stream/design.json), and
[dot vectors](../designs/dot4_stream/vectors.json).

## 2. Where do the expected results come from?

Before simulation, Python independently recomputes every fixture's expected
output and checks that it agrees with the saved `expected` field. An inconsistent
fixture stops the run; it is not silently accepted as the answer.

- Dot product uses Python's sum of four integer products.
- Quadratic uses `x*x + 3*x + 7`.
- GCD uses Python's `math.gcd`.
- Counter, accumulator and IIR use a software state model: earlier commands
  affect later expected results. These tests preserve transaction order/history.

These calculations use the intended numerical contract, not a translation of
the generated gate netlist. We do **not** use Balsa's output as FlaxC's golden
answer, or vice versa. Both must independently agree with the oracle.

The oracle is still software we wrote; independent implementation reduces shared
implementation mistakes but is not a mathematical proof that the specification
or test code is correct. Implementation: [`fixtures()` in verify.py](../flow/verify.py).

## 3. From source to the circuits we simulate

```mermaid
flowchart TD
    B[Balsa source] --> C[balsa-c: Breeze circuit]
    C --> N[balsa-netlist: bundled or dual-rail Verilog]
    F[FlaxC source] --> V[flaxc: dual-rail structural Verilog]
    N --> S[Xcelium: structural functional tests]
    V --> S
    S --> P[Technology mapping, Genus synthesis, Innovus APR]
    P --> G[Native physical and electrical checks]
    G --> R[Xcelium: routed netlist with SDF at three corners]
    R --> W[Verified workload replay and activity capture]
    W --> M[Modeled power and qualified physical report]
    O[Shared fixtures and independent expected results] --> S
    O --> R
    O --> W
```

At the structural stage, Xcelium simulates the generated Verilog with abstract
cell models. There are no extracted placement/routing delays yet. This checks
the compiler/netlister's generated circuit, rather than merely checking that the
source program parses or that a Verilog file was successfully produced.

For the physical stage, the flow maps the implementation to the FlexIC library,
runs synthesis and APR, and checks the resulting layout. It then simulates that
**routed standard-cell netlist**, using library cell models and SDF timing data.
The structural and physical cell-model sets are therefore different.

Sources: [preparation](../flow/prepare.py), [pipeline ordering](../flow/pipeline.py),
[simulator setup](../flow/verify.py).

## 4. What happens during one simulated transaction?

After reset/start setup, the common bench:

1. Supplies the next input values through the adapter, following the channel
   handshake. Different input ports are supplied concurrently where the contract
   calls for them. Dot repeats this for four operand pairs per result.
2. Waits for the circuit to indicate a valid output; it does not assume that the
   answer appears after a fixed number of clock cycles.
3. Holds the output unacknowledged for the configured interval, checking that
   the valid output remains stable.
4. Compares the full output word with that transaction's expected value.
5. Acknowledges receipt, waits for the output handshake to return, and proceeds
   to the next transaction.

For the normalized output interface, the four-phase exchange is:

```text
Circuit asserts valid -> Receiver acknowledges -> Circuit withdraws valid
                      -> Receiver releases acknowledgement
```

In the generated bench, `tb.orq` means output valid/request, `tb.oa` is the
bench's acknowledgement, and `tb.od` is the decoded output data. For dual rail,
`orq` is derived from valid data rails; it is not necessarily a native request
pin on the circuit. The [waveform guide](WAVEFORMS.md) explains what to inspect.

These circuits have no global clock governing the transaction schedule. The
simulation still uses time to model gates, environment delays and timeouts.
The bench currently uses fixed supplier/output-hold intervals: 10/20 ns for
structural replay and 1,750/100,000 ns for routed replay, plus the declared
setup/return delays. These are test-environment choices, not measured circuit
performance, a clock period, or an exhaustive backpressure test.

## 5. What differs between Balsa and FlaxC verification?

| Aspect | Balsa bundled | Balsa dual rail | FlaxC dual rail |
|---|---|---|---|
| Generated path | Balsa → Breeze → Verilog | Balsa → Breeze → Verilog | FlaxC → structural Verilog |
| Input data | One wire per bit | True/false rail pair per bit | True/false rail pair per bit |
| Native input interaction in our designs | DUT requests data; supplier responds with data and acknowledgement | DUT requests data; supplier responds with valid data rails, then spacer | Supplier presents valid rails; DUT acknowledges; supplier returns to spacer |
| Output observed by the bench | Separate request and ordinary data bus | Adapter detects a complete valid rail word and decodes it | Adapter detects a complete valid rail word and decodes it |
| Extra output checks | Unknown data and stability while valid | Also checks illegal/unknown rails and rail stability before acknowledgement | Same dual-rail output checks |
| Golden numerical results | Shared independent oracle | Same oracle | Same oracle |

**The adapter translates channel conventions; it does not calculate the answer.**
For FlaxC, the bench-facing input readiness signal is synthesized as
`start && !native_ack`. Balsa's corresponding signal is driven by its native
input request. Consequently, similarly named bench signals do not always have
the same native meaning. The adapters are outside the mapped physical DUT area.

For each bit in the dual-rail signals used here:

- `(true,false) = (1,0)` represents one; `(0,1)` represents zero.
- `(0,0)` is the spacer between words.
- `(1,1)` is illegal. A word becomes valid only when every bit has one active
  rail. The output adapter checks for illegal/unknown rails after start.

The shared contract tests numerical behavior and the checked external protocol.
It does not establish equivalent internal indication, settling assumptions or
bending tolerance between Balsa DR and FlaxC DR. See [the input-protocol
investigation](PHYSICAL-SOURCE-CONTROL-ANALYSIS.md#remaining-comparison-factors-and-next-experiments)
and [`adapter()`/`bench()`](../flow/verify.py).

## 6. What exactly causes a functional PASS or FAIL?

The bench and Python runner together require:

- **Correct values and order:** every returned word equals the corresponding
  expected word. The full declared output width is compared.
- **Correct result count:** the checked output sequence and output count match
  the fixture; the bench detects extra/missing output-valid events in its run.
- **Stable valid data:** changing an output while it is held valid fails.
  Dual-rail monitoring additionally checks illegal/unknown output rails and
  changes before acknowledgement.
- **Handshake completion:** each wait has a simulated-time timeout, with a
  separate overall simulation watchdog. The host also bounds simulator runtime.
- **Actual successful execution:** Xcelium exits successfully, emits the expected
  PASS marker and complete `CHECK` sequence, and reports no detected failures,
  simulator errors or timing violations under the enabled checks.

Exit zero alone is insufficient. Looking plausible in a waveform viewer is
also insufficient. The runner extracts actual results and compares the entire
sequence again in Python before writing `evidence.json`.

Routed replay additionally requires SDF path-delay annotation coverage of 100%
and 100% of available timing checks; if the model exposes zero timing checks,
that fact is recorded rather than described as tested checks. The flow also
audits the deliberately cut feedback input arcs against the routed SDF.

These are checks during finite simulations, not assertions about every internal
node or all possible schedules. The packaged bench primarily monitors external
interfaces. Separate historical internal-handshake experiments are not
automatically attached to every circuit or every routed run.

## 7. Why test again after routing? What does clamping mean?

Routing changes the implementation's cell sizing, buffering and wire delays.
A circuit that passes abstract-cell simulation can fail with the physical
models. We replay the full fixture at **typical, slow and fast** library corners,
using the corresponding extracted timing data. A corner represents a declared
set of device/library and operating conditions, not a different input program.

SDF is a digital timing-model file, not an analog transient simulation of the
chip. Our published comparisons accept negative-delay clamping to zero. Positive
delays and the remaining annotated timing behavior still participate in replay.
This assumption means the results are **not full timing-model qualification**,
even when all declared simulations pass. They do not prove operation under
arbitrary delay changes, real bending or every process/voltage/temperature state.

Native DRC/connectivity/electrical checks answer different questions from the
functional test. Correct output values do not make a shorted layout acceptable;
a DRC-clean layout alone does not prove that it computes the right function.
Here the packaged physical checks are the native flow's checks, not a blanket
claim of Calibre LVS/DRC or complete tapeout signoff for every published row.

For observations extracted from the saved simulations, see the
[eight-circuit modeled response-time tables](../published-results/response-times-2026-12-08/README.md).
They measure transaction start to output-valid, including environment/protocol
waits, rather than isolated gate delay or qualified hardware performance.

## 8. Power activity is another checked replay, not the full correctness suite

For the reported controlled comparisons, a separate declared synthetic workload
contains **64 measured operations after explicit warmup**. We check its answers
and handshakes on the routed circuit while capturing switching activity in VCD.
Stateful workloads retain their preceding state history. Coverage contracts
check required operations/branches; they do not constitute formal coverage.

The power engine uses that activity, library models and extracted RC. Checks
cover effective activity mapping; study qualification additionally checks known
dedicated-load input states.
Recorded hashes bind the activity, netlist, timing data and reports together.
Changing a bound artifact invalidates the saved evidence.

This workload does not replace the full routed fixture. The low-level pipeline
also supports a default selected subset, so exact activity rows, warmup and
counts must come from the named study's evidence rather than an assumption
that every run used the same workload. Power is a model estimate, not another
proof of functional correctness or a silicon measurement.

Sources: [power prerequisites](../flow/power.py),
[named workload replay](../flow/workload.py),
[load-state audit](../flow/load_power_audit.py).

## 9. Where does Breeze simulation fit?

Balsa has an additional verification opportunity: `breeze-sim` can simulate the
handshake circuit before Verilog generation. Its self-checking harness needs
expected results, not merely generated stimulus. Our original Balsa runners
require the `BalsaSimulationStop called` marker as well as successful execution;
simulator exit zero alone is insufficient.

**The packaged `scripts/demo` Xcelium pipeline does not automatically run those
separate Breeze harnesses.** A Breeze pass does not validate generated Verilog,
mapping or the routed layout. FlaxC does not generate Breeze, so it does not use
this Balsa-specific stage. Neither flow's compiler success substitutes for
Xcelium replay.

For example, the expanded dot multiplier has a separate exhaustive Breeze test
of all **65,536 byte-operand pairs**. Its full dot circuit also runs the shared
**816-frame** fixture. Quadratic's fixture contains all **256 input values**.
That does not mean all other circuits' input/state/timing combinations are
exhaustively checked. [Dot functional evidence](../published-results/dot-multiplier-functional-2026-12-02/README.md).

## 10. How to read a report or run a demonstration

| Report/request | What it establishes |
|---|---|
| Compiler/netlist generation completed | An artifact was produced; no functional PASS yet |
| `--through verify` / structural PASS | Generated circuit passed the declared abstract-cell Xcelium tests |
| `--through apr` / APR checks PASS | Structural tests and native physical checks passed; routed replay/power are not requested by this option |
| `--through power` / routed PASS, power ESTIMATED | Full three-corner replay, activity checks and modeled power completed through the pipeline |
| Qualified physical-comparison row | The study's additional provenance, workload, native-inventory and other declared collection gates also passed |
| NOT RUN / incomplete / rejected | No pass at that stage; rejected implementations have no qualified primary physical-comparison metrics |

With the toolchain configured, a small structural example is:

```bash
./scripts/demo pingpong --flows all --through verify --waves
```

This runs simulations; it was **not** executed for this documentation update.
On the shared server, obtain resource approval before substantial new physical
jobs. The pause on threshold/GCD/quadratic follow-up investigations remains in
effect; this guide does not resume them.

Open the printed `SUMMARY.md` for stage status, runtime and waveform commands.
Each local run also preserves the generated `adapter.sv`, `bench.sv`, packed
`vectors.hex`, simulator log and `verification/STAGE/evidence.json`. Those files
let someone inspect exactly what was driven and compared. Raw run artifacts
are intentionally outside Git; the repository contains curated summaries,
source code, input fixtures and provenance hashes.

Start with [the current comparison](../published-results/current-comparison-2026-12-02/README.md),
[the waveform guide](WAVEFORMS.md), and [setup instructions](SETUP.md).

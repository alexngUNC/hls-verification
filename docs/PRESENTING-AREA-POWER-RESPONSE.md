# Explaining the area, response-time and power charts

This is a consolidated speaking guide for the **eight focused circuits**:
threshold, IIR, accumulator, counter, pingpong, decision tree, quadratic and dot
product. It explains the important mechanisms, what our experiments establish,
and what remains an interpretation. It introduces no new implementation results.

Use the script for the two-minute slot; the remaining sections are reading and
backup notes for questions. The three priorities are encoding, generated
logic/control, and arithmetic architecture.

## Two-minute version: what to say

<!-- SPEAKING_SCRIPT_START -->
We compared eight circuits implemented with Balsa bundled data, Balsa dual rail,
and FlaxC dual rail. All selected implementations passed our declared functional
and physical checks. Three factors help explain the charts.

First is data encoding. Bundled data uses one wire per bit and timing margins to
signal when data is ready. Dual rail uses two wires per bit and additional
validity and completion circuitry. Bundled Balsa used less area and modeled
power in these presets, but depends on appropriate timing margins.

Second is how the compilers build logic and control. FlaxC simplifies Boolean
expression networks. Balsa dual rail uses handshake operator templates that can
contain more state-holding circuitry. This is a substantial traced cost in the
decision tree. Conversely, Balsa shares write-completion circuitry where FlaxC
creates checks per assignment. Source copies and stored branch decisions also
contribute; removing unnecessary FlaxC copies reduced area by twelve to fifteen
percent in two controlled examples.

Third is arithmetic architecture. Our original Balsa multipliers reuse arithmetic
over eight steps, while FlaxC expands multiplication into a hardware network.
This helps explain the much longer modeled Balsa response times for quadratic
and dot product. It is a source-architecture difference, not a requirement that
Balsa must be iterative.

Power in this technology and workload is dominated by modeled static current,
so cell count, cell types and stored states matter more than switching alone.
The delay chart shows simulated transaction response, including environment
waits, with negative delays clamped. These are verified design-point comparisons,
not universal language or hardware-speed rankings.
<!-- SPEAKING_SCRIPT_END -->

For a slide with very little text, use:

- **Encoding:** bundled data trades completion hardware for timing margins.
- **Generated circuitry:** operator templates, completion sharing and storage differ.
- **Arithmetic:** reused versus expanded multiplication changes the design point.
- **Power/model scope:** static current dominates; response times are clamped-model observations.

## First, know exactly what each chart measures

| Chart | What a bar measures | What it does not establish |
|---|---|---|
| Area | Sum of active mapped cell areas, including required load, tie and protected-delay cells; fillers excluded | Die size, wire area, transistor count, or unavoidable language cost |
| Power | Nominal library/extracted-RC modeled power on 64 checked measured operations after warmup | Measured silicon power, peak power, or power for every application workload |
| Response time, often called delay | Median elapsed time from the bench starting a transaction to output-valid, across the full functional fixture | One gate's delay, a clock period, pure arithmetic latency, or qualified hardware speed |

Power and response-time statistics use **different replay sets**: the covered
64-operation power workload versus each circuit's full correctness fixture.
Do not multiply these plotted medians and averages to claim energy per operation.

The main physical table now also contains GCD, but the focused response-time
table has eight circuits. The current area/power and response-time comparisons select the same copy-free
FlaxC IIR and accumulator implementations. Matching response times were extracted
from their saved qualified routed simulations; original-source results are archived separately.
Expanded Balsa dot implementations remain separate design points. The selected cohorts mix declared rebuild-final/reconcile-final
loading policies, with the same policy applied to all three flows within each
circuit. Counter uses 45% initial utilization; the others use 50%.

Sources: [selected physical results and policies](../published-results/current-comparison-2026-12-02/README.md),
[response-time definition and all corners](../published-results/response-times-2026-12-08/README.md),
and [verification explained](HOW-VERIFICATION-WORKS.md).

## 1. Encoding explains a major part of bundled versus dual-rail cost

### What are the two encodings?

**Bundled data** uses an ordinary binary data bus plus request/acknowledgement
signals. A word containing eight bits has eight data wires. A receiver must
not accept it until it has settled; the control timing must provide enough margin.

**Dual rail** uses two data wires for each bit. One rail indicates zero, the
other indicates one, and both low represent the spacer between words. Extra
logic recognizes when a valid word has arrived and when it has returned to
spacer. Eight bits therefore require sixteen data wires, with circuitry to
evaluate and combine validity/completion information.

A **handshake** is the exchange that says "data is ready," "I received it," and
then returns the channel to its initial state. Both encodings still need control;
bundled data does not eliminate handshakes.

### Why does that affect the bars?

Extra rails and completion logic add gates and connections. Connections are not
directly counted in our cell-area metric, but they affect routing capacitance,
buffering and sizing, which can change the cells used. In the tested Balsa DR
mapping, some arithmetic operators also use state-holding evaluation networks.
Consequently, the area ratio is not simply "two wires means twice the area."

Bundled Balsa can use ordinary logic, mux and latch implementations, but pays
for protected acknowledgement delays. These provide conservative timing margins
needed by this physical target. Their cost is included in the area/power bars;
their length is not an intrinsic Balsa language requirement or a proved optimum.

**Concrete example:** the decision-tree active areas are **0.38872 mm² bundled
Balsa, 1.35584 mm² Balsa DR, and 0.42304 mm² FlaxC DR**. The two Balsa versions
use the same high-level source. That comparison includes their encoding and
target-template differences, not a change in the algorithm.

**Safe presentation claim:** "Bundled Balsa needs less data-validity/evaluation
hardware in these implementations, while depending on a timing margin."

**Avoid:** "Dual rail always costs twice as much," or "both DR flows provide
identical tolerance to arbitrary delays or bending." Their indication/settling
assumptions differ. We have not established equivalent physical robustness.

Evidence: [encoding and mapping mechanisms](REFERENCE-ANALYSIS.md#mechanisms-shared-across-circuits),
[bundled latch-timing margin](METHODOLOGY-AUDIT.md#another-inherited-fix-to-qualify-bundled-write-acknowledgement),
and [current decision-tree measurements](../published-results/current-comparison-2026-12-02/README.md).

## 2. Balsa DR and FlaxC DR build different logic and control

Encoding alone cannot explain their differences: both use dual rail. Their
expression evaluation, completion, state handling and mapped cell choices differ.

### Arithmetic/logic templates versus simplified Boolean networks

The **datapath** is the circuitry calculating values: additions, comparisons,
bit operations and multiplication. A Boolean network expresses such operations
using simple logical functions.

FlaxC constructs an **AND-Inverter Graph (AIG)**, a representation using AND
operations and inverted connections. It simplifies constants and shares
identical graph nodes within an expression site before mapping the graph to
dual-rail logic. This is not a claim of global optimization across all assignments.

Balsa constructs handshake components and maps them to operator templates.
Its tested DR target uses state-holding terms inside some computations. This
is a different evaluation method, not evidence that Balsa has no optimizations.
The downstream physical flow preserves asynchronous structures, so it does not
freely replace these with ordinary minimized Boolean logic.

A **Muller C-element** is a state-holding gate: its output becomes one when all
inputs are one, becomes zero when all are zero, and otherwise retains its prior
value. For example, after a two-input C-element reaches output one, the first
input returning to zero does not immediately lower its output; it waits for the
other input to return too. C2 and C3 mean two- and three-input C-elements.

In the decision tree, Balsa DR's **C3 implementations alone occupy 0.47136 mm²**,
or 34.8% of its active area. That exceeds the **entire FlaxC tree's 0.42304 mm²**.
This is a directly traced cost location, not a claim that deleting those gates
would preserve behavior. C-elements here also perform computation; they are not
all removable communication overhead. The 34.8% is C3-only for this circuit,
not an updated all-C-element fraction for all eight circuits.

Evidence: [decision-tree source/hierarchy/native-area trace](COMPLETION-ACROSS-CIRCUITS.md#decision-tree-computational-c3-templates-dominate-another-cost-location),
[DR versus DIMS evaluation](METHODOLOGY-AUDIT.md#same-source-indication-experiment-a-real-method-cost),
and [why preservation matters](METHODOLOGY-AUDIT.md#preserving-structure-is-an-inherited-policy-not-an-sdf-repair).

### Write-completion sharing and completion trees

A **write** stores a new value. Completion circuitry checks that the storage
has received the requested value before reporting "done." Balsa shares this
check through a variable interface; FlaxC constructs it per write site, meaning
per assignment location in the program, not per execution of a loop iteration.

Suppose initialization, clear, load and arithmetic-update code all write the
same state variable. In IIR, the generated state-write checks use **16 AND gates
in Balsa DR versus 48 in direct-field FlaxC**. The checks are shared differently.
Sharing requires selection/acknowledgement control, so those extra gates cannot
simply be removed without redesign and verification.

A **completion tree** combines individual "done" signals into "the whole word
is done." In the accumulator's 18-bit command, Balsa uses **nine mixed C2/C3
joins**, while FlaxC uses **17 C2 joins**. This particular comparison isolates
tree arity from multiple write sites. Total completion-tree differences elsewhere
also include sharing, selector state, reset implementations and cell sizing.

These mechanisms help explain why FlaxC can be larger on some smaller control
circuits even though its computational logic is smaller on the decision tree.
They do not establish a general Balsa advantage: pingpong has equal completion
AND counts, and other circuitry offsets individual component differences.

Evidence: [matched counter](COUNTER-WRITE-COMPLETION.md),
[IIR state-write trace](PHYSICAL-SOURCE-CONTROL-ANALYSIS.md#a-real-method-difference-remains-after-removing-copied-fields),
and [accumulator completion trees](PHYSICAL-SOURCE-CONTROL-ANALYSIS.md#write-completion-and-join-organization-explain-real-residual-costs).

### Copies and branch decisions add storage

A **field copy** stores part of an input command in another variable, such as
`sample = command.sample`. Reading the stable command field directly can avoid
that separate storage operation. A **selector** stores which branch of an
`if`/`else` decision should execute, keeping the choice stable during handshakes.

Our original FlaxC IIR/accumulator sources contained copies that the Balsa
sources did not. Verified source-only cleanup reduced FlaxC area **12.08% in
IIR and 15.10% in the accumulator**, with modeled-power reductions of **12.22%
and 15.73%**. The main area/power chart now uses these copy-free versions; original results are archived separately.
These are demonstrated source-description effects, not inevitable FlaxC costs.

After cleanup, FlaxC still retains four more logical selector bits in each of
those two circuits than Balsa. Their full isolated physical cost is unmeasured.
Both compilers can retain explicit source copies: the Balsa check demonstrated
additional Breeze variables, but did not physically measure their removal.

Evidence: [controlled source experiments](PHYSICAL-SOURCE-CONTROL-ANALYSIS.md),
[original source audit](SOURCE-ARTIFACT-AUDIT.md), and
[source links/variant results](../published-results/current-comparison-2026-12-02/README.md).

## 3. Multiplication architecture explains the largest response-time contrast

In the preset quadratic and dot circuits, Balsa reuses shift/add arithmetic
through eight runtime bit steps per multiplication. The loop itself is hardware:
it has registers holding intermediate values and control coordinating each step.
It is not a software multiplication executed by a processor.

FlaxC lowers `*` into shifted partial products and an addition network. Its
compiler loop builds gates; it is not a runtime loop in the generated circuit.
The addition chain still has propagation delay, but does not need the same
multiplier-bit loop/state/handshake sequence.

Think of reusing one calculator several times versus wiring together a chain
of calculators. Reuse can reduce arithmetic hardware, but adds intermediate
storage/control and repeated operations. Expansion adds arithmetic hardware
while avoiding that runtime loop. Neither automatically minimizes every metric.

| Preset | Balsa bundled typical response µs | Balsa DR µs | FlaxC DR µs |
|---|---:|---:|---:|
| Quadratic | 659.342 | 780.855 | 25.709 |
| Dot product | 2,588.558 | 3,263.917 | 333.618 |

These modeled observations are consistent with the architectural difference;
the entire time difference is not isolated to multiplication alone. Dot consumes
four operand pairs per result in all flows; FlaxC does not instantiate four
parallel lane multipliers in the source.

We also wrote an expanded Balsa multiplier expression. Bundled Balsa's dot
implementation qualified at **1.00712 mm² / 387.18 µW**, versus iterative
bundled Balsa's **0.83536 mm² / 342.74 µW**. Expanded bundled area rose 20.56%
even though logical variable bits fell from 150 to 62: added arithmetic/control
outweighed reduced storage/delays. The expanded DR layout failed DRC; no qualified
area/power values or routed response-time results are claimed for it. Neither
expanded version is substituted into the eight-circuit preset response chart.

**Safe claim:** "Our multiplier architectures differ, and the measured design
points reflect that tradeoff. Balsa is not inherently required to be iterative."
This Balsa compiler does not synthesize runtime `*`; the programmer must supply
the implementation. Matching architecture does not make the generated gate
networks, completion or indication guarantees identical.

Evidence and actual source programs:
[five-implementation dot comparison](../published-results/dot-multiplier-architecture-2026-12-02/README.md),
[architecture analysis](DOT-MULTIPLIER-ARCHITECTURE.md),
[quadratic Balsa](../designs/quadratic/quadratic.balsa),
[quadratic FlaxC](../designs/quadratic/quadratic.flx), and
[response observations](../published-results/response-times-2026-12-08/README.md).

## 4. Explain power using the technology/workload, not switching alone

**Dynamic power** is associated with switching activity. **Static power** is
current drawn while powered, including its dependence on the values held in
the circuit. Our library reports a static/leakage category; this is not simply
"power when the circuit is asleep."

Across the 24 selected implementations for these eight circuits, that category
is **99.4–99.9% of reported total power** for the declared workload. Fewer cells
can lower this current, but cell type, drive size and held state also matter.
More dual-rail transitions are therefore not the main explanation of the plotted
power differences in this study. This observation is not a universal claim
about CMOS or every asynchronous application.

For example, the decision tree is **155.49 µW bundled Balsa, 582.96 µW Balsa DR,
and 163.74 µW FlaxC DR** in the model. Its area and power ordering are consistent
with the traced template costs, but we have not isolated each template's power
through a separate intervention. Source cleanup in IIR/accumulator provides
stronger before/after evidence for a power change.

Required **load cells** also contribute. These are physical cells whose input
capacitance provides electrical loading required by the library, not useful
computation. In expanded bundled dot, modeled power increases 44.44 µW versus
the iterative version; 44.13 µW is static/leakage increase, with 33.87 µW of that
increase attributed to dedicated loads. That attribution is a model calculation,
not an independent analog experiment or proof that changing loads alone saves it.

Evidence: [exact power components](../published-results/current-comparison-2026-12-02/results.json),
[source-cleanup power attribution](PHYSICAL-SOURCE-CONTROL-ANALYSIS.md), and
[expanded-dot power budget](DOT-MULTIPLIER-ARCHITECTURE.md#why-the-bundled-area-increased-despite-less-storage).

## 5. Explain response time separately from area and power

The response chart measures **bench transaction start → output-valid**, not
one gate's delay and not a fixed number of clock cycles. Medians are taken over
each full correctness fixture; their operation/branch mixes differ by circuit.

Its duration contains input-supplier and protocol waits, including the declared
1,750 ns supplier wait. It ends before the current transaction's 100,000 ns
output-hold interval. Multiple inputs/handshakes can overlap or repeat, so
subtracting one fixed wait does not produce an isolated hardware computation time.

The routed SDF files model cell/interconnect timing. Negative values are clamped
to zero, while positive delays remain active. We replay typical/slow/fast models;
the corner can change ordering. For example, at the typical corner pingpong's
bundled/DR Balsa medians are **18.199/17.630 µs**: smaller area does not guarantee
shorter response. The full causes of smaller control-circuit response gaps have
not been individually isolated.

Balsa requests input data; FlaxC accepts pushed input data and acknowledges it
in these interfaces. The shared testbench adapter normalizes transactions, not
identical native hardware responsibilities. Extra selection, completion and
control steps can contribute time, but we have not measured their individual
latency contributions. Do not present the area accounting as a delay budget.

**IIR follow-up now provides direct sequencing evidence.** Across 64 matched
saved activity operations, Balsa starts the next outer operation before the
prior acknowledgement returns low; FlaxC waits for it to return low and also
performs a stored-selector handshake. In a clear operation with no arithmetic,
output-valid occurs at 14.994 µs for Balsa DR versus 37.483 µs for copy-free
FlaxC, with about 87% of the extra time accumulated before the clear branch
starts. This is traced compiler-generated control, not a proposed APR repair.
The result is specific to IIR: it does not establish the other five control
circuits' delay causes or isolated savings from removing one compiler feature.
See the [waveforms, phase budgets and source trace](IIR-RESPONSE-TIME-TRACE.md).
The 64-operation phase means are not a decomposition of full-fixture medians.

**Call this chart "modeled response time under clamped timing,"** rather than
qualified hardware delay, frequency or bending robustness.

Evidence: [metric, all corners and ranges](../published-results/response-times-2026-12-08/README.md),
[testbench/timing explanation](HOW-VERIFICATION-WORKS.md), and
[interface/indication limits](PHYSICAL-SOURCE-CONTROL-ANALYSIS.md#remaining-comparison-factors-and-next-experiments).

## Which example should I use while pointing at each bar group?

| Circuit | Most defensible explanation/example | Strength/remaining uncertainty |
|---|---|---|
| Threshold | Bundled target versus DR implementations; comparator/control/completion costs differ | Completion-AND inventory exists; complete physical-gap attribution is partial |
| IIR | After removing field copies: selectors and shared versus per-write completion | Verified source cleanup plus mapped component-cost tracing |
| Accumulator | After removing unused writes/copies: completion sharing and tree arity | Verified source cleanup plus mapped component-cost tracing |
| Counter | Shared completion interfaces, tree arity and source storage choices | Traced preset inventory plus separately labeled source-matched controls |
| Pingpong | A small two-module example; DR areas are close after correcting shared-flow artifacts | Flow/indication controls exist; remaining method and response-time gaps are not fully explained |
| Decision tree | Balsa DR's state-holding computational templates occupy substantial mapped area | Direct source/hierarchy/native-area trace; not a guaranteed removable cost |
| Quadratic | Iterative Balsa squaring versus native FlaxC multiplication | Architecture mismatch established; matched physical control remains deferred |
| Dot product | Iterative versus expanded multiplication, with separate expanded-Balsa controls | Expanded bundled qualifies; expanded DR is rejected; matched DR/DR physical control incomplete |

The [consolidated investigation table](../published-results/current-comparison-2026-12-02/README.md#what-the-investigations-establish)
links the detailed evidence. "Investigated" is not a claim that every gate,
microsecond or microwatt is causally explained. The deferred threshold/GCD/
quadratic investigations remain paused.

## What I would leave out of a two-minute explanation

- Do not list C2/C3 tree counts, every selector, or every APR debugging step.
  Use these as backup material if asked how the claims were established.
- Do not attribute FlaxC's original copied-field cost solely to its language;
  Balsa can also retain explicit copies. Distinguish source choices from methods.
- Do not explain all power differences by "more switching," or multiply the
  plotted power by response median to infer energy.
- Do not claim dual rail guarantees equivalent robustness across our flows,
  or that the response chart establishes an intrinsic compiler-speed ranking.
- The corrected plots already address major feedback-buffer/load artifacts.
  They are methodology lessons, not the headline method explanation of every
  remaining difference. Current C-elements are mapped gate combinations; a
  future custom FlaxC C-element is a separate, unmeasured technology change.

If challenged about fairness, say: **"We hold the declared library, tests and
within-circuit physical policies consistent, and we separate source, compiler,
mapping and flow effects where controls support it. Some boundaries—especially
indication, native interfaces and timing-model qualification—remain open."**

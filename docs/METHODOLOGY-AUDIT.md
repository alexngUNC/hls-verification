# Separating HLS differences from flow and source choices

Working investigation, December 1, 2026. The objective is to identify physical
differences attributable to **the methods used by Balsa and FlaxC**, rather than
accumulated synthesis/APR fixes or choices in our example programs. Neither a
common script nor matching output vectors alone isolates compiler efficiency.

## Evidence so far

| Contributor | Classification | What is established / next control |
|---|---|---|
| Automatic feedback-loop buffers surviving export | Confirmed shared-script artifact | Timing reports recreated buffers after cleanup. Explicit cuts prevent reinsertion. All three `pingpong` candidates pass full physical/replay/power gates; the area ordering of FlaxC and Balsa DR reverses. |
| Added loads for those buffers | Consequence of that artifact | Removing 96/202 buffers also removes exactly 96/202 load cells in Balsa DR/FlaxC `pingpong`. The other active-cell category has unchanged count and area. |
| Minimum output capacitance | Actual supplied library limit | The planner reads explicit `min_capacitance`, not an invented lower bound from lookup-table indices. Remaining electrical checks must still pass. |
| Number/type of dedicated load cells | Library interaction **and** our repair policy | The planner assumes zero wire capacitance, chooses smallest feasible input capacitance before area, retains early loads through sizing, then adds more. These choices are conservative implementation policies, not HLS requirements. Read-only screening below; no savings claimed yet. |
| Sixteen acknowledgement-delay cells per bundled variable | Real latch requirement; conservatively chosen target margin | The old mapped counter showed an enable pulse of about 1,130.6 ns against a 1,804.4 ns minimum. Some delay correction was necessary. The fixed length 16 is our technology adaptation, not a Balsa compiler requirement or a demonstrated minimum. Keep it protected until a separately qualified sensitivity experiment. |
| Port-path objective, fanout, external driver/load | Shared but chosen constraints | 75,000 ns path objective, fanout 8, and the fixed environment can affect sizing/buffering differently. They need controlled sensitivity experiments; they are not compiler characteristics or qualified performance requirements. |
| Power workload and dwell times | Verification/measurement environment | The synthetic serial workload waits 1,750 ns to supply requested data and holds valid output for 100,000 ns before acknowledgement. Identical logical vectors do not mean identical switching rate or state dwell. Current power is conditional on this environment; representative/fixed-arrival-rate sensitivities remain. |
| Placement density and routing convergence | Physical implementation policy | The FlaxC explicit-cut counter has one short at 50% utilization, even after a generic global cleanup. A 45% retry passes all gates and is recorded separately. Do not assign a density-change effect to the HLS method. |
| Hierarchy-based placement columns | Inherited layout/readability policy | `DO_GROUPS=1` creates visual columns from top-level hierarchy: one `raw` guide for Balsa pingpong versus two FlaxC process guides. This is not symmetric across compilers. The paired ungrouped experiment passes all three flows: both DR areas are unchanged; bundled area falls 0.59% while modeled power rises 2.60%. Guides do not explain the large pingpong gaps. See the [placement control](../published-results/placement-control-2026-12-01/README.md). |
| Preserving structural gates | Asynchronous implementation constraint plus optimization policy | Arbitrary feedback/Boolean optimization can break behavior. Preserving everything also retains source/template inefficiencies. Investigate safe changes before rail expansion or in qualified templates. |
| Balsa DR state-holding minterms versus FlaxC AL networks | Evidence of different circuit-generation methods | Visible in generated primitives before APR. Physical cost also depends on our technology decomposition; primitive counts alone are not a normalized gate-area comparison. |
| FlaxC `dr` versus `dims` evaluation | Different indication methods/assumptions | The pinned builder maps an AIG AND to AND/OR rails in `dr`, versus four C2 combination terms and an OR tree in `dims`. The same-source pingpong experiment passes both; mapped cells before optimization rise from 578 to 1,010. Its documentation gives `dr` an internal-settling assumption. Selected Balsa arithmetic templates use state-holding minterms; whole-circuit indication equivalence is not established. |
| Physical C-element/latch decompositions and drive choices | Technology mapping, not purely the compiler | The PDK lacks the future custom FlaxC C-element. Current decompositions and their reset semantics must be accounted for separately from how many state/control elements HLS requests. |
| Iterative Balsa multiplication versus FlaxC native `*` | Our source architecture choice | Cubic/dot/quadratic do not isolate language or compiler efficiency. Balsa need not be bit serial. Architecture-matched implementations are required. |
| Unused initialized state and field copies | Some source choices; possible missing compiler optimization | Remove or match source artifacts in named variants before calling their entire cost intrinsic to FlaxC. Trace surviving compiler-introduced temporaries separately. |

## Controlled result: pingpong

The source descriptions have the same three bytes of storage and the same
two-module send/receive sequence. Regenerated Balsa inputs differ from the
baseline only in their timestamp; FlaxC's generated input matches exactly.
Mapping, constraints, APR script, corner setup and loading policy are unchanged
for this comparison. Initial utilization remains 50%.

After the feedback correction, Balsa DR's **other active** category is
0.19344 mm², versus FlaxC's 0.19464 mm². This category excludes dedicated loads
and loop buffers. Thus nearly equal remaining mapped-cell area becomes total
areas of 0.30128 and 0.27944 mm² largely because dedicated loads occupy 0.10784
and 0.08480 mm² respectively. The residual total-area gap is principally a
technology/loading interaction in this example; it is not evidence of a large
general compiler-efficiency difference.

See [qualification and measured results](FEEDBACK-CUTS-QUALIFICATION.md). This
is finite routed functional verification under accepted negative-delay clamping,
with real cut-input gate-delay arcs retained in the routed SDF. It is not formal
or analog/timing/bending qualification.

## Loading policy: screening followed by a verified physical control

The new `flow/loading_audit.py` removes generated load inputs **from an in-memory
graph only**, then recomputes a plan using all three supplied pin-bound corners.
It does not alter the netlist, layout, or qualification evidence.

| Pingpong flow | Actual load cells / area, mm² | Fresh final-pin plan cells / area, mm² |
|---|---:|---:|
| Balsa bundled | 196 / 0.04352 | 176 / 0.04016 |
| Balsa DR | 488 / 0.10784 | 401 / 0.09440 |
| FlaxC DR | 441 / 0.08480 | 366 / 0.08480 |

The count reductions often combine two existing loads into one larger load.
FlaxC's planned area is unchanged despite 75 fewer load cells. Power does not
follow automatically from either count or area; cell family and duty state matter.

The audit also joins nominal SPEF nets through **physical instance/pin identities**,
because net labels change during flattening. It excludes coupling capacitance
from the minimum-load floor. All loaded nets join successfully. Nominal extracted
ground capacitance plus remaining receiver-pin lower bounds cover the nominal
minimum on 57/177 bundled-Balsa loaded nets, 185/401 Balsa DR nets and 187/366
FlaxC nets that would otherwise be underloaded without the added cells.

These are **screening candidates**, not removable-load certificates. The screen
uses nominal wire capacitance, holds the existing routing fixed, and does not
establish all-corner loading or what happens after rerouting. Wire branches routed
solely to dummy loads can disappear with those loads; their ground capacitance
cannot be assumed to remain as a minimum-load floor. A future physical candidate
must regenerate loading after final sizing/extraction and rerun physical checks,
three-corner replay and activity/power. No minimum-capacitance waiver is proposed.

The follow-up [physical loading control](../published-results/loading-control-2026-12-01/README.md)
now passes all three ungrouped pingpong flows. Rebuilding only owned dummy loads
after the same sizing reduces bundled area 2.08%, DR Balsa area 4.46%, and leaves
FlaxC area unchanged. Modeled power falls 3.64%, 17.51% and 26.03%, respectively.
Complete pre-removal sized pin/port graphs match their parents. All non-load
active-cell categories retain their counts and areas. This qualifies the
consolidation step on this circuit; it does **not** qualify extracted-wire-based
load removal or every preset.

The new `flow/load_power_audit.py` integrates verified VCD input duty and weights
actual nominal Liberty high/low leakage states. Reconstructed dummy-load leakage
falls 41.95067 → 16.88834 µW for Balsa DR and 49.02883 → 12.59258 µW for FlaxC;
remaining native leakage is nearly unchanged. In FlaxC, 75 pairs of 160 µm²
`INV_X4RL_T5` become single 320 µm² `INV_X1PC_T5` loads: equal area, very different
state leakage. The linked report gives a concrete capacitance and leakage example.
Thus counts, area and power need separate explanations. These are model-based
attributions, not measured device power.

The [stateful counter loading control](../published-results/counter-loading-control-2026-12-01/README.md)
also passes all three flows, with 1,181 commands at each routed corner. Non-load
area remains 0.19560 mm² for Balsa DR and 0.21704 mm² for FlaxC. The cell-type
difference table accounts for the full 0.02144 mm² gap; tracing each type back to
its logical primitive/controller owner remains necessary before assigning that
gap to a synthesis method rather than decomposition or sizing.

### A separate power-stimulus artifact: stateful prefix sampling

Preserving an ordered prefix avoids corrupting state history, but the first 64
counter vectors are **all loads**; counting starts at vector 402. The full
verification suite covers counting, but the old activity does not. Balsa bundled
self-update leaves the unselected up-count guard latch `raw/I15/I2/u` unwritten;
its `c42_d` remains X throughout the power window. Strict load leakage attribution
rejected that interval. Native 100% activity-net annotation is not proof of
representative operation coverage or known internal states.

This is our activity-workload construction, not a compiler correctness bug.
Old load-only estimates are preserved and explicitly labeled. A named balanced
fixture warms both directions/temporaries, then measures 16 loads, 24 up and
24 down operations with wraparound. `scripts/power-workload` reuses accepted
routed layouts, runs normal oracle/protocol/timing checks, writes separate power
directories and requires known dummy-load inputs for leakage reconstruction.
The [balanced follow-up](../published-results/counter-balanced-workload-2026-12-01/README.md)
passes all three flows and finds no unknown dummy-load input intervals after
warmup. Its power changes are modest (+1.43%, −0.02%, −1.95%); do not confuse
this effect with the much larger stale-load leakage artifact. No values are forced and no
native layout or compiler output changes to improve a power result.

## What would support a compiler-method claim

### Same-source indication experiment: a real method cost

FlaxC's pinned `build_netlist.cpp::site()` implements two distinct datapaths.
For each AIG AND, `dr` emits one AND and one OR for its true/false rails. `dims`
emits four two-input C-elements for input combinations and two OR2 cells for the
false-result tree. With the current four-gate C-element mapping, this adds
16 mapped cells per AIG AND. The unchanged pingpong source has 27 such nodes:
`27 × 16 = 432`, exactly the initial-mapping increase `1,010 − 578`.

Both styles have the same 24 register bits, source hash, interface, workload,
50% utilization and corrected physical policy. Both pass structural/native/
three-corner routed/activity gates. DR measures 0.27944 mm² / 139.93292 µW;
DIMS measures 0.50984 mm² / 280.12026 µW. Final active cells are 1,055 and 1,957.
The mapped expansion is a direct synthesis-method effect. The final physical
delta additionally includes induced sizing, buffering and loading.

The native routed inventories account for the entire 0.23040 mm² area increase:

| Routed category | DR cells / area, mm² | DIMS cells / area, mm² | Area increase, mm² |
|---|---:|---:|---:|
| C2 mapped gates | 300 / 0.09000 | 732 / 0.21960 | 0.12960 |
| Ordinary drive buffers | 36 / 0.01152 | 75 / 0.02400 | 0.01248 |
| Dedicated loads | 441 / 0.08480 | 872 / 0.17312 | 0.08832 |
| Remaining active category | 278 / 0.09312 | 278 / 0.09312 | 0 |

Thus 56.25% of this observed area delta is the added C-element gates, 5.42% is
ordinary buffering, and 38.33% is loading under the current policy. The ordinary
buffers are not the removed automatic loop-breaker artifact. Their need/cell
choice still depends on the declared fanout, sizing and physical constraints.
These percentages attribute **area**, not power or guaranteed savings after a
different mapping/loading policy.

The compiler documentation describes a settling assumption for internal
unacknowledged transitions in `dr`; its `dims` minterms acknowledge combinations.
Some Balsa dual-rail arithmetic templates similarly use state-holding minterms,
but Balsa also has operator-specific/carry templates rather than converting each
AIG AND independently. This is a concrete method/template distinction, not proof
that whole circuits have equivalent delay-insensitivity or bending tolerance.

The Balsa source confirms this beyond a cell-count inference:
`share/tech/example/balsa-cells.net` defines `DRAND2` with four C2 minterms and
one OR3 false-result gate. `share/tech/common/definitions.abs` defaults the
`logic` option to `unbal` (unbalanced output paths, not the two-gate FlaxC DR
implementation). FlaxC instead exposes only OR2 in its present abstract palette,
so its DIMS false tree uses two OR2 cells. Both the operator-level decomposition
and the available primitive palette contribute; neither is an APR-script accident.
Other Balsa logic options exist, but their physical cell support and whole-circuit
assumptions must be checked before treating them as qualified comparisons.

### Another inherited fix to qualify: bundled write acknowledgement

`flow/prepare.py` currently requests 16 physical delay cells per bundled variable
from `flow/backends/balsa/target.py`. This length originated in an observed latch
minimum-pulse-width failure, documented in the original lab investigation. It
was a correctness repair, not an arbitrary area optimization. However, its
conservative margin is not an intrinsic Balsa cost or an optimized matched-delay
implementation. It was chosen from a typical-corner failure and then checked by
finite routed regressions; a global minimum across designs, input timing and
bending has not been proved.

This also interacts with source style: the self-update Balsa counter has more
compiler-created variables and therefore 96 delay cells versus the original
scratch counter's 48. The extra 48 cells alone occupy 0.01920 mm². Do not assign
that entire source-profile area difference to data storage or dual/bundled rail
encoding. A future delay-length sweep must retain pulse-width/setup/hold checks
and all three routed corners; known failing or marginal lengths must stay failed.
The candidate feedback cleanup explicitly refuses to cut protected delay inputs.

### Concrete compiler trace: counter storage

The generated FlaxC counter has **22 register bits**: six command bits, four
value bits, four one-bit selectors (`_s0`, `_s1`, `_s2`, `_s4`), and two four-bit
temporaries (`_t3`, `_t5`). This is visible in the generated `// reg` annotations
and the compiler's `register_bits` statistic. One additional AL_SRL is control
state, so the total is 23 latch primitives, not 23 user-data bits.

The cause is traceable to the pinned compiler:

- `third_party/async-hls/flaxc/src/lower.cpp`, assignment rule L3: an assignment
  whose expression reads its destination becomes two assignments through a new
  temporary. `value = value + 1` and `value = value - 1` each allocate four bits.
- `buildCase` in the same file captures a two-way guard in a new one-bit selector
  before executing the chosen branch. The four `if` decisions allocate four bits.
- `flaxc/docs/04-lowering.md` explains their stability purpose: writing a register
  must not change a value still being evaluated; a branch decision must remain
  stable for its handshake.

This is evidence of a **compiler lowering method**, not an APR artifact. However,
the eight temporary bits also depend on our source shape: Balsa computes into
`tmp.data` from a separate `count_reg`, then outputs and updates in parallel.
Its source therefore already supplies scratch storage and avoids that particular
self-update pattern. We must test a FlaxC source using the same scratch/output
schedule before assigning those eight bits to an unavoidable compiler penalty.
The safe optimization question is temporary sharing and stable evaluation, not
deleting registers from a generated netlist.

The explicit source experiment
`designs/count10b/variants/shared-command.flx` adopts Balsa's command scratch and
parallel output/update schedule. It compiles to **14 register bits**, retaining
the same ten user bits and four branch selectors while eliminating the eight
self-update temporaries. Its 1,181 structural vectors pass. Physical qualification
uses the same 45% profile as the accepted original FlaxC counter. Because this
variant changes both storage use and output/update scheduling, any measured
physical delta belongs to that combined source architecture; it is not an
isolated measurement of eight latch bits or a compiler-code change.

A reverse source experiment, `designs/count10b/variants/self-update.balsa`,
expresses explicit initialization and sequential self-update/output like the
original FlaxC source. Both encodings pass the full physical/routed/power pipeline
at 45% utilization. Its Breeze
contains **20 variable bits**: ten user bits, two one-bit `guard` variables and
two four-bit `aux:count_reg` variables. **Balsa also inserts the eight self-update
temporary bits.** Comparing FlaxC's 22 bits directly with the original scratch-style
Balsa's ten would therefore conflate source architecture and compiler method.

The narrower compiler difference is guard buffering. In Balsa
`src/balsa-c/commands.c`, `VariableParallelAccessConflictInAccessList` determines
whether branch actions conflict with the expression's accesses. Disjoint cases
use a fetch; conflicting cases call `PlaceActiveBuffer` for a `guard` variable.
The assignment handler uses the same conflict analysis to create `aux:` storage
for self-updates. In the sequential counter, only the two value-comparison guards
need buffering; command mode/direction stay unchanged during their branches.
FlaxC `buildCase` instead allocates a selector unconditionally for each two-way
`if`, yielding four selector bits. This is a traced compiler-method difference,
though its isolated physical cost has not been measured.

### Mapping cost can cancel a register-count difference

FlaxC's `site()` builder is bit precise on reads: it recursively visits reachable
AIG inputs and gates the referenced register bit (`nd.bit`). A masked guard does
not automatically read and complete every bit of the packed command. That
hypothesis does not explain the counter gap. Balsa's source can update record
fields independently; the FlaxC scratch variant instead overwrites the whole
command after consuming its control bits. This distinction remains part of the
source/access-granularity control, not a proof of equivalent internal state.

The current X1 technology decompositions and nominal Liberty areas give these
**unsized mapped costs**, before synthesis buffering, sizing, loading or routing:

| Template | Mapped area, µm² |
|---|---:|
| Balsa ordinary C2: OR2 + AND2 + AOI21 + INV | 1,520 |
| FlaxC resettable C2: OR2 + AND2 + AOI21 + NOR2 | 1,520 |
| Balsa reset DR storage bit: reset INV + OAI21 + NOR3 | 880 |
| FlaxC INIT=0 SRL bit: NOR2 + NOR3 + INV | 800 |

Consequently the **20 Balsa variable bits and 22 FlaxC register bits in the
sequential-source experiment each account for 17,600 µm² of unsized data/guard
storage mapping**. The separate FlaxC startup control latch and all surrounding
control/evaluation gates are excluded from that calculation. A real compiler
register-count difference therefore does not by itself establish an area gap.

Drive labels also do not imply conventional monotonic area scaling in this
library: AND2_X1RL occupies 480 µm² while AND2_X2RL occupies 400 µm²; INV_X1RL is
240 µm² while INV_X2RL is 160 µm². These are supplied cell areas, not inferred
transistor sizes. The sizing policy and resulting cell mix can change area and
power independently of logical gate count. Final routed inventories, not this
unsized calculation, remain the source for measured layout area.

The FlaxC scratch/parallel variant now passes all physical and routed gates at
45% utilization: area 0.28032 versus 0.30664 mm² and modeled power 133.56071 versus
147.04402 µW for its original source under the same flow/profile. This measures
the combined source-architecture change, not the cost of a single compiler rule.

Both compiler repositories remain unchanged. Source overrides are explicit CLI options, frozen by path/hash
in the run manifest, and checked with the existing preset contract and oracle.

### Controls for the next experiments

- Match source architecture, storage lifetime, initialization and send/update
  scheduling. For example, the counter sources currently differ in explicit
  initialization and in parallel output/update versus sequential update/output.
- Record the HLS-boundary primitive/storage inventory before physical optimization,
  and the technology-mapped inventory before and after sizing/buffering/loading.
- Separate compiler/template demand from the chosen physical implementation of
  each primitive. Explain C2 versus C3, reset, storage and arithmetic costs.
- Fix PDK, environment, utilization, routing policy and checked workloads, then
  vary one factor at a time. Keep failed runs; do not select layouts by best QoR.
- Check sensitivity to inherited timing/fanout constraints and loading policy on
  small matched circuits before applying changes to large designs.
- Report measured layout area and modeled power separately from predicted savings
  and unqualified latency/energy observations. Preserve the historical baseline.

## Next work

1. Completed: matched counter source controls at 45% for all flows, and same-source
   FlaxC DR/DIMS pingpong at 50%. See the curated results linked below.
2. New synthesis runs emit text elaboration inventories before optimization.
   A read-only attempt to restore an older native database failed because it
   refers to deleted tmpfs library/LEF paths. It returned process exit zero but
   did not restore a design; no restored inventory was accepted. Existing logs
   provide preserved-instance counts. Native restart relocation remains a tooling
   limitation, independent of the accepted fresh synthesis/layout results.
3. Test a general final-loading policy and objective sensitivity on small matched
   circuits, with full gates, before revising the eleven-circuit comparison.
4. Qualify bundled acknowledgement-delay margins as a separate experiment; do
   not remove a real pulse-width requirement to improve a metric.
5. Then compare architecture-matched arithmetic and source cleanup variants.

The unsuccessful optional global-routing-cleanup experiment is retained only
in its failed sandbox. Its knob and code were removed from the maintained flow.
The separate placement-policy option passes all three pingpong flows; it disables
visual hierarchy guides. The paired control finds no large area effect here. No new repair is
retained merely because it was tried. Reset, loading and latch-delay protections
remain until a qualified replacement satisfies their actual constraints.

Curated [tables, plots and reproduction commands](../published-results/methodology-2026-12-01/README.md)
cover ten controlled accepted cases. The older eleven-circuit table is preserved
as a historical implementation study, not an intrinsic compiler ranking.


## Counter completion ownership follow-up

The [all-drive counter audit](COUNTER-WRITE-COMPLETION.md) locates the AND costs:
Balsa DR / FlaxC gated reads 72/68, write completion 40/72, operator/expression
ANDs 12/30, other control/output 7/38, C-element ANDs 79/55. Total 210/263.
Balsa's stored-bit AO22 acknowledgement is shared through its variable interface;
FlaxC's `write(var,d)` emits equality/completion per write site. Those comparator
ANDs alone contribute 0.01280 mm² more native area in this matched FlaxC example.
Any sharing optimization needs caller-specific ack routing and exclusivity
reasoning. This is an architectural method choice, not a functional defect or
proof of an equally large achievable saving. The earlier ownership split had
filtered X2RL and omitted six X1RL cells; only the role attribution changed,
not the native family totals, areas or verification results.


### Preserving structure is an inherited policy, not an SDF repair

The pinned async-hls Genus script already sets every elaborated leaf to
`preserve size_ok`; the shared flow applies the same rule to both targets.
It protects feedback/handshake topology while permitting resizing. It is still
an implementation policy: front-end simplifications before structural lowering
are retained differently by different backends, and the downstream tool cannot
freely minimize them. The [decision-tree trace](COMPLETION-ACROSS-CIRCUITS.md)
shows a concrete cost location in Balsa's constant-comparator templates.
Do not call the whole resulting gap intrinsic to a language, and do not remove
preservation wholesale without qualifying the asynchronous transformation.

# Source-controlled physical differences — 2 December 2026

Documentation/results are available in this checkout; native experiment commands
use the research branch. See [snapshot and execution scope](RESEARCH-REPORT-SNAPSHOT.md).

All nine IIR/accumulator controls independently qualify. They separate
source-description effects from remaining compiler/template and mapping costs. The
original presets and both compiler repositories are unchanged. All comparisons
below use the same corrected feedback/loading/placement policies, 50% density,
library views, oracle fixtures and covered nominal activity. Negative-delay
clamping is accepted; indication/settling assumptions still differ across flows.

## IIR: most of the original area gap was authored field copies

All four rows independently pass native physical/electrical and graph/load
checks, 4,737 expected transactions at each routed corner, and covered nominal
power with known load-input states. [Final evidence and figures](../published-results/source-copy-physical-2026-12-02/README.md).

| Implementation | Before constraints: cells / mm² | Routed cells / mm² | Modeled µW |
|---|---:|---:|---:|
| Balsa bundled, preset | 246 / 0.12128 | 496 / 0.15928 | 88.07262 |
| Balsa DR, preset | 808 / 0.32408 | 1,443 / 0.40440 | 179.78143 |
| FlaxC DR, copied fields | 965 / 0.39560 | 1,608 / 0.47152 | 184.53887 |
| FlaxC DR, direct fields | 835 / 0.34504 | 1,402 / 0.41456 | 161.99618 |

- The only FlaxC source intervention removes the eight-bit sample and two-bit
  mode copies; it reads the stable received command directly. Nine-bit sum,
  state update, output ordering, interface and full fixture remain unchanged.
- Register bits fall 41→31; datapath AIG AND-node count stays 75. Ten fewer
  authored storage bits remove associated read/write/control hardware.
- Native mapped area falls **12.78% before timing constraints/APR**. Routed area
  falls **12.08%**, modeled workload power **12.22%**. This cannot be explained
  solely by a routing-script change: the source intervention already changes
  hardware before that stage, with the physical policies held fixed.
- FlaxC's area excess over Balsa DR falls **16.60%→2.51%**. Removing field copies
  accounts for **84.86% of that original area gap in this experiment**. This is
  not a statement that 85% of every FlaxC/Balsa difference is source overhead.
- FlaxC direct-field modeled power is **9.89% below Balsa DR**, despite remaining
  slightly larger in area. Area and power rankings need not agree.

### Hardware and loading account for the observed area change

- Routed area decreases by 0.05696 mm²: 0.04224 mm² from other active cells and
  0.01472 mm² from dedicated loads. Load counts fall 601→529. The same load rule
  is applied to both circuits; fewer required loads are a consequence of the
  changed hardware topology, not another load-policy repair.
- Before-constraint area decreases by 0.05056 mm². It cannot simply be added to
  the later load reduction: subsequent sizing and other physical changes also
  affect the final non-load area. The routed partition above is additive;
  comparisons between optimization stages are not an additive causal budget.
- The 22.54269 µW modeled-power reduction is almost entirely leakage: leakage
  drops 22.51100 µW, dynamic power 0.03169 µW. Dedicated-load leakage accounts
  for 3.08369 µW of that leakage decrease; other-cell leakage accounts for the
  remaining 19.42731 µW. Both models use the same 64-operation synthetic workload
  after warmup, not representative application or peak activity.

### A real method difference remains after removing copied fields

[Native AND-role accounting](../published-results/source-copy-progress-2026-12-02/and-role-evidence.json)
binds generated hierarchy/comments and native inventory hashes, across all AND2
drive strengths. It locates costs rather than predicting an optimization saving.

| AND2 role | Balsa DR | FlaxC copied fields | FlaxC direct fields |
|---|---:|---:|---:|
| Gated data reads | 84 | 104 | 84 |
| Stored-data write completion | 54 | 114 | 94 |

- Balsa shares write completion through each variable interface: request ten
  bits contributes 20 ANDs, state eight bits 16, half-sum nine bits 18.
- Direct FlaxC still builds completion per write site. State initialization
  contributes eight ANDs, clear eight, load 16 and update 16: 48 total for state,
  versus Balsa's shared 16. Command receipt contributes 20 and sum write 18.
- Four compiler-generated selector bits add eight completion ANDs. Thus the
  remaining difference of **40 AND gates in completion checks** comprises
  32 from state write-site handling and eight from selector storage. Removing copied-field writes
  explains the earlier 114→94 reduction, but does not remove this method choice.
- The extra 40 ANDs occupy 0.01600 mm² in these native inventories. That exceeds
  the net 0.01016 mm² total-area residual because other components offset costs.
  It is not an isolated saving available by deleting gates.
- Four generated selector bits remain beyond Balsa's 27 logical-variable bits
  (31 FlaxC versus 27 Balsa). Completion/storage templates, sizing and dedicated
  loads are also different. Do not assign the entire residual to those four bits.

### Implications and possible improvements

- Prefer direct stable command-field access in the examples. A compiler dead-
  store/copy-propagation optimization could make equivalent source choices
  automatic, but the measured preset overhead was not an inevitable language cost.
- Consider selective guard capture when a stability analysis proves the guard
  inputs are not changed during the branch. Selector storage is a conservative
  implementation choice, not a demonstrated correctness bug.
- Investigate sharing completion across provably exclusive writes, with input
  selection and per-caller acknowledgements. The per-site gates cannot simply
  be removed; return-to-zero, stall and initialization behavior must survive.
- Computational templates have different indication properties. Optimizing
  constant inputs or templates requires an asynchronous protocol argument;
  arbitrary Boolean optimization by the physical tool may be unsafe. Current
  template costs are not proved irreducible costs of either language.
- Bundled Balsa retains the existing conservative write-acknowledgement delay
  margin, another target-engineering cost. This experiment did not optimize it.

## Accumulator: unused writes and field copies explain much of the gap

All five rows independently pass 1,153 expected transactions at every routed
corner and the same native/covered-power qualification as IIR.

| Implementation | Before constraints: cells / mm² | Routed cells / mm² | Modeled µW |
|---|---:|---:|---:|
| Balsa bundled, preset | 289 / 0.15696 | 595 / 0.20344 | 128.50536 |
| Balsa DR, preset | 982 / 0.39456 | 1,758 / 0.48424 | 216.45277 |
| FlaxC DR, original copies | 1,375 / 0.55232 | 2,296 / 0.66016 | 266.20128 |
| FlaxC DR, remove unused b write | 1,274 / 0.51288 | 2,142 / 0.61776 | 247.20371 |
| FlaxC DR, direct command fields | 1,144 / 0.46232 | 1,935 / 0.56048 | 224.32360 |

- Removing only the private b copy saves **6.42% routed area / 7.14% modeled
  power**. Incoming commands remain 18 bits, including the ignored b field;
  the channel contract and complete input handshake are unchanged.
- Removing all private field copies saves **15.10% area / 15.73% power** versus
  the preset. Register bits fall 72→64→54, with four selector bits and the
  eight-bit self-update snapshot retained in the direct version.
- This removes **56.66%** of the previous area gap to Balsa DR. FlaxC's remaining
  area excess falls 36.33%→15.74%; modeled power remains 3.64% above Balsa DR.
- Removing a and op after b removes the same **130 mapped cells / 0.05056 mm²
  before constraints** as the eight-bit sample/two-bit mode copies in IIR.
  This replicated effect follows the source template, not a routing accident.
- Of the total 0.09968 mm² area decrease, 0.07328 is other active-cell area and
  0.02640 dedicated loads. Load counts fall 848→791→719. The rule is unchanged;
  topology changes alter the number of loads needed by that rule.
- Power drops 41.87768 µW: 41.84282 leakage and 0.03485 dynamic. Dedicated-load
  leakage accounts for 6.13922 µW of the leakage drop, other-cell leakage
  35.70360 µW. These are model attributions, not independent analog measurements.

### Write completion and join organization explain real residual costs

Both methods acknowledge a write after the storage matches the requested word.
Balsa shares this check through a variable interface. FlaxC builds a check and
completion tree per source write site. The [native cost audit](../published-results/source-copy-physical-2026-12-02/cost-analysis/costs.json)
binds topology, word acknowledgements, physical cells and source/inventory hashes.

| Completion AND ownership | Balsa DR | FlaxC direct |
|---|---:|---:|
| Received command | 36 | 36 |
| State writes | 16 shared | 48 across initialization, clear, load, add |
| Self-update snapshot | 16 | 16 |
| Answer writes | 32 | 24 |
| Captured selector | 0 | 8 |
| **Total** | **100** | **132** |

FlaxC saves comparisons on the constant upper answer bits, while Balsa's generic
variable interface retains two ANDs per bit. This offsets part of FlaxC's
per-write-site and selector costs. The actual completion-AND areas differ by
0.01216 mm²; counts alone miss two larger Balsa answer cells.

| Join ownership | Balsa DR | FlaxC direct |
|---|---:|---:|
| Command, 18 bits | 9 mixed C2/C3 | 17 C2 |
| State, 8 bits | 4 shared | 28 C2 across four sites |
| Answer, 16 bits | 9 mixed C2/C3 | 15 C2 |
| Snapshot, 8 bits | 4 mixed C2/C3 | 7 C2 |
| Selector, 4 bits | 0 | 3 C2 |
| **Total** | **26** | **70** |

The audit follows the Balsa tree from each stored-bit acknowledgement to the
variable write acknowledgement, and validates the FlaxC binary trees. Actual
Balsa tree shapes are reported, not an assumed optimal fan-in formula. The
native join areas are **0.02912 / 0.08400 mm²** (Balsa / FlaxC). Sharing and tree
arity are compiler/template choices visible before APR. Native reset-cell
implementation and sizing also affect their costs.

## The remaining area budgets close, but are not optimization promises

The following signed partition is **FlaxC direct minus Balsa DR** in mm².
Membership is checked against native cell identities: no gate belongs to two
categories, and the groups sum to the independently qualified active area.

| Disjoint group | IIR difference | Accumulator difference |
|---|---:|---:|
| Completion-comparison ANDs | +0.01600 | +0.01216 |
| Completion joins | +0.04080 | +0.05488 |
| Dedicated loads | −0.01056 | +0.01184 |
| Other active cells | −0.03608 | −0.00264 |
| **Total area difference** | **+0.01016** | **+0.07624** |

[Machine-readable partition](../published-results/source-copy-physical-2026-12-02/cost-analysis/area-partition.csv)
and [figure](../published-results/source-copy-physical-2026-12-02/figures/04_residual_area_components.png).
IIR has 48 FlaxC completion joins versus 15 Balsa joins; other hardware offsets
much of that cost. The accumulator's positive completion costs have much less
net offset elsewhere. The other-cell group remains broad; closing the sum is not a full semantic
attribution of every cell. This is a descriptive inventory budget, not a causal
claim that deleting these gates saves those amounts: selection, acknowledgement
routing, loading, reset behavior and sizing interact.

Cell counts alone are insufficient. Direct FlaxC IIR has **1,402 cells versus
Balsa DR's 1,443**, yet occupies slightly more area. Cell mix/sizing matter;
state-dependent leakage and workload also prevent deriving power from area alone.

## Remaining comparison factors and next experiments

1. **Input protocol is not identical.** In these generated designs, Balsa has
   a native input request and the supplier responds with dual-rail data. FlaxC
   accepts pushed dual-rail data and returns acknowledgement. The testbench's
   adapter produces a synthetic supplier request from `start && !ack` for FlaxC;
   Balsa's native request drives it directly. See [adapter code](../flow/verify.py).
   The adapter is outside the mapped DUT. Thus tests equalize transactions and
   expected results, not native hardware responsibilities or pin waveforms.
   A protocol-normalized comparison needs supported port-mode choices or an
   explicit bridge whose area/power is counted. Do not subtract input gates and
   assume equivalence; early arrival/stall behavior must remain valid.
2. **Template preservation still needs qualification as an optimization boundary.**
   FlaxC performs AIG simplification before physical synthesis; Balsa emits
   explicit state-holding computational templates. The common flow conservatively
   preserves asynchronous structure. We have not proved every retained constant
   term irreducible, nor qualified a relaxed preservation policy. Audit provably
   constant cones and protocol-safe template specialization before changing
   feedback protection; arbitrary Boolean optimization can break indication.
3. **Completion sharing and guard stability are compiler optimization candidates.**
   Analyze exclusive writes, input selection, per-caller acknowledgements and
   stable guard inputs. These are synthesis-strategy improvements, not diagnosed
   functional bugs. Component costs above are not predicted net savings.
4. **Arithmetic architecture remains unmatched elsewhere.** Dot product,
   quadratic and cubic still compare explicit Balsa iterative helpers with
   FlaxC native multiplication. A same-architecture control is needed before
   assigning their whole gaps to a language or compiler.
5. **Custom C-element is a separate technology intervention.** These FlaxC runs
   still use decomposed standard cells: IIR preset/direct contain 84/74 C2s;
   accumulator preset/no-b/direct 131/123/113. A new custom cell would affect
   them, but its reset semantics, RTL/Liberty/LEF and physical/power behavior
   must qualify. It is intended for FlaxC only. Replacing four cells by one also
   changes the meaning of raw cell counts; compare characterized area/power,
   not merely primitive counts. Higher-arity tree choices must be reconsidered
   with the actual new C2 cost.
6. **Broader flow coverage remains distinct.** The six load-reconciliation
   controls qualify, but original Balsa DR ALU/cubic route violations and FlaxC
   cubic dangling wires remain outside these experiments. No original failed
   row was turned green. The historical reference remains 28/33.

## Reproduce the accounting without new EDA

```bash
python3 flow/completion_tree_audit.py RUN_DIRECTORY --output runs/new-tree-audit
python3 flow/completion_cost_report.py runs/source-copy-physical-collection-20261202 \
  --output runs/new-cost-accounting
```

The topology audit deliberately rejects unsupported multi-procedure Breeze
scope and malformed trees, rather than guessing ownership. Six topology/area-
partition regressions passed; actual native inventories for seven qualified DR
profiles were audited. The full matrix, source/physical policies and collection
commands are in [the protocol](SOURCE-COPY-CONTROLS.md).

All nine controls are complete and independently accepted; no study/native EDA
job remains running. The old AFS timeout and checker failures are retained. No
compiler repository or original preset was modified for these source controls.

# Why the physical characteristics differ between HLS flows

For the concise overview, see [physical differences summary](PHYSICAL-DIFFERENCES-SUMMARY.md).
The [December 1 follow-up](FEEDBACK-BUFFER-INVESTIGATION.md) isolates feedback-buffer
reinsertion during timing reporting in all three `pingpong` flows and during
FlaxC SDF export. Reference measurements below remain unchanged.

This explains the selected study of 11 circuits using source architecture, expanded primitive counts, the exact routed cell inventory and reported modeled-power components. It distinguishes direct accounting from causal hypotheses. It launches no new EDA jobs. Incomplete implementations have no inferred physical measurements.

## What these results establish

- Functional PASS requires the saved independent oracle and protocol/output/stability/timeout checks. Publishing a complete physical comparison additionally requires native physical/electrical checks, three-corner routed replay and checked activity/power. Finite tests are not formal proof.
- Negative-delay clamping is accepted. Power is a nominal 1.50 V / 25 C Liberty/extracted-RC estimate; timing/energy observations inherit that model. These are not measured silicon power, qualified speed, bending tolerance, or tapeout signoff.
- Active-cell area includes logic, reset, storage, completion, buffers, ties, required loads and protected delays. Fillers are excluded. Core/die area includes floorplan space and is reported separately in comparison.csv.
- All new November 27 layouts start at 50% utilization. The November 25 cohort contains recorded 50%/70% profiles. Placement/routing and sizing can therefore contribute to differences; this is not a controlled compiler-only experiment.
- Same vectors do not imply identical activity per second: this is serial closed-loop service. The routed bench waits 1,750 ns before supplying requested data, gives it 2 ns setup, and holds each valid output for 100,000 ns before acknowledgement. Those common environment waits are included in the power/energy observation window; modeled energy is not isolated arithmetic energy. Two warm-up operations are excluded, with 62 measured operations. Stateful workloads retain their history.
- Area accounting proves how much a cell category contributes. It does not prove the savings after redesign, remapping or rerouting. Aggregate power reports do not isolate power by arithmetic block, C-element or register; claims about those individual contributions remain hypotheses.

## Mechanisms shared across circuits

- **Encoding:** bundled Balsa carries each data bit on one wire with separate handshake/control and protected write-acknowledgement delays. DR carries true/false rails and spacer/valid transitions, with evaluation/completion hardware. Twice the wires does not imply exactly twice the area or power.
- **Installed Balsa optimization configuration:** the selected configurations record Espresso unavailable, and the local toolchain is documented as using a passthrough fallback. These results characterize that installation, not an established fully optimized Balsa configuration. The effect of enabling Boolean minimization has not been isolated; it must not be blamed for a particular C3 count without a controlled rerun.
- **DR implementations differ:** Balsa example/dual_b uses state-holding minterms in some arithmetic/logic cells. For example its three-input dual-rail function contains eight C3 instances. FlaxC uses AL_* networks with separate C2/SR-latch templates. C-elements can implement data evaluation as well as completion; their counts are not all removable protocol overhead.
- **Mapping:** both flows use the same standard-cell library, but current C-elements are four-gate feedback structures and state latches use their own gates. Asynchronous structure is preserved for correctness, so synchronous-style Boolean restructuring cannot be applied blindly. Safe simplification should happen before expansion or within qualified templates.
- **Genus loop handling contributes real area:** physical inventories contain mapped CLKBUF cells with names beginning cdn_loop_breaker, already present in the synthesis netlist before APR. They are counted separately below. The common script calls remove_cdn_loop_breaker inside catch, but the existence of that call does not prove all real mapped buffers were removed. These cells are a synthesis/loop-handling contribution, not automatically an intrinsic cost of an HLS language. Investigate when they arise and whether qualified feedback cuts or loop handling can avoid them; do not delete feedback-path buffers by name without verifying asynchronous behavior.
- **Optimization policy and primitive palette:** the handoff is already structural/technology mapped; the common Genus flow preserves asynchronous cells and primarily resolves aliases, sizes and buffers. It does not freely resynthesize both designs from a common behavioral multiplier. Balsa bundled data can use dedicated XOR, mux and latch cells, while the present FlaxC mapping exposes its AL_AND2/OR2/NOR2/INV/C2/SRL palette. These template choices survive into the physical inventory. The shared 75,000 ns port-path optimization objective also affects sizing; it is not a demonstrated clock period or achieved delay.
- **Technology loading:** dedicated inverter-input loads satisfy the library loading domain. They are physical cells, not useful Boolean computation. Reducing a load count by violating minimum capacitance is not an optimization. Logic restructuring or a different characterized cell can change the required loads.
- **Power:** the model is dominated by its leakage/static category for these workloads. Resistive-load TFT logic has state-dependent static current; more cells, different cell types/drive sizes and different dwell states can change power. Dynamic power and wire capacitance still matter, but transistor count or area alone cannot predict total power.
- **Energy:** E/op = average power × observation time / operations. A shared iterative implementation can use less area and average power yet spend longer per result, increasing modeled energy. No qualified latency/throughput comparison is claimed.
- **Source architecture:** quadratic, cubic and dot use explicit iterative Balsa arithmetic versus native FlaxC multiplication. Balsa does not inherently require bit serialization; an unrolled supported-operation network could be described. Architecture-matched variants are needed for compiler-efficiency claims.

![Measured area contributions by flow](../published-results/plots/07_area_drivers.png)

Bars contain accepted measurements only; missing designs/flows are pending. C-element area is direct mapped gates, with Genus loop-named buffers counted separately. This is area accounting, not power attribution or predicted savings.

## Per-circuit analysis

### cubic

- Both evaluate the same unsigned polynomial in Horner form from five byte inputs and return an exact 32-bit result. Balsa describes three Horner steps using a shared iterative multiply/add helper; FlaxC writes three native multiplication operators in one Horner expression. Reusing hardware trades datapath area for additional iterations, state and handshakes.
- Balsa DR applies dual-rail evaluation to that iterative architecture: arithmetic, state updates and loop control acquire valid/spacer behavior. FlaxC uses a different arithmetic/control network. A smaller Balsa bundled implementation cannot establish that one compiler synthesizes the same multiplier more efficiently.
- FlaxC improvement experiment: add an explicit shared/iterative arithmetic option and compare it with native multiplication under identical interfaces and workloads. Horner form is already used in both sources. A concrete width experiment is to bound its successive intermediate results to 16 bits (maximum 65,280), 24 bits (16,646,655), then 32 bits (4,244,897,280), instead of treating every intermediate as unrestricted 32-bit data. Preserve exact arithmetic and check whether the compiler already removes the corresponding constant high rails.

Verified implementation statistics; power and energy are modeled (a dash means unavailable):

| Flow | Active cells | Area mm² | Model average µW | Static share | Model nJ/op |
| --- | ---: | ---: | ---: | ---: | ---: |
| Balsa bundled | 3998 | 1.37352 | 591.527 | 99.7162% | 1134.45 |
| Balsa DR | 25425 | 7.36424 | 4197.62 | 99.8906% | 12283.5 |
| FlaxC | 14351 | 4.78592 | 1883.01 | 99.8104% | 285.495 |

Direct area decomposition (mm²; inserted loads/buffers outside a primitive are not charged to that primitive):

| Flow | C-element gates | Storage gates | Other logic/buffers | Dedicated loads | Protected delays | Genus loop buffers | Ties |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Balsa bundled | 0.03008 | 0.27 | 0.5016 | 0.37856 | 0.096 | 0.07264 | 0.02464 |
| Balsa DR | 1.22952 | 0.0928 | 1.52616 | 3.05712 | 0 | 1.43872 | 0.01992 |
| FlaxC | 0.15344 | 0.0256 | 3.28608 | 1.2648 | 0 | 0.056 | 0 |

Expanded logical primitives before physical synthesis (C3 also includes data-evaluation terms):

| Flow | C2 + reset C2 | C3 | Asymmetric C | SR/data/storage primitives |
| --- | ---: | ---: | ---: | ---: |
| Balsa bundled | 17 | 1 | 22 | 237 |
| Balsa DR | 174 | 914 | 22 | 232 |
| FlaxC | 121 | 0 | 0 | 40 |

Generated FlaxC register-bit labels: x: 8, a: 8, b: 8, c: 8, d: 8. Names beginning with an underscore are compiler temporaries/control state. These are logical bit-register annotations, not post-route flop counts. Any copy elimination must preserve sequencing and handshakes.


What the measured differences support:

- Balsa bundled: 0.287× FlaxC area = 0.279× cell count × 1.030× mean cell area. Average power 0.314×, modeled energy 3.974×; implied model observation time/op 12.649×.
- Largest contributors to Balsa bundled minus FlaxC area: Other logic/buffers -2.78448 mm², Dedicated loads -0.88624 mm², Storage mapped gates +0.2444 mm², C-element mapped gates -0.12336 mm². These are measured category differences; the full decomposition includes the remaining categories.
- Balsa DR: 1.539× FlaxC area = 1.772× cell count × 0.869× mean cell area. Average power 2.229×, modeled energy 43.025×; implied model observation time/op 19.301×.
- Largest contributors to Balsa DR minus FlaxC area: Dedicated loads +1.79232 mm², Other logic/buffers -1.75992 mm², Genus loop-named buffers +1.38272 mm², C-element mapped gates +1.07608 mm². These are measured category differences; the full decomposition includes the remaining categories.
- FlaxC c-element mapped gates occupy 3.21% of active area (484 cells). This is a measured cost category, not a predicted percentage improvement.
- FlaxC storage mapped gates occupy 0.53% of active area (120 cells). This is a measured cost category, not a predicted percentage improvement.
- FlaxC dedicated loads occupy 26.43% of active area (5339 cells). This is a measured cost category, not a predicted percentage improvement.
- FlaxC genus loop-named buffers occupy 1.17% of active area (175 cells). This is a measured cost category, not a predicted percentage improvement.

### alu8

- The operation set is matched: add, unsigned absolute difference, XOR and minimum. Balsa and FlaxC still lower nested branches, operand registers, arithmetic widths and output selection into different networks. The 16-bit result carries byte-valued results for several operations; add only needs nine significant bits.
- Balsa DR arithmetic templates can use state-holding minterms: the generated three-input dual-rail function uses eight C3 instances, one per rail combination. This is computational evaluation as well as completion; calling every C-element pure handshake overhead would be wrong. The per-flow primitive counts below show the actual prevalence.
- The existing source template initializes an unused state byte. FlaxC emits eight state SR latches plus initialization write-completion logic; Balsa source also contains that unused initialization. This is avoidable benchmark/compiler overhead, not a required property of an ALU. Remove it in matched source variants and/or add dead-variable elimination before handshake lowering; retain this baseline unchanged.
- In the preserved November 25 FlaxC ALU snapshot, cells under the 23 abstract instances tagged for this unused state register/initialization occupy 0.01736 mm² (about 0.93% of total active area, including their local tie cells). This is a concrete but small exposed cost; it cannot explain the overall area gap by itself, and removal would also alter surrounding control/loading.
- FlaxC improvement experiments: share mutually exclusive add/subtract/compare paths, narrow ranges before rail expansion, remove dead state, and reduce redundant branch completion only with a protocol-preserving proof and replay.

Verified implementation statistics; power and energy are modeled (a dash means unavailable):

| Flow | Active cells | Area mm² | Model average µW | Static share | Model nJ/op |
| --- | ---: | ---: | ---: | ---: | ---: |
| Balsa bundled | 1524 | 0.44608 | 186.423 | 99.8354% | 21.6526 |
| Balsa DR | 10948 | 3.1704 | 1839.91 | 99.9572% | 223.422 |
| FlaxC | 6242 | 1.87192 | 940.374 | 99.9369% | 173.781 |

Direct area decomposition (mm²; inserted loads/buffers outside a primitive are not charged to that primitive):

| Flow | C-element gates | Storage gates | Other logic/buffers | Dedicated loads | Protected delays | Genus loop buffers | Ties |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Balsa bundled | 0.01704 | 0.03968 | 0.23824 | 0.11776 | 0.0128 | 0.00768 | 0.01288 |
| Balsa DR | 0.68712 | 0.0136 | 0.52176 | 1.3432 | 0 | 0.58656 | 0.01816 |
| FlaxC | 0.2148 | 0.05064 | 0.632 | 0.67648 | 0 | 0.29728 | 0.00072 |

Expanded logical primitives before physical synthesis (C3 also includes data-evaluation terms):

| Flow | C2 + reset C2 | C3 | Asymmetric C | SR/data/storage primitives |
| --- | ---: | ---: | ---: | ---: |
| Balsa bundled | 15 | 0 | 0 | 34 |
| Balsa DR | 166 | 433 | 0 | 34 |
| FlaxC | 179 | 0 | 0 | 67 |

Generated FlaxC register-bit labels: cmd: 18, a: 8, b: 8, op: 2, state: 8, answer: 16, _s0: 4, _s1: 1, _s2: 1. Names beginning with an underscore are compiler temporaries/control state. These are logical bit-register annotations, not post-route flop counts. Any copy elimination must preserve sequencing and handshakes.


What the measured differences support:

- Balsa bundled: 0.238× FlaxC area = 0.244× cell count × 0.976× mean cell area. Average power 0.198×, modeled energy 0.125×; implied model observation time/op 0.629×.
- Largest contributors to Balsa bundled minus FlaxC area: Dedicated loads -0.55872 mm², Other logic/buffers -0.39376 mm², Genus loop-named buffers -0.2896 mm², C-element mapped gates -0.19776 mm². These are measured category differences; the full decomposition includes the remaining categories.
- Balsa DR: 1.694× FlaxC area = 1.754× cell count × 0.966× mean cell area. Average power 1.957×, modeled energy 1.286×; implied model observation time/op 0.657×.
- Largest contributors to Balsa DR minus FlaxC area: Dedicated loads +0.66672 mm², C-element mapped gates +0.47232 mm², Genus loop-named buffers +0.28928 mm², Other logic/buffers -0.11024 mm². These are measured category differences; the full decomposition includes the remaining categories.
- FlaxC c-element mapped gates occupy 11.47% of active area (716 cells). This is a measured cost category, not a predicted percentage improvement.
- FlaxC storage mapped gates occupy 2.71% of active area (225 cells). This is a measured cost category, not a predicted percentage improvement.
- FlaxC dedicated loads occupy 36.14% of active area (2740 cells). This is a measured cost category, not a predicted percentage improvement.
- FlaxC genus loop-named buffers occupy 15.88% of active area (929 cells). This is a measured cost category, not a predicted percentage improvement.

### threshold8

- Both compare a runtime byte sample with a runtime threshold and return a nine-bit flagged sample or zero. This is a relatively direct comparator/conditional baseline without multiplication or a data-dependent loop.
- Bundled Balsa can use single-rail comparison/data selection with a control handshake. DR must indicate valid results for both comparison outcomes and return to spacer. Balsa DR and FlaxC use different monotonic logic, state-holding terms and completion/control decomposition; duplicated rails alone do not explain the ratio between the two DR flows.
- FlaxC improvement experiments: specialize comparison/selection templates, propagate the output flag/data relation, and avoid copying a received value into multiple registers if liveness permits. Retain the required zero output for the false branch; event-only output suppression would change the contract.

Verified implementation statistics; power and energy are modeled (a dash means unavailable):

| Flow | Active cells | Area mm² | Model average µW | Static share | Model nJ/op |
| --- | ---: | ---: | ---: | ---: | ---: |
| Balsa bundled | 566 | 0.17776 | 89.3113 | 99.589% | 10.9211 |
| Balsa DR | 2157 | 0.61832 | 319.619 | 99.8177% | 39.9036 |
| FlaxC | 1603 | 0.46176 | 238.099 | 99.827% | 32.8607 |

Direct area decomposition (mm²; inserted loads/buffers outside a primitive are not charged to that primitive):

| Flow | C-element gates | Storage gates | Other logic/buffers | Dedicated loads | Protected delays | Genus loop buffers | Ties |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Balsa bundled | 0.01104 | 0.02936 | 0.04768 | 0.05552 | 0.0256 | 0.00768 | 0.00088 |
| Balsa DR | 0.14208 | 0.01 | 0.10608 | 0.25856 | 0 | 0.1008 | 0.0008 |
| FlaxC | 0.0804 | 0.01664 | 0.1196 | 0.17056 | 0 | 0.07456 | 0 |

Expanded logical primitives before physical synthesis (C3 also includes data-evaluation terms):

| Flow | C2 + reset C2 | C3 | Asymmetric C | SR/data/storage primitives |
| --- | ---: | ---: | ---: | ---: |
| Balsa bundled | 9 | 0 | 2 | 26 |
| Balsa DR | 61 | 65 | 2 | 25 |
| FlaxC | 67 | 0 | 0 | 26 |

Generated FlaxC register-bit labels: x: 8, t: 8, answer: 9, _s0: 1. Names beginning with an underscore are compiler temporaries/control state. These are logical bit-register annotations, not post-route flop counts. Any copy elimination must preserve sequencing and handshakes.


What the measured differences support:

- Balsa bundled: 0.385× FlaxC area = 0.353× cell count × 1.090× mean cell area. Average power 0.375×, modeled energy 0.332×; implied model observation time/op 0.886×.
- Largest contributors to Balsa bundled minus FlaxC area: Dedicated loads -0.11504 mm², Other logic/buffers -0.07192 mm², C-element mapped gates -0.06936 mm², Genus loop-named buffers -0.06688 mm². These are measured category differences; the full decomposition includes the remaining categories.
- Balsa DR: 1.339× FlaxC area = 1.346× cell count × 0.995× mean cell area. Average power 1.342×, modeled energy 1.214×; implied model observation time/op 0.905×.
- Largest contributors to Balsa DR minus FlaxC area: Dedicated loads +0.088 mm², C-element mapped gates +0.06168 mm², Genus loop-named buffers +0.02624 mm², Other logic/buffers -0.01352 mm². These are measured category differences; the full decomposition includes the remaining categories.
- FlaxC c-element mapped gates occupy 17.41% of active area (268 cells). This is a measured cost category, not a predicted percentage improvement.
- FlaxC storage mapped gates occupy 3.60% of active area (78 cells). This is a measured cost category, not a predicted percentage improvement.
- FlaxC dedicated loads occupy 36.94% of active area (710 cells). This is a measured cost category, not a predicted percentage improvement.
- FlaxC genus loop-named buffers occupy 16.15% of active area (233 cells). This is a measured cost category, not a predicted percentage improvement.

### iir8

- Both compute a stateful clear/load/update/hold exponential average. Update uses a nine-bit state-plus-sample sum, then shifts right and stores eight bits; rounding and persistent state are matched. Storage/write/control can outweigh the small adder.
- The existing Balsa DR and FlaxC areas are nearly equal, showing that DR flows do not have a universal fixed area ordering. Different total power at similar area can follow from cell mix, sizing and state occupancy; area alone is not a power model.
- The current power prefix repeatedly loads prior state zero and updates samples 0–20. That is a reproducible synthetic workload, not a representative sensor trace. A change in trace can alter state-dependent static current and transitions.
- FlaxC improvement experiments: specialize the nine-bit add/shift/update path and remove redundant state copies or write completion. Evaluate realistic histories and idle periods separately before claiming a field-power benefit.

Verified implementation statistics; power and energy are modeled (a dash means unavailable):

| Flow | Active cells | Area mm² | Model average µW | Static share | Model nJ/op |
| --- | ---: | ---: | ---: | ---: | ---: |
| Balsa bundled | 573 | 0.17992 | 100.808 | 99.8012% | 11.5969 |
| Balsa DR | 2333 | 0.67312 | 398.604 | 99.9273% | 46.1842 |
| FlaxC | 2328 | 0.67504 | 345.699 | 99.9033% | 54.7539 |

Direct area decomposition (mm²; inserted loads/buffers outside a primitive are not charged to that primitive):

| Flow | C-element gates | Storage gates | Other logic/buffers | Dedicated loads | Protected delays | Genus loop buffers | Ties |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Balsa bundled | 0.00992 | 0.03152 | 0.05344 | 0.056 | 0.0192 | 0.008 | 0.00184 |
| Balsa DR | 0.114 | 0.01096 | 0.14688 | 0.27392 | 0 | 0.12576 | 0.0016 |
| FlaxC | 0.1008 | 0.02696 | 0.20768 | 0.23776 | 0 | 0.10176 | 8e-05 |

Expanded logical primitives before physical synthesis (C3 also includes data-evaluation terms):

| Flow | C2 + reset C2 | C3 | Asymmetric C | SR/data/storage primitives |
| --- | ---: | ---: | ---: | ---: |
| Balsa bundled | 8 | 0 | 2 | 27 |
| Balsa DR | 27 | 73 | 2 | 27 |
| FlaxC | 84 | 0 | 0 | 42 |

Generated FlaxC register-bit labels: cmd: 10, state: 8, sample: 8, mode: 2, sum: 9, _s0: 4. Names beginning with an underscore are compiler temporaries/control state. These are logical bit-register annotations, not post-route flop counts. Any copy elimination must preserve sequencing and handshakes.


What the measured differences support:

- Balsa bundled: 0.267× FlaxC area = 0.246× cell count × 1.083× mean cell area. Average power 0.292×, modeled energy 0.212×; implied model observation time/op 0.726×.
- Largest contributors to Balsa bundled minus FlaxC area: Dedicated loads -0.18176 mm², Other logic/buffers -0.15424 mm², Genus loop-named buffers -0.09376 mm², C-element mapped gates -0.09088 mm². These are measured category differences; the full decomposition includes the remaining categories.
- Balsa DR: 0.997× FlaxC area = 1.002× cell count × 0.995× mean cell area. Average power 1.153×, modeled energy 0.843×; implied model observation time/op 0.732×.
- Largest contributors to Balsa DR minus FlaxC area: Other logic/buffers -0.0608 mm², Dedicated loads +0.03616 mm², Genus loop-named buffers +0.024 mm², Storage mapped gates -0.016 mm². These are measured category differences; the full decomposition includes the remaining categories.
- FlaxC c-element mapped gates occupy 14.93% of active area (336 cells). This is a measured cost category, not a predicted percentage improvement.
- FlaxC storage mapped gates occupy 3.99% of active area (126 cells). This is a measured cost category, not a predicted percentage improvement.
- FlaxC dedicated loads occupy 35.22% of active area (1003 cells). This is a measured cost category, not a predicted percentage improvement.
- FlaxC genus loop-named buffers occupy 15.07% of active area (318 cells). This is a measured cost category, not a predicted percentage improvement.

### decision_tree8

- Both implement the same synthetic asymmetric tree on three byte inputs. Constant thresholds, nested predicates and label selection dominate; there is no multiplier. Source paths perform one to five comparisons, but that is not physical gate depth.
- Balsa DR expands predicates and selection into its technology templates, including many C3 terms; FlaxC has a different conditional/dual-rail lowering. The bundled flow avoids data-rail completion inside a single-rail predicate network. Constant/range simplification before expansion is therefore an important possible contributor.
- FlaxC improvement experiments: propagate known ranges/constants through branches, share repeated predicates, minimize mutually exclusive completion, and test alternate conditional lowering. Existing path diagnostics are clamped-model observations, not validated bending tolerance or a synchronous comparison.

Verified implementation statistics; power and energy are modeled (a dash means unavailable):

| Flow | Active cells | Area mm² | Model average µW | Static share | Model nJ/op |
| --- | ---: | ---: | ---: | ---: | ---: |
| Balsa bundled | 1379 | 0.41344 | 165.881 | 99.7432% | 20.2892 |
| Balsa DR | 5999 | 1.67568 | 1401.83 | 99.9338% | 178.419 |
| FlaxC | 2071 | 0.57216 | 304.315 | 99.8632% | 47.1411 |

Direct area decomposition (mm²; inserted loads/buffers outside a primitive are not charged to that primitive):

| Flow | C-element gates | Storage gates | Other logic/buffers | Dedicated loads | Protected delays | Genus loop buffers | Ties |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Balsa bundled | 0.01344 | 0.03488 | 0.21344 | 0.10384 | 0.0256 | 0.00736 | 0.01488 |
| Balsa DR | 0.632 | 0.0112 | 0.30552 | 0.66128 | 0 | 0.05504 | 0.01064 |
| FlaxC | 0.132 | 0.02368 | 0.13168 | 0.21024 | 0 | 0.07456 | 0 |

Expanded logical primitives before physical synthesis (C3 also includes data-evaluation terms):

| Flow | C2 + reset C2 | C3 | Asymmetric C | SR/data/storage primitives |
| --- | ---: | ---: | ---: | ---: |
| Balsa bundled | 10 | 1 | 3 | 28 |
| Balsa DR | 135 | 402 | 3 | 28 |
| FlaxC | 110 | 0 | 0 | 37 |

Generated FlaxC register-bit labels: a: 8, b: 8, c: 8, label: 4, _s0: 1, _s1: 1, _s2: 3, _s3: 4. Names beginning with an underscore are compiler temporaries/control state. These are logical bit-register annotations, not post-route flop counts. Any copy elimination must preserve sequencing and handshakes.


What the measured differences support:

- Balsa bundled: 0.723× FlaxC area = 0.666× cell count × 1.085× mean cell area. Average power 0.545×, modeled energy 0.430×; implied model observation time/op 0.790×.
- Largest contributors to Balsa bundled minus FlaxC area: C-element mapped gates -0.11856 mm², Dedicated loads -0.1064 mm², Other logic/buffers +0.08176 mm², Genus loop-named buffers -0.0672 mm². These are measured category differences; the full decomposition includes the remaining categories.
- Balsa DR: 2.929× FlaxC area = 2.897× cell count × 1.011× mean cell area. Average power 4.607×, modeled energy 3.785×; implied model observation time/op 0.822×.
- Largest contributors to Balsa DR minus FlaxC area: C-element mapped gates +0.5 mm², Dedicated loads +0.45104 mm², Other logic/buffers +0.17384 mm², Genus loop-named buffers -0.01952 mm². These are measured category differences; the full decomposition includes the remaining categories.
- FlaxC c-element mapped gates occupy 23.07% of active area (440 cells). This is a measured cost category, not a predicted percentage improvement.
- FlaxC storage mapped gates occupy 4.14% of active area (111 cells). This is a measured cost category, not a predicted percentage improvement.
- FlaxC dedicated loads occupy 36.74% of active area (929 cells). This is a measured cost category, not a predicted percentage improvement.
- FlaxC genus loop-named buffers occupy 13.03% of active area (233 cells). This is a measured cost category, not a predicted percentage improvement.

### dot4_stream

- Both consume four pairs of byte tokens and produce one 20-bit sum, clearing accumulation for each frame. Balsa reuses an eight-step shift/add multiplier for each pair; FlaxC uses native multiplication inside its four-pair loop. The older packed-input/18-bit Balsa dot is excluded from this matched comparison.
- Both reuse a product computation across the four input pairs; FlaxC does not describe four parallel multipliers. Within each product, Balsa iterates across bits while FlaxC uses native multiplication. Bit-level sharing reduces simultaneous arithmetic hardware but increases loop/state/handshake work. Balsa DR additionally realizes that work with valid/spacer data and state-holding arithmetic terms. FlaxC also has DR completion but uses different arithmetic and controller templates.
- The large difference in modeled service time can reverse the energy ranking relative to average power. That is an implementation/workload result under clamping, not a qualified physical throughput claim.
- FlaxC improvement experiments: offer explicit multiplier sharing, retain the 16-bit product and consider an 18-bit internal accumulator (four maximal products sum to 260,100), preserving the contractual 20-bit output, and optimize accumulation/loop completion. Recheck four-beat frame boundaries and internal protocol after changes.

Verified implementation statistics; power and energy are modeled (a dash means unavailable):

| Flow | Active cells | Area mm² | Model average µW | Static share | Model nJ/op |
| --- | ---: | ---: | ---: | ---: | ---: |
| Balsa bundled | 2899 | 0.97128 | 453.031 | 99.7401% | 1280.31 |
| Balsa DR | 15777 | 4.5648 | 2472.75 | 99.8861% | 8677.44 |
| FlaxC | 5878 | 1.83248 | 962.582 | 99.7789% | 424.461 |

Direct area decomposition (mm²; inserted loads/buffers outside a primitive are not charged to that primitive):

| Flow | C-element gates | Storage gates | Other logic/buffers | Dedicated loads | Protected delays | Genus loop buffers | Ties |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Balsa bundled | 0.01728 | 0.17728 | 0.34976 | 0.26848 | 0.0896 | 0.0512 | 0.01768 |
| Balsa DR | 0.8152 | 0.0628 | 0.90872 | 1.88352 | 0 | 0.8832 | 0.01136 |
| FlaxC | 0.1452 | 0.04176 | 0.78984 | 0.60768 | 0 | 0.248 | 0 |

Expanded logical primitives before physical synthesis (C3 also includes data-evaluation terms):

| Flow | C2 + reset C2 | C3 | Asymmetric C | SR/data/storage primitives |
| --- | ---: | ---: | ---: | ---: |
| Balsa bundled | 7 | 0 | 22 | 156 |
| Balsa DR | 171 | 542 | 22 | 150 |
| FlaxC | 121 | 0 | 0 | 64 |

Generated FlaxC register-bit labels: a: 8, b: 8, acc: 20, i: 3, _c0: 1, _t1: 20, _t2: 3. Names beginning with an underscore are compiler temporaries/control state. These are logical bit-register annotations, not post-route flop counts. Any copy elimination must preserve sequencing and handshakes.


What the measured differences support:

- Balsa bundled: 0.530× FlaxC area = 0.493× cell count × 1.075× mean cell area. Average power 0.471×, modeled energy 3.016×; implied model observation time/op 6.409×.
- Largest contributors to Balsa bundled minus FlaxC area: Other logic/buffers -0.44008 mm², Dedicated loads -0.3392 mm², Genus loop-named buffers -0.1968 mm², Storage mapped gates +0.13552 mm². These are measured category differences; the full decomposition includes the remaining categories.
- Balsa DR: 2.491× FlaxC area = 2.684× cell count × 0.928× mean cell area. Average power 2.569×, modeled energy 20.443×; implied model observation time/op 7.958×.
- Largest contributors to Balsa DR minus FlaxC area: Dedicated loads +1.27584 mm², C-element mapped gates +0.67 mm², Genus loop-named buffers +0.6352 mm², Other logic/buffers +0.11888 mm². These are measured category differences; the full decomposition includes the remaining categories.
- FlaxC c-element mapped gates occupy 7.92% of active area (484 cells). This is a measured cost category, not a predicted percentage improvement.
- FlaxC storage mapped gates occupy 2.28% of active area (194 cells). This is a measured cost category, not a predicted percentage improvement.
- FlaxC dedicated loads occupy 33.16% of active area (2460 cells). This is a measured cost category, not a predicted percentage improvement.
- FlaxC genus loop-named buffers occupy 13.53% of active area (775 cells). This is a measured cost category, not a predicted percentage improvement.

### quadratic

- Both compute y=x*x+3*x+7 for one byte input and an exact 17-bit output. Balsa explicitly performs eight shift/add squaring steps, reusing state; FlaxC uses native multiplication and constant arithmetic. The coefficients are illustrative, not a characterized sensor model.
- The iterative Balsa circuit needs loop/variable control but can share arithmetic across bit steps. FlaxC can allocate a spatial product network. DR adds validity/completion hardware to either architecture; matching numerical behavior does not match the architecture.
- FlaxC improvement experiment: recognize squaring separately from a general product, simplify constant multiplication by three, and compare spatial versus shared multiplication. The current reports cannot isolate those alternatives without fresh synthesis and verification.

Verified implementation statistics; power and energy are modeled (a dash means unavailable):

| Flow | Active cells | Area mm² | Model average µW | Static share | Model nJ/op |
| --- | ---: | ---: | ---: | ---: | ---: |
| Balsa bundled | 2751 | 0.90848 | 357.576 | 99.6807% | 278.427 |
| Balsa DR | 17365 | 5.00656 | 3557.31 | 99.9167% | 3388.81 |
| FlaxC | 2798 | 0.92072 | 335.971 | 99.757% | 44.7569 |

Direct area decomposition (mm²; inserted loads/buffers outside a primitive are not charged to that primitive):

| Flow | C-element gates | Storage gates | Other logic/buffers | Dedicated loads | Protected delays | Genus loop buffers | Ties |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Balsa bundled | 0.01704 | 0.11776 | 0.4512 | 0.21248 | 0.0576 | 0.0304 | 0.022 |
| Balsa DR | 1.192 | 0.04248 | 1.17088 | 1.94176 | 0 | 0.63616 | 0.02328 |
| FlaxC | 0.03 | 0.00512 | 0.618 | 0.25408 | 0 | 0.01344 | 8e-05 |

Expanded logical primitives before physical synthesis (C3 also includes data-evaluation terms):

| Flow | C2 + reset C2 | C3 | Asymmetric C | SR/data/storage primitives |
| --- | ---: | ---: | ---: | ---: |
| Balsa bundled | 9 | 0 | 12 | 104 |
| Balsa DR | 212 | 781 | 12 | 100 |
| FlaxC | 25 | 0 | 0 | 8 |

Generated FlaxC register-bit labels: x: 8. Names beginning with an underscore are compiler temporaries/control state. These are logical bit-register annotations, not post-route flop counts. Any copy elimination must preserve sequencing and handshakes.


What the measured differences support:

- Balsa bundled: 0.987× FlaxC area = 0.983× cell count × 1.004× mean cell area. Average power 1.064×, modeled energy 6.221×; implied model observation time/op 5.845×.
- Largest contributors to Balsa bundled minus FlaxC area: Other logic/buffers -0.1668 mm², Storage mapped gates +0.11264 mm², Protected delays +0.0576 mm², Dedicated loads -0.0416 mm². These are measured category differences; the full decomposition includes the remaining categories.
- Balsa DR: 5.438× FlaxC area = 6.206× cell count × 0.876× mean cell area. Average power 10.588×, modeled energy 75.716×; implied model observation time/op 7.151×.
- Largest contributors to Balsa DR minus FlaxC area: Dedicated loads +1.68768 mm², C-element mapped gates +1.162 mm², Genus loop-named buffers +0.62272 mm², Other logic/buffers +0.55288 mm². These are measured category differences; the full decomposition includes the remaining categories.
- Quadratic demonstrates why iteration is not automatically an area win: bundled Balsa saves 0.1668 mm² in the other-logic/buffer category but pays 0.17024 mm² extra storage plus protected delays relative to FlaxC. Other categories complete the balance. This explains the near-equal active areas without asserting an isolated multiplier-area measurement.
- FlaxC c-element mapped gates occupy 3.26% of active area (100 cells). This is a measured cost category, not a predicted percentage improvement.
- FlaxC storage mapped gates occupy 0.56% of active area (24 cells). This is a measured cost category, not a predicted percentage improvement.
- FlaxC dedicated loads occupy 27.60% of active area (1074 cells). This is a measured cost category, not a predicted percentage improvement.
- FlaxC genus loop-named buffers occupy 1.46% of active area (42 cells). This is a measured cost category, not a predicted percentage improvement.

### count10b

- Both implement the same loadable up/down decade counter with a four-bit count. Increment/decrement, wrap tests, load selection and persistent state dominate the useful function. With such a small datapath, reset, control sequencing, storage and completion can be a substantial part of total hardware.
- Bundled Balsa uses single-rail data plus explicit technology acknowledgement delays. Both DR flows represent valid data/spacers and acknowledge computation. The compiler-specific controller/register templates remain different even though the arithmetic and interface match closely.
- The fresh counter illustrates why C-element count alone is insufficient: Balsa DR has 75 two-input C-elements versus FlaxC 55, yet is smaller overall. FlaxC has more storage primitives (23 versus 10), other logic, loads and loop-named buffers. Its source-level register labels include 10 command/value bits plus 12 compiler temporary/control bits; the full table accounts for additional control state.
- FlaxC improvement experiments: fuse next-state selection into one state update, propagate the counter range and constants, and remove redundant temporaries/completion joins before lowering. Preserve load behavior for every tested four-bit value; do not assume only 0–9 are legal unless the contract changes.

Verified implementation statistics; power and energy are modeled (a dash means unavailable):

| Flow | Active cells | Area mm² | Model average µW | Static share | Model nJ/op |
| --- | ---: | ---: | ---: | ---: | ---: |
| Balsa bundled | 545 | 0.1548 | 65.5847 | 99.6238% | 7.687 |
| Balsa DR | 1107 | 0.30568 | 150.108 | 99.9234% | 18.0316 |
| FlaxC | 1538 | 0.44232 | 226.257 | 99.923% | 30.2551 |

Direct area decomposition (mm²; inserted loads/buffers outside a primitive are not charged to that primitive):

| Flow | C-element gates | Storage gates | Other logic/buffers | Dedicated loads | Protected delays | Genus loop buffers | Ties |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Balsa bundled | 0.0104 | 0.01184 | 0.05216 | 0.05024 | 0.0192 | 0.00832 | 0.00264 |
| Balsa DR | 0.08576 | 0.00424 | 0.06776 | 0.1192 | 0 | 0.02784 | 0.00088 |
| FlaxC | 0.066 | 0.01544 | 0.13552 | 0.15744 | 0 | 0.06784 | 8e-05 |

Expanded logical primitives before physical synthesis (C3 also includes data-evaluation terms):

| Flow | C2 + reset C2 | C3 | Asymmetric C | SR/data/storage primitives |
| --- | ---: | ---: | ---: | ---: |
| Balsa bundled | 8 | 0 | 4 | 10 |
| Balsa DR | 75 | 0 | 4 | 10 |
| FlaxC | 55 | 0 | 0 | 23 |

Generated FlaxC register-bit labels: command: 6, value: 4, _s0: 1, _s1: 1, _s2: 1, _t3: 4, _s4: 1, _t5: 4. Names beginning with an underscore are compiler temporaries/control state. These are logical bit-register annotations, not post-route flop counts. Any copy elimination must preserve sequencing and handshakes.


What the measured differences support:

- Balsa bundled: 0.350× FlaxC area = 0.354× cell count × 0.988× mean cell area. Average power 0.290×, modeled energy 0.254×; implied model observation time/op 0.877×.
- Largest contributors to Balsa bundled minus FlaxC area: Dedicated loads -0.1072 mm², Other logic/buffers -0.08336 mm², Genus loop-named buffers -0.05952 mm², C-element mapped gates -0.0556 mm². These are measured category differences; the full decomposition includes the remaining categories.
- Balsa DR: 0.691× FlaxC area = 0.720× cell count × 0.960× mean cell area. Average power 0.663×, modeled energy 0.596×; implied model observation time/op 0.898×.
- Largest contributors to Balsa DR minus FlaxC area: Other logic/buffers -0.06776 mm², Genus loop-named buffers -0.04 mm², Dedicated loads -0.03824 mm², C-element mapped gates +0.01976 mm². These are measured category differences; the full decomposition includes the remaining categories.
- FlaxC c-element mapped gates occupy 14.92% of active area (220 cells). This is a measured cost category, not a predicted percentage improvement.
- FlaxC storage mapped gates occupy 3.49% of active area (71 cells). This is a measured cost category, not a predicted percentage improvement.
- FlaxC dedicated loads occupy 35.59% of active area (663 cells). This is a measured cost category, not a predicted percentage improvement.
- FlaxC genus loop-named buffers occupy 15.34% of active area (212 cells). This is a measured cost category, not a predicted percentage improvement.

### gcd8

- Both use iterative Euclidean subtraction over bytes, with explicit zero/equality cases and gcd(0,0)=0. Unlike cubic/quadratic/dot, the source algorithm is already closely matched. Comparators, subtractors, operand storage, branch/loop sequencing and repeated completion are the relevant differences.
- The 18-bit command contains two operation bits that do not affect GCD. The source template also initializes an unused state byte. Unused fields/variables can leave receive, register or initialization hardware when not removed before structural preservation. Treat matched source cleanup separately from an intrinsic compiler comparison.
- Iteration count depends strongly on input values. Average power, service time and energy therefore describe the stated 64-vector workload, not all possible byte pairs or a fixed arrival rate.
- FlaxC improvement experiments: dead-state/unused-field pruning where protocol obligations permit it; shared subtract/compare logic and efficient loop templates. Binary-GCD or modulo algorithms are separate architecture comparisons, not a free compiler optimization of the present baseline.

Verified implementation statistics; power and energy are modeled (a dash means unavailable):

| Flow | Active cells | Area mm² | Model average µW | Static share | Model nJ/op |
| --- | ---: | ---: | ---: | ---: | ---: |
| Balsa bundled | 1434 | 0.48464 | 227.791 | 99.5981% | 90.1765 |
| Balsa DR | 8988 | 2.5704 | 1458.02 | 99.8318% | 714.776 |
| FlaxC | 6087 | 1.82872 | 915.66 | 99.8762% | 482.494 |

Direct area decomposition (mm²; inserted loads/buffers outside a primitive are not charged to that primitive):

| Flow | C-element gates | Storage gates | Other logic/buffers | Dedicated loads | Protected delays | Genus loop buffers | Ties |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Balsa bundled | 0.01616 | 0.07976 | 0.18168 | 0.13536 | 0.0448 | 0.02368 | 0.0032 |
| Balsa DR | 0.59824 | 0.02848 | 0.50584 | 1.052 | 0 | 0.38112 | 0.00472 |
| FlaxC | 0.1788 | 0.05192 | 0.63784 | 0.65456 | 0 | 0.30432 | 0.00128 |

Expanded logical primitives before physical synthesis (C3 also includes data-evaluation terms):

| Flow | C2 + reset C2 | C3 | Asymmetric C | SR/data/storage primitives |
| --- | ---: | ---: | ---: | ---: |
| Balsa bundled | 12 | 0 | 6 | 70 |
| Balsa DR | 269 | 261 | 6 | 67 |
| FlaxC | 149 | 0 | 0 | 81 |

Generated FlaxC register-bit labels: cmd: 18, a: 8, b: 8, op: 2, state: 8, answer: 16, _c0: 1, _s1: 1, _t2: 8, _t3: 8, _s4: 1. Names beginning with an underscore are compiler temporaries/control state. These are logical bit-register annotations, not post-route flop counts. Any copy elimination must preserve sequencing and handshakes.


What the measured differences support:

- Balsa bundled: 0.265× FlaxC area = 0.236× cell count × 1.125× mean cell area. Average power 0.249×, modeled energy 0.187×; implied model observation time/op 0.751×.
- Largest contributors to Balsa bundled minus FlaxC area: Dedicated loads -0.5192 mm², Other logic/buffers -0.45616 mm², Genus loop-named buffers -0.28064 mm², C-element mapped gates -0.16264 mm². These are measured category differences; the full decomposition includes the remaining categories.
- Balsa DR: 1.406× FlaxC area = 1.477× cell count × 0.952× mean cell area. Average power 1.592×, modeled energy 1.481×; implied model observation time/op 0.930×.
- Largest contributors to Balsa DR minus FlaxC area: C-element mapped gates +0.41944 mm², Dedicated loads +0.39744 mm², Other logic/buffers -0.132 mm², Genus loop-named buffers +0.0768 mm². These are measured category differences; the full decomposition includes the remaining categories.
- FlaxC c-element mapped gates occupy 9.78% of active area (596 cells). This is a measured cost category, not a predicted percentage improvement.
- FlaxC storage mapped gates occupy 2.84% of active area (243 cells). This is a measured cost category, not a predicted percentage improvement.
- FlaxC dedicated loads occupy 35.79% of active area (2629 cells). This is a measured cost category, not a predicted percentage improvement.
- FlaxC genus loop-named buffers occupy 16.64% of active area (951 cells). This is a measured cost category, not a predicted percentage improvement.

### accumulator8

- Both retain one byte of state and implement clear/load/modulo-256-add/hold, returning a zero-extended 16-bit result. Differences arise from the number of physical state/temporary registers, branch and write-completion templates, zero-extension logic and physical implementation overhead.
- There is also a source-staging difference: the existing FlaxC accumulator explicitly copies cmd into a, b and op, even though b is unused; Balsa accesses request record fields directly. The FlaxC netlist retains an eight-bit b register. This is avoidable source/template overhead that the compiler does not eliminate here, not a requirement of the accumulator or FlaxC language. Normalize source staging before claiming an intrinsic compiler ranking.
- The extra command byte is unused by the function. DR still must obey the whole input-channel contract. Eliminating unused internal storage is different from ignoring required channel completion. Hold must retain state without accidentally creating an extra write/acknowledgement.
- An initial FlaxC accumulator precheck rejection was an infrastructure name-joining bug: SDF escaped a literal period in a generate-block instance name, while the native connectivity table did not. The generic checker was corrected without changing sources, mapped logic, loading rules, expected values or the accepted clamping policy. The failed attempt is preserved; the fresh selected profile passed every normal native/routed/activity/power gate. This is not evidence of an accumulator algorithm or HLS-method defect.
- FlaxC improvement experiments: fuse the update multiplexer and state write, remove dead temporaries, propagate the known-zero high result byte, and share operation decoding. Preserve stateful test histories and check clear/load/wrap/hold after any change.

Verified implementation statistics; power and energy are modeled (a dash means unavailable):

| Flow | Active cells | Area mm² | Model average µW | Static share | Model nJ/op |
| --- | ---: | ---: | ---: | ---: | ---: |
| Balsa bundled | 693 | 0.22832 | 138.865 | 99.7521% | 17.0409 |
| Balsa DR | 2648 | 0.75224 | 390.96 | 99.8775% | 50.1068 |
| FlaxC | 3269 | 0.9296 | 483.231 | 99.8903% | 91.445 |

Direct area decomposition (mm²; inserted loads/buffers outside a primitive are not charged to that primitive):

| Flow | C-element gates | Storage gates | Other logic/buffers | Dedicated loads | Protected delays | Genus loop buffers | Ties |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Balsa bundled | 0.01112 | 0.05888 | 0.05552 | 0.06672 | 0.0256 | 0.00832 | 0.00216 |
| Balsa DR | 0.11824 | 0.02088 | 0.19016 | 0.29392 | 0 | 0.12576 | 0.00328 |
| FlaxC | 0.1572 | 0.0468 | 0.2652 | 0.32496 | 0 | 0.13472 | 0.00072 |

Expanded logical primitives before physical synthesis (C3 also includes data-evaluation terms):

| Flow | C2 + reset C2 | C3 | Asymmetric C | SR/data/storage primitives |
| --- | ---: | ---: | ---: | ---: |
| Balsa bundled | 9 | 0 | 2 | 50 |
| Balsa DR | 28 | 76 | 2 | 50 |
| FlaxC | 131 | 0 | 0 | 73 |

Generated FlaxC register-bit labels: cmd: 18, a: 8, b: 8, op: 2, state: 8, answer: 16, _s0: 4, _t1: 8. Names beginning with an underscore are compiler temporaries/control state. These are logical bit-register annotations, not post-route flop counts. Any copy elimination must preserve sequencing and handshakes.


What the measured differences support:

- Balsa bundled: 0.246× FlaxC area = 0.212× cell count × 1.159× mean cell area. Average power 0.287×, modeled energy 0.186×; implied model observation time/op 0.648×.
- Largest contributors to Balsa bundled minus FlaxC area: Dedicated loads -0.25824 mm², Other logic/buffers -0.20968 mm², C-element mapped gates -0.14608 mm², Genus loop-named buffers -0.1264 mm². These are measured category differences; the full decomposition includes the remaining categories.
- Balsa DR: 0.809× FlaxC area = 0.810× cell count × 0.999× mean cell area. Average power 0.809×, modeled energy 0.548×; implied model observation time/op 0.677×.
- Largest contributors to Balsa DR minus FlaxC area: Other logic/buffers -0.07504 mm², C-element mapped gates -0.03896 mm², Dedicated loads -0.03104 mm², Storage mapped gates -0.02592 mm². These are measured category differences; the full decomposition includes the remaining categories.
- FlaxC c-element mapped gates occupy 16.91% of active area (524 cells). This is a measured cost category, not a predicted percentage improvement.
- FlaxC storage mapped gates occupy 5.03% of active area (219 cells). This is a measured cost category, not a predicted percentage improvement.
- FlaxC dedicated loads occupy 34.96% of active area (1400 cells). This is a measured cost category, not a predicted percentage improvement.
- FlaxC genus loop-named buffers occupy 14.49% of active area (421 cells). This is a measured cost category, not a predicted percentage improvement.

### pingpong

- There are two communicating modules under test. Ping accepts a byte, sends it on req, waits for resp and forwards it; Pong returns (x+1) modulo 256. Useful arithmetic is just an increment, so register and four-phase communication/controller costs are especially relevant.
- The compilers choose different channel/register/control templates. Logical hierarchy is present in source, but module count alone is not an area metric. The mapped inventories below account for real cells. Earlier native internal monitors are separate from new routed end-to-end replay.
- Both DR pingpong netlists have 24 logical data/storage primitives, so the area gap is not explained by more source data registers. The mapped storage implementations differ. In the fresh selected layouts, Genus loop-named buffer area is 0.06464 mm² for FlaxC versus 0.03072 mm² for Balsa DR: that 0.03392 mm² difference accounts for about 74% of their 0.046 mm² active-area gap. This identifies a synthesis-flow contribution; it does not establish that those buffers can safely be removed.
- FlaxC improvement experiments: optimize forwarding channels and redundant register copies where backpressure, token ordering and reset semantics permit it. Compare hierarchical versus fused implementations explicitly; fusion changes the communication architecture and must not be passed off as a custom-cell-only improvement.

Verified implementation statistics; power and energy are modeled (a dash means unavailable):

| Flow | Active cells | Area mm² | Model average µW | Static share | Model nJ/op |
| --- | ---: | ---: | ---: | ---: | ---: |
| Balsa bundled | 473 | 0.1652 | 113.797 | 99.7228% | 13.7142 |
| Balsa DR | 1314 | 0.36272 | 178.613 | 99.7739% | 21.5113 |
| FlaxC | 1459 | 0.40872 | 217.785 | 99.7911% | 30.9435 |

Direct area decomposition (mm²; inserted loads/buffers outside a primitive are not charged to that primitive):

| Flow | C-element gates | Storage gates | Other logic/buffers | Dedicated loads | Protected delays | Genus loop buffers | Ties |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Balsa bundled | 0.00848 | 0.04608 | 0.04352 | 0.04416 | 0.0192 | 0.00224 | 0.00152 |
| Balsa DR | 0.09824 | 0.0096 | 0.0852 | 0.13856 | 0 | 0.03072 | 0.0004 |
| FlaxC | 0.09 | 0.01536 | 0.08928 | 0.14944 | 0 | 0.06464 | 0 |

Expanded logical primitives before physical synthesis (C3 also includes data-evaluation terms):

| Flow | C2 + reset C2 | C3 | Asymmetric C | SR/data/storage primitives |
| --- | ---: | ---: | ---: | ---: |
| Balsa bundled | 7 | 0 | 1 | 40 |
| Balsa DR | 72 | 15 | 1 | 24 |
| FlaxC | 75 | 0 | 0 | 24 |

Generated FlaxC register-bit labels: x: 8, y: 8, v: 8. Names beginning with an underscore are compiler temporaries/control state. These are logical bit-register annotations, not post-route flop counts. Any copy elimination must preserve sequencing and handshakes.


What the measured differences support:

- Balsa bundled: 0.404× FlaxC area = 0.324× cell count × 1.247× mean cell area. Average power 0.523×, modeled energy 0.443×; implied model observation time/op 0.848×.
- Largest contributors to Balsa bundled minus FlaxC area: Dedicated loads -0.10528 mm², C-element mapped gates -0.08152 mm², Genus loop-named buffers -0.0624 mm², Other logic/buffers -0.04576 mm². These are measured category differences; the full decomposition includes the remaining categories.
- Balsa DR: 0.887× FlaxC area = 0.901× cell count × 0.985× mean cell area. Average power 0.820×, modeled energy 0.695×; implied model observation time/op 0.848×.
- Largest contributors to Balsa DR minus FlaxC area: Genus loop-named buffers -0.03392 mm², Dedicated loads -0.01088 mm², C-element mapped gates +0.00824 mm², Storage mapped gates -0.00576 mm². These are measured category differences; the full decomposition includes the remaining categories.
- FlaxC c-element mapped gates occupy 22.02% of active area (300 cells). This is a measured cost category, not a predicted percentage improvement.
- FlaxC storage mapped gates occupy 3.76% of active area (72 cells). This is a measured cost category, not a predicted percentage improvement.
- FlaxC dedicated loads occupy 36.56% of active area (643 cells). This is a measured cost category, not a predicted percentage improvement.
- FlaxC genus loop-named buffers occupy 15.82% of active area (202 cells). This is a measured cost category, not a predicted percentage improvement.

## Where FlaxC optimization targets differ by circuit

Shares below are measured area exposure, not estimated savings. A replacement cell has nonzero area and can change loading, buffering and placement.

| Circuit | Direct C-element gates | Dedicated loads | Genus loop-named buffers | Storage gates |
| --- | ---: | ---: | ---: | ---: |
| cubic | 3.21% | 26.43% | 1.17% | 0.53% |
| alu8 | 11.47% | 36.14% | 15.88% | 2.71% |
| threshold8 | 17.41% | 36.94% | 16.15% | 3.60% |
| iir8 | 14.93% | 35.22% | 15.07% | 3.99% |
| decision_tree8 | 23.07% | 36.74% | 13.03% | 4.14% |
| dot4_stream | 7.92% | 33.16% | 13.53% | 2.28% |
| quadratic | 3.26% | 27.60% | 1.46% | 0.56% |
| count10b | 14.92% | 35.59% | 15.34% | 3.49% |
| gcd8 | 9.78% | 35.79% | 16.64% | 2.84% |
| accumulator8 | 16.91% | 34.96% | 14.49% | 5.03% |
| pingpong | 22.02% | 36.56% | 15.82% | 3.76% |

The small C-element shares for native arithmetic in cubic/quadratic versus the larger share for the conditional decision tree make a uniform custom-cell improvement assumption inappropriate. The dominant mechanism and the most useful optimization experiment depend on the circuit.

## Prioritized future FlaxC improvements

1. **Custom resettable two-input C-element:** qualify and map the teammate’s cell in a FlaxC-only profile. The per-circuit direct C-element area above identifies the present exposed cost. One custom cell replaces the current four-gate AL_C2 implementation, subject to reset/state retention, electrical limits and complete views. Buffer/load changes mean four-to-one logical replacement is not a fourfold design-area or power prediction. Balsa stays on its existing cells.
2. **Dead-state and width/range optimization before rail lowering:** ALU/GCD contain an unused initialized state byte; accumulator/GCD have unused command fields. Eliminate internal dead variables, initialization and unnecessary copies while retaining complete input-channel handshakes. First compare cleaned matched source variants, then a compiler optimization. Range propagation can reduce zero-extended arithmetic without narrowing contractual outputs.
3. **Register/control/completion reduction:** use liveness to avoid unnecessary variable copies, fuse safe next-state writes, share mutually exclusive arithmetic and simplify branch/loop completion. Preserve spacer transitions, monotonicity, indication, reset and backpressure. Do not achieve a smaller netlist by removing hazard-critical gates after lowering.
4. **Arithmetic architecture options:** compare native spatial multiplication with explicit sharing/iteration for quadratic/cubic/dot, and exploit squaring/constant coefficients where safe. Evaluate area, average power and modeled energy together. Change one factor at a time.
5. **Synthesis loop handling:** isolate why real mapped cdn_loop_breaker buffers survive the existing cleanup call, measure them separately, and compare a safely constrained fresh variant. This is shared synthesis infrastructure, not necessarily an HLS compiler defect. They consume material area in several flows; the current functional passes do not prove that removing them is safe or that they are necessary.
6. **Library-aware template/sizing/loading co-design:** use the measured load and cell-family costs to choose characterized drive/template alternatives. A richer, qualified dual-rail arithmetic macro library could be compared with the current basic-gate palette; ordinary XOR/mux substitution is not automatically hazard-safe. Keep minimum/max capacitance and slew audits. Test common objectives/utilization and preserve qualified asynchronous feedback/delays.
7. **Representative workloads:** add sensor traces, fixed arrival rates and idle windows. The present synthetic closed-loop average is reproducible but not a field-power estimate. Power gating requires a separately verified reset/retention/wakeup design; it is not supplied by clockless operation.

## How to validate an improvement claim

- Freeze this baseline and run a separately named profile with the same circuit contract, vectors, PDK/corners, modeling assumption and workload. Record source/compiler/mapping hashes and any changed utilization/objective.
- Complete the same structural → native physical checks → three-corner routed replay → checked-activity power pipeline. Add protocol-focused negative tests when changing asynchronous templates.
- Report active area, logic/storage/C-element/load decomposition, cell counts, footprint, static/dynamic power and modeled energy. A lower count alone does not prove lower power or higher speed.
- Distinguish source cleanup, architecture changes, compiler transformations, custom-cell substitution and APR tuning. Use isolated variants to determine the cause rather than applying several changes and assigning the entire gain to one.

## Reference snapshot

This document records the November 27 study; it is not a fresh execution from
this checkout. See [reference tables](../published-results/COMPARISON.md) and
[CSV](../published-results/comparison.csv). Raw licensed inputs, native tool logs
and machine-local certificates stay in the original lab workspace. Reproduce a
fresh run using the demo commands in the root README.

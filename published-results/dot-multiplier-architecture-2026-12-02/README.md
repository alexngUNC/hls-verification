# Dot product: multiplier architecture control

[CSV](results.csv) · [Evidence and script differences](results.json) · [Native area partition](area-partition.csv) · [Study protocol](../../docs/DOT-MULTIPLIER-ARCHITECTURE.md)

[Area/power figure](figures/01_area_power.png) · [Area partition figure](figures/02_area_partition.png) ·
[New independent qualification](new-qualification.json) · [Selection snapshot](selection.json) ·
[Raw/curated byte identities](curation.json). Figures also have SVG/PDF versions.

The expanded bundled implementation uses **20.56% more area and 12.97% more
modeled power** than iterative bundled Balsa. Its reduced variable-interface and
delay area is outweighed by additional arithmetic/control cells and loads.
[Detailed interpretation and next steps](../../docs/DOT-MULTIPLIER-ARCHITECTURE.md#completed-physical-results-and-interpretation).

| Flow | Multiplier | Source code | Logical variable bits | Active cells | Mapped area mm² | Routed cell area mm² | Modeled µW | Qualification |
|---|---|---|---:|---:|---:|---:|---:|---|
| balsa-bundled-data | iterative | [dot_stream.balsa](../../designs/dot4_stream/dot_stream.balsa) | 150 | 2418 | 0.68376 | 0.83536 | 342.73785 | PASS |
| balsa-dual-rail | iterative | [dot_stream.balsa](../../designs/dot4_stream/dot_stream.balsa) | 150 | 9539 | 2.13968 | 2.68208 | 1199.82239 | PASS |
| flaxc | native-multiply | [dot.flx](../../designs/dot4_stream/dot.flx) | 63 | 4108 | 1.11352 | 1.29160 | 515.79830 | PASS |
| balsa-bundled-data | unrolled-multiply | [unrolled-multiply.balsa](../../designs/dot4_stream/variants/unrolled-multiply.balsa) | 62 | 3131 | 0.83712 | 1.00712 | 387.18163 | PASS |
| balsa-dual-rail | unrolled-multiply | [unrolled-multiply.balsa](../../designs/dot4_stream/variants/unrolled-multiply.balsa) | — | — | — | — | — | PHYSICAL_FAILED |

Balsa bundled and DR use the same source for each multiplier architecture;
their encoding differs during netlisting. Source links do not imply physical
qualification for the rejected expanded-DR implementation.

## Within-Balsa architecture changes

These compare the new expanded multiplier against the preserved iterative baseline, separately for each encoding.

| Encoding | Mapped area change | Routed area change | Active-cell change | Modeled-power change |
|---|---:|---:|---:|---:|
| balsa-bundled-data | +22.43% | +20.56% | +29.49% | +12.97% |

## What PASS means

A new row is labeled PASS only after independent full 816-frame expected-output replay at each routed timing corner, native electrical/DRC/connectivity and graph/load checks, real cut-input SDF handling, covered nominal workload power and known dedicated-load input states. The new bundled row qualifies; the new DR row does not. Historical rows retain their earlier independent qualification; saved configuration, mapping, elaboration/native inventory, routed netlist, named power and stimulus hashes are checked against that publication. Failed new rows have no primary physical metrics.

The multiplier separately passes all 65,536 byte-operand pairs in Breeze, plus 816 full frames. Both generated Balsa encodings pass structural Xcelium and an architecture audit of seven 16-bit adds, eight byte-wide ANDs, no explicit multiplier variables and no runtime multiplier loop. [Functional evidence and waveforms](../dot-multiplier-functional-2026-12-02/README.md).

All physical rows use 50% initial utilization, ungrouped placement, explicit feedback cuts and rebuild-final minimum loading. The same library views, active constraints, driver/load settings and full/covered stimuli are checked. Backend mapping and optional expression-optimizer availability match each historical Balsa parent. Changed copied scripts are recorded explicitly in results.json; policy equality alone is not byte-identical script provenance.

The newer APR script adds reconcile-final branches, but these runs select rebuild-final; its active reconstruction/placement sequence matches the baseline. runtime.tcl adds an accepted policy name. rebuild_loads.py adds an optional namespace parameter whose default remains the original import-load namespace. These differences are disclosed rather than described as identical source files.

Power is nominal Liberty/extracted-RC modeled power over the same 64 measured operations after three warmups. Negative-delay clamping is accepted. Finite tests are not formal, analog, timing-model, antenna or bending signoff; no qualified performance ranking is implied.

Cell area is the sum of active native cells, including required load/tie/delay cells and excluding fillers. This is not die/core area. Logical storage bits are not physical cell counts. Operator groups and variable interfaces have different backend protocol boundaries; their current costs are not guaranteed savings.

The architecture control matches the partial-product/addition chain rather than physical gates: FlaxC AIG simplification and Balsa generic arithmetic/indication templates remain different. No original preset or compiler was edited. Both Balsa design points remain available.

## Expanded dual rail: rejected layout

Structural Xcelium passes, but final native DRC reports three shorts (one MT1, two MT2). Connectivity and all three corners' accepted electrical-limit checks pass. The router already reported two shorts before final load rebuilding; final count is three. Counts do not prove which specific defects persisted or which command caused a new defect. Routed simulation and power remain unperformed for this rejected case. No retry, waiver, density change or target repair was applied. See the retained local native report and the rejection-certificate hashes in results.json.

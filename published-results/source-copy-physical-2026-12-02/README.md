# Matched source-copy physical controls

**9/9 rows independently qualified.**

[CSV](results.csv) · [Evidence](results.json) · [Protocol](../../docs/SOURCE-COPY-CONTROLS.md)

PASS requires authorized sources, full independent expected-output replay at all three routed corners, native electrical/DRC/connectivity and graph/load checks, actual cut-input SDF arcs, covered nominal workload/power, and known dedicated-load input states. Finite tests with clamping; not formal, analog, bending, antenna or timing-model signoff.

| Circuit | Flow | Source profile | Before constraints: cells / mm² | Routed: cells / mm² | Modeled µW | Status |
|---|---|---|---:|---:|---:|---|
| iir8 | balsa-bundled-data | preset | 246 / 0.12128 | 496 / 0.15928 | 88.07262 | PASS |
| iir8 | balsa-dual-rail | preset | 808 / 0.32408 | 1443 / 0.40440 | 179.78143 | PASS |
| iir8 | flaxc | preset | 965 / 0.39560 | 1608 / 0.47152 | 184.53887 | PASS |
| iir8 | flaxc | direct-fields | 835 / 0.34504 | 1402 / 0.41456 | 161.99618 | PASS |
| accumulator8 | balsa-bundled-data | preset | 289 / 0.15696 | 595 / 0.20344 | 128.50536 | PASS |
| accumulator8 | balsa-dual-rail | preset | 982 / 0.39456 | 1758 / 0.48424 | 216.45277 | PASS |
| accumulator8 | flaxc | preset | 1375 / 0.55232 | 2296 / 0.66016 | 266.20128 | PASS |
| accumulator8 | flaxc | no-unused-b | 1274 / 0.51288 | 2142 / 0.61776 | 247.20371 | PASS |
| accumulator8 | flaxc | direct-fields | 1144 / 0.46232 | 1935 / 0.56048 | 224.32360 | PASS |

## Source effects within FlaxC

| Circuit / variant | Mapped area change | Routed area change | Modeled power change | Load-area change mm² |
|---|---:|---:|---:|---:|
| iir8 / direct-fields | -12.78% | -12.08% | -12.22% | -0.01472 |
| accumulator8 / no-unused-b | -7.14% | -6.42% | -7.14% | -0.01168 |
| accumulator8 / direct-fields | -16.29% | -15.10% | -15.73% | -0.02640 |

All variants retain the original contract and oracle. The IIR variant removes explicit field copies; the accumulator intermediate variant removes only the unread b write, then the direct variant removes remaining field copies. Existing compiler-generated selectors and self-update storage remain. Neither compiler was edited.

A mapped-area difference already exists before timing/APR optimization and therefore is not caused solely by routing scripts. The routed change includes sizing, dedicated loads and physical implementation consequences of that source change. Differences in percent between these stages are not an additive causal decomposition.

Compare normalized FlaxC against the matched Balsa presets to study remaining method/mapping costs; do not call a whole residual gap intrinsic to a language. Distinct indication/settling assumptions remain. Bundled Balsa also retains the physical target's fixed conservative write-acknowledgement delay margin; its cost is not an intrinsic language requirement.

Power is a nominal Liberty/extracted-RC estimate on 64 synthetic measured operations after explicit warmup, using identical stimuli and supplier/output timing. It is not representative application, peak or silicon power. Area excludes fillers. All rejected cases remain excluded from metrics; no density search or target-specific repairs.


## What the controlled interventions establish

- IIR: removing explicit value/mode copies saves **12.08% routed area** and
  **12.22% modeled power** within FlaxC; **84.86%** of the original matched area
  gap to Balsa DR disappears. Remaining area excess is **2.51%**.
- Accumulator: deleting the unused b write alone saves **6.42% area / 7.14%
  modeled power**. Removing all field copies saves **15.10% / 15.73%** versus
  the preset, accounting for **56.66%** of the original area gap to Balsa DR.
  The remaining area excess is **15.74%** and modeled-power excess **3.64%**.
- Removing the value/mode copies eliminates the same **130 mapped cells and
  0.05056 mm² before constraints** in IIR and in the accumulator after b removal.
  This replicated source effect precedes APR; it is not a routing-script change.
- Real generated-completion differences remain. Normalized FlaxC versus Balsa
  has 94/54 write-completion ANDs and 48/15 completion joins in IIR; 132/100 ANDs
  and 70/26 joins in the accumulator. Sharing and tree arity differ.
- [Disjoint native cost accounting](cost-analysis/costs.json) and its
  [CSV](cost-analysis/area-partition.csv) partition completion ANDs, joins,
  dedicated loads and other cells without overlap. Their signed differences
  close both remaining area gaps. These current costs are not a promise of
  removable area: selection, acknowledgement routing, loading and sizing interact.
- Native input protocols differ: the Balsa examples request input data; FlaxC
  accepts pushed dual-rail data and acknowledges it. The testbench adapter
  normalizes transactions but is outside the mapped DUT. Cross-flow residuals
  therefore include interface and mapping choices, not just arithmetic synthesis.

[Detailed analysis and next steps](../../docs/PHYSICAL-SOURCE-CONTROL-ANALYSIS.md).
Original source presets and both compilers are unchanged. The earlier load-
reconciliation study is separate: it improved robustness with unchanged area in
matched accepted parents. No new native job is running after these nine cases.

![Area and modeled power](figures/01_area_power.png)
![Mapped versus routed area](figures/02_before_after_physical.png)
![Complete qualification](figures/03_qualification.png)
![Residual area account](figures/04_residual_area_components.png)

The ordinary demo reports retain per-stage wall-clock timing under each run's
SUMMARY.md/summary.json. Tool execution time includes shared-server/I/O effects
and is not chip delay. No qualified delay or bending-performance comparison is
claimed here. The captured [selection snapshot](status-snapshot.json) preserves
which nine cases were independently collected.


[Local waveform commands, timestamps and handshake interpretation](waveforms/README.md).

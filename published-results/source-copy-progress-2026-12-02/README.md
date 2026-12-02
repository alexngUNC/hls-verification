# Matched source-copy physical controls

**4/9 rows independently qualified.**

[CSV](results.csv) · [Evidence](results.json) · [Protocol](../../docs/SOURCE-COPY-CONTROLS.md)

PASS requires authorized sources, full independent expected-output replay at all three routed corners, native electrical/DRC/connectivity and graph/load checks, actual cut-input SDF arcs, covered nominal workload/power, and known dedicated-load input states. Finite tests with clamping; not formal, analog, bending, antenna or timing-model signoff.

| Circuit | Flow | Source profile | Before constraints: cells / mm² | Routed: cells / mm² | Modeled µW | Status |
|---|---|---|---:|---:|---:|---|
| iir8 | balsa-bundled-data | preset | 246 / 0.12128 | 496 / 0.15928 | 88.07262 | PASS |
| iir8 | balsa-dual-rail | preset | 808 / 0.32408 | 1443 / 0.40440 | 179.78143 | PASS |
| iir8 | flaxc | preset | 965 / 0.39560 | 1608 / 0.47152 | 184.53887 | PASS |
| iir8 | flaxc | direct-fields | 835 / 0.34504 | 1402 / 0.41456 | 161.99618 | PASS |
| accumulator8 | balsa-bundled-data | preset | — | — | — | PENDING |
| accumulator8 | balsa-dual-rail | preset | — | — | — | PENDING |
| accumulator8 | flaxc | preset | — | — | — | PENDING |
| accumulator8 | flaxc | no-unused-b | — | — | — | PENDING |
| accumulator8 | flaxc | direct-fields | — | — | — | PENDING |

## Source effects within FlaxC

| Circuit / variant | Mapped area change | Routed area change | Modeled power change | Load-area change mm² |
|---|---:|---:|---:|---:|
| iir8 / direct-fields | -12.78% | -12.08% | -12.22% | -0.01472 |

All variants retain the original contract and oracle. The IIR variant removes explicit field copies; the accumulator intermediate variant removes only the unread b write, then the direct variant removes remaining field copies. Existing compiler-generated selectors and self-update storage remain. Neither compiler was edited.

A mapped-area difference already exists before timing/APR optimization and therefore is not caused solely by routing scripts. The routed change includes sizing, dedicated loads and physical implementation consequences of that source change. Differences in percent between these stages are not an additive causal decomposition.

Compare normalized FlaxC against the matched Balsa presets to study remaining method/mapping costs; do not call a whole residual gap intrinsic to a language. Distinct indication/settling assumptions remain. Bundled Balsa also retains the physical target's fixed conservative write-acknowledgement delay margin; its cost is not an intrinsic language requirement.

Power is a nominal Liberty/extracted-RC estimate on 64 synthetic measured operations after explicit warmup, using identical stimuli and supplier/output timing. It is not representative application, peak or silicon power. Area excludes fillers. All rejected cases remain excluded from metrics; no density search or target-specific repairs.


## IIR result and ongoing accumulator work

This snapshot independently qualifies the four IIR implementations. Five
accumulator rows remain incomplete; their missing metrics are not zeros or failures.
FlaxC direct fields reduce routed area by 12.08% and modeled power by 12.22%
relative to the matched FlaxC preset, eliminating about 85% of the previous
IIR area gap to Balsa DR. No compiler or physical-policy change produced this
source comparison. Remaining method differences are traced in the
[analysis](../../docs/PHYSICAL-SOURCE-CONTROL-ANALYSIS.md) and
[AND-role evidence](and-role-evidence.json).

![Area and power](figures/01_area_power.png)
![Before and after physical optimization](figures/02_before_after_physical.png)
![Qualification; accumulator still pending](figures/03_qualification.png)

# Corrected-flow physical reference

**Frozen cohort:** later qualified GCD controls are included in the
[consolidated current comparison](../current-comparison-2026-12-02/README.md).
Use that directory's plots for the latest complete-circuit view; this cohort's
failed attempts and original metrics remain unchanged.

**28/33 rows qualified.** Historical reference tables remain unchanged.

The run has completed; rejected rows, if any, remain excluded from primary metrics.

[CSV](results.csv) · [Evidence/provenance JSON](results.json) · [Rollout protocol](../../docs/REFERENCE-V2-ROLLOUT.md)

PASS requires the full independent functional fixture at all three routed corners, native electrical/geometry checks, retained cut-input SDF arcs, checked explicit nominal activity/power, identical cross-flow stimuli and known dummy-load input states during measurement. Finite tests are not formal proof.

Policies: explicit feedback cuts, reconstructed final dummy loads, ungrouped placement. Preset sources are unchanged. Initial utilization is 50%, except 45% for all counter flows. Small physical jobs used two cores; larger jobs used four, sequentially at low priority.

Power uses 64 measured operations after explicit warmup, nominal 1.50 V / 25 C library/RC models, synthetic serial request/ack stimulus, 1,750 ns supplier response and 100,000 ns output hold. Branch/operation coverage is reported, not representative application activity. Negative-delay clamping remains accepted; analog, bending, full timing-model, peak-power, antenna and Calibre signoff are not claimed.

FlaxC uses its DR evaluation style with a documented internal-settling assumption. Balsa dual-rail templates use different indication structures. The DR label alone does not establish equivalent delay-insensitivity or bending robustness.

The historical reference mixed densities, hierarchy guides and older activity selection. Changes from that table combine several controls; they are not isolated loading-policy savings. Source multiplier architectures also differ. Do not present this as an intrinsic ranking of languages.

| Circuit | Balsa bundled: area / µW / cells | Balsa DR: area / µW / cells | FlaxC DR: area / µW / cells |
|---|---:|---:|---:|
| threshold8 | 0.15992 / 72.65 / 501 | 0.39688 / 165.56 / 1,399 | 0.31264 / 118.02 / 1,070 |
| iir8 | 0.15928 / 88.09 / 496 | 0.40440 / 179.79 / 1,443 | 0.47152 / 184.53 / 1,608 |
| accumulator8 | 0.20344 / 128.57 / 595 | 0.48424 / 216.44 / 1,758 | 0.66016 / 266.18 / 2,296 |
| count10b | 0.13592 / 51.72 / 479 | 0.23744 / 95.51 / 856 | 0.30664 / 117.85 / 1,059 |
| pingpong | 0.15832 / 107.72 / 441 | 0.28784 / 118.10 / 1,035 | 0.27944 / 103.82 / 980 |
| decision_tree8 | 0.38872 / 155.49 / 1,280 | 1.35584 / 582.96 / 4,692 | 0.42304 / 163.74 / 1,495 |
| alu8 | 0.42176 / 171.58 / 1,426 | PHYSICAL_FAILED | 1.27736 / 508.15 / 4,205 |
| gcd8 | 0.43208 / 189.32 / 1,258 | PHYSICAL_FAILED | PHYSICAL_FAILED |
| quadratic | 0.82624 / 301.66 / 2,450 | 3.42536 / 1909.17 / 11,952 | 0.89384 / 306.83 / 2,689 |
| dot4_stream | 0.83536 / 342.74 / 2,418 | 2.68208 / 1199.82 / 9,539 | 1.29160 / 515.80 / 4,108 |
| cubic | 1.20624 / 499.44 / 3,414 | PHYSICAL_FAILED | PHYSICAL_FAILED |

Area is active standard-cell area in mm², excluding fillers; core/die outlines are separate fields in CSV/JSON.

![Area](figures/01_active_area.png)
![Power](figures/02_modeled_power.png)
![Qualification](figures/03_qualification.png)

![Area composition](figures/04_area_composition.png)

## threshold8

Both compute the same runtime threshold/flag contract. Encoding, comparator templates, completion, storage and target mappings remain candidate causes; per-instance attribution has not been completed for this new case.

| Flow | Active cells | Load cells | Area mm² | Modeled µW | Status |
|---|---:|---:|---:|---:|---|
| Balsa bundled | 501 | 215 | 0.15992 | 72.65380 | PASS |
| Balsa DR | 1,399 | 536 | 0.39688 | 165.55987 | PASS |
| FlaxC DR | 1,070 | 410 | 0.31264 | 118.01890 | PASS |

Dedicated-load area shares: Balsa bundled 28.2%, Balsa DR 34.8%, FlaxC DR 30.7%. These are area shares, not power attribution.
Reconstructed dedicated-load leakage (µW): Balsa bundled 13.232, Balsa DR 21.057, FlaxC DR 11.337. This is a Liberty/VCD model attribution, not independent analog measurement or total load-cell dynamic power.
Measured workload features: `{"above": 41, "below": 22, "equal": 1}`.
Protected delay cells / area share: Balsa bundled 64 / 16.0%, Balsa DR 0 / 0.0%, FlaxC DR 0 / 0.0%. These implement the existing bundled target margin, not an intrinsic language requirement or proven minimum.

FlaxC/Balsa DR ratios: active area 0.788×; modeled power 0.713×. Remaining non-load areas: Balsa DR 0.25896 mm²; FlaxC 0.21664 mm².
The native mapped-before-constraints metrics and routed cell histograms in the evidence JSON locate costs before/after physical optimization. Higher-level ownership, decomposition and sizing still need tracing before attributing the whole difference to a compiler method.

## iir8

Both implement clear/load/half-sum-update/hold, but FlaxC explicitly copies sample/mode out of cmd while Balsa directly reads request fields. The compiled logical counts are 41 FlaxC register bits versus 27 Balsa variable bits (plus distinct control structures). Source-copy and generated-selector contributions need separate controls. See the [source audit](../../docs/SOURCE-ARTIFACT-AUDIT.md); no isolated saving is claimed.

| Flow | Active cells | Load cells | Area mm² | Modeled µW | Status |
|---|---:|---:|---:|---:|---|
| Balsa bundled | 496 | 190 | 0.15928 | 88.08802 | PASS |
| Balsa DR | 1,443 | 549 | 0.40440 | 179.78526 | PASS |
| FlaxC DR | 1,608 | 601 | 0.47152 | 184.52948 | PASS |

Dedicated-load area shares: Balsa bundled 27.0%, Balsa DR 32.6%, FlaxC DR 28.8%. These are area shares, not power attribution.
Reconstructed dedicated-load leakage (µW): Balsa bundled 8.622, Balsa DR 23.161, FlaxC DR 18.481. This is a Liberty/VCD model attribution, not independent analog measurement or total load-cell dynamic power.
Measured workload features: `{"clear": 16, "hold": 16, "load": 16, "update": 16}`.
Protected delay cells / area share: Balsa bundled 48 / 12.1%, Balsa DR 0 / 0.0%, FlaxC DR 0 / 0.0%. These implement the existing bundled target margin, not an intrinsic language requirement or proven minimum.

FlaxC/Balsa DR ratios: active area 1.166×; modeled power 1.026×. Remaining non-load areas: Balsa DR 0.27256 mm²; FlaxC 0.33552 mm².
The native mapped-before-constraints metrics and routed cell histograms in the evidence JSON locate costs before/after physical optimization. Higher-level ownership, decomposition and sizing still need tracing before attributing the whole difference to a compiler method.

## accumulator8

Both implement modulo-256 clear/load/add/hold. FlaxC copies a/b/op although b is never read after its write; Balsa directly accesses request fields. This authored-source difference needs a normalized control before treating the whole gap as a method cost. The activity includes add wraparound; see the [source audit](../../docs/SOURCE-ARTIFACT-AUDIT.md).

| Flow | Active cells | Load cells | Area mm² | Modeled µW | Status |
|---|---:|---:|---:|---:|---|
| Balsa bundled | 595 | 225 | 0.20344 | 128.57492 | PASS |
| Balsa DR | 1,758 | 663 | 0.48424 | 216.44385 | PASS |
| FlaxC DR | 2,296 | 848 | 0.66016 | 266.18036 | PASS |

Dedicated-load area shares: Balsa bundled 24.6%, Balsa DR 31.4%, FlaxC DR 28.8%. These are area shares, not power attribution.
Reconstructed dedicated-load leakage (µW): Balsa bundled 9.818, Balsa DR 32.557, FlaxC DR 33.804. This is a Liberty/VCD model attribution, not independent analog measurement or total load-cell dynamic power.
Measured workload features: `{"add": 16, "add-wrap": 8, "clear": 16, "hold": 16, "load": 16}`.
Protected delay cells / area share: Balsa bundled 64 / 12.6%, Balsa DR 0 / 0.0%, FlaxC DR 0 / 0.0%. These implement the existing bundled target margin, not an intrinsic language requirement or proven minimum.

FlaxC/Balsa DR ratios: active area 1.363×; modeled power 1.230×. Remaining non-load areas: Balsa DR 0.33224 mm²; FlaxC 0.46992 mm².
The native mapped-before-constraints metrics and routed cell histograms in the evidence JSON locate costs before/after physical optimization. Higher-level ownership, decomposition and sizing still need tracing before attributing the whole difference to a compiler method.

## count10b

Original preset profiles are preserved: Balsa uses command scratch storage and parallel output/update; FlaxC uses sequential self-update. This is separate from the earlier matched-source counter experiment.

| Flow | Active cells | Load cells | Area mm² | Modeled µW | Status |
|---|---:|---:|---:|---:|---|
| Balsa bundled | 479 | 190 | 0.13592 | 51.72142 | PASS |
| Balsa DR | 856 | 328 | 0.23744 | 95.50806 | PASS |
| FlaxC DR | 1,059 | 396 | 0.30664 | 117.85167 | PASS |

Dedicated-load area shares: Balsa bundled 29.1%, Balsa DR 33.2%, FlaxC DR 29.2%. These are area shares, not power attribution.
Reconstructed dedicated-load leakage (µW): Balsa bundled 11.263, Balsa DR 13.914, FlaxC DR 12.603. This is a Liberty/VCD model attribution, not independent analog measurement or total load-cell dynamic power.
Measured workload features: `{"down": 24, "down-wrap": 8, "load": 16, "up": 24, "up-wrap": 8}`.
Protected delay cells / area share: Balsa bundled 48 / 14.1%, Balsa DR 0 / 0.0%, FlaxC DR 0 / 0.0%. These implement the existing bundled target margin, not an intrinsic language requirement or proven minimum.

FlaxC/Balsa DR ratios: active area 1.291×; modeled power 1.234×. Remaining non-load areas: Balsa DR 0.15856 mm²; FlaxC 0.21704 mm².
The native mapped-before-constraints metrics and routed cell histograms in the evidence JSON locate costs before/after physical optimization. Higher-level ownership, decomposition and sizing still need tracing before attributing the whole difference to a compiler method.

## pingpong

Two communicating processes implement a byte increment. Earlier controlled studies traced feedback-buffer and redundant-load artifacts; the existing corrected layout is reused here with a new explicitly covered workload.

| Flow | Active cells | Load cells | Area mm² | Modeled µW | Status |
|---|---:|---:|---:|---:|---|
| Balsa bundled | 441 | 172 | 0.15832 | 107.72226 | PASS |
| Balsa DR | 1,035 | 401 | 0.28784 | 118.09643 | PASS |
| FlaxC DR | 980 | 366 | 0.27944 | 103.82330 | PASS |

Dedicated-load area shares: Balsa bundled 24.8%, Balsa DR 32.8%, FlaxC DR 30.3%. These are area shares, not power attribution.
Reconstructed dedicated-load leakage (µW): Balsa bundled 6.766, Balsa DR 16.879, FlaxC DR 12.844. This is a Liberty/VCD model attribution, not independent analog measurement or total load-cell dynamic power.
Measured workload features: `{"ordinary": 58, "wrap": 6}`.
Protected delay cells / area share: Balsa bundled 48 / 12.1%, Balsa DR 0 / 0.0%, FlaxC DR 0 / 0.0%. These implement the existing bundled target margin, not an intrinsic language requirement or proven minimum.

FlaxC/Balsa DR ratios: active area 0.971×; modeled power 0.879×. Remaining non-load areas: Balsa DR 0.19344 mm²; FlaxC 0.19464 mm².
The native mapped-before-constraints metrics and routed cell histograms in the evidence JSON locate costs before/after physical optimization. Higher-level ownership, decomposition and sizing still need tracing before attributing the whole difference to a compiler method.

## decision_tree8

Both implement the same eight-leaf decision tree with unequal logic-path depths. All leaves are exercised; this does not establish bending robustness or qualified path-delay comparisons.

| Flow | Active cells | Load cells | Area mm² | Modeled µW | Status |
|---|---:|---:|---:|---:|---|
| Balsa bundled | 1,280 | 428 | 0.38872 | 155.48896 | PASS |
| Balsa DR | 4,692 | 1,680 | 1.35584 | 582.95896 | PASS |
| FlaxC DR | 1,495 | 586 | 0.42304 | 163.73583 | PASS |

Dedicated-load area shares: Balsa bundled 22.4%, Balsa DR 36.3%, FlaxC DR 32.1%. These are area shares, not power attribution.
Reconstructed dedicated-load leakage (µW): Balsa bundled 34.142, Balsa DR 61.696, FlaxC DR 22.811. This is a Liberty/VCD model attribution, not independent analog measurement or total load-cell dynamic power.
Measured workload features: `{"leaf-1": 13, "leaf-2": 6, "leaf-3": 13, "leaf-4": 8, "leaf-5": 5, "leaf-6": 5, "leaf-7": 8, "leaf-8": 6}`.
Protected delay cells / area share: Balsa bundled 64 / 6.6%, Balsa DR 0 / 0.0%, FlaxC DR 0 / 0.0%. These implement the existing bundled target margin, not an intrinsic language requirement or proven minimum.

FlaxC/Balsa DR ratios: active area 0.312×; modeled power 0.281×. Remaining non-load areas: Balsa DR 0.86352 mm²; FlaxC 0.28736 mm².
The native mapped-before-constraints metrics and routed cell histograms in the evidence JSON locate costs before/after physical optimization. Higher-level ownership, decomposition and sizing still need tracing before attributing the whole difference to a compiler method.

## alu8

Both implement addition, absolute difference, XOR and minimum. The workload exercises every operation and both operand-order branches. Operator/completion and selection templates need separate attribution.

| Flow | Active cells | Load cells | Area mm² | Modeled µW | Status |
|---|---:|---:|---:|---:|---|
| Balsa bundled | 1,426 | 472 | 0.42176 | 171.58093 | PASS |
| Balsa DR | — | — | — | — | PHYSICAL_FAILED |
| FlaxC DR | 4,205 | 1,632 | 1.27736 | 508.14935 | PASS |

- Balsa DR: Native rejected checks: drc_passed. Original stage diagnostic: Unresolved tool errors in runs/demos/reference-v2-alu8-20261201/alu8/balsa-dual-rail/innovus-console.log: []

Dedicated-load area shares: Balsa bundled 23.7%, FlaxC DR 29.7%. These are area shares, not power attribution.
Reconstructed dedicated-load leakage (µW): Balsa bundled 31.610, FlaxC DR 36.302. This is a Liberty/VCD model attribution, not independent analog measurement or total load-cell dynamic power.
Measured workload features: `{"abs": 19, "abs-ge": 11, "abs-lt": 8, "add": 10, "min": 15, "min-ge": 7, "min-lt": 8, "xor": 20}`.
Protected delay cells / area share: Balsa bundled 32 / 3.0%, FlaxC DR 0 / 0.0%. These implement the existing bundled target margin, not an intrinsic language requirement or proven minimum.

## gcd8

Both use iterative Euclidean subtraction with zero/equal cases. Loop control, guard snapshots, read/write qualification and cell mapping can differ despite the same algorithm.

| Flow | Active cells | Load cells | Area mm² | Modeled µW | Status |
|---|---:|---:|---:|---:|---|
| Balsa bundled | 1,258 | 503 | 0.43208 | 189.32218 | PASS |
| Balsa DR | — | — | — | — | PHYSICAL_FAILED |
| FlaxC DR | — | — | — | — | PHYSICAL_FAILED |

- Balsa DR: Native rejected checks: drc_passed. Original stage diagnostic: Unresolved tool errors in runs/demos/reference-v2-gcd8-20261201/gcd8/balsa-dual-rail/innovus-console.log: []
- FlaxC DR: Native rejected checks: drc_passed. Original stage diagnostic: Unresolved tool errors in runs/demos/reference-v2-gcd8-20261201/gcd8/flaxc/innovus-console.log: []

Dedicated-load area shares: Balsa bundled 24.6%. These are area shares, not power attribution.
Reconstructed dedicated-load leakage (µW): Balsa bundled 29.256. This is a Liberty/VCD model attribution, not independent analog measurement or total load-cell dynamic power.
Measured workload features: `{"a-gt": 10, "a-lt": 6, "coprime": 7, "equal": 47, "zero-input": 2}`.
Protected delay cells / area share: Balsa bundled 112 / 10.4%. These implement the existing bundled target margin, not an intrinsic language requirement or proven minimum.

## quadratic

Balsa explicitly iterates its square helper; FlaxC uses native multiplication. Balsa is not inherently required to be bit serial. Match architecture before assigning the gap to HLS.

| Flow | Active cells | Load cells | Area mm² | Modeled µW | Status |
|---|---:|---:|---:|---:|---|
| Balsa bundled | 2,450 | 808 | 0.82624 | 301.66201 | PASS |
| Balsa DR | 11,952 | 4,395 | 3.42536 | 1909.16572 | PASS |
| FlaxC DR | 2,689 | 1,007 | 0.89384 | 306.83407 | PASS |

Dedicated-load area shares: Balsa bundled 19.9%, Balsa DR 33.8%, FlaxC DR 26.9%. These are area shares, not power attribution.
Reconstructed dedicated-load leakage (µW): Balsa bundled 37.029, Balsa DR 164.830, FlaxC DR 47.746. This is a Liberty/VCD model attribution, not independent analog measurement or total load-cell dynamic power.
Measured workload features: `{"interior": 62, "maximum": 1, "zero": 1}`.
Protected delay cells / area share: Balsa bundled 144 / 7.0%, Balsa DR 0 / 0.0%, FlaxC DR 0 / 0.0%. These implement the existing bundled target margin, not an intrinsic language requirement or proven minimum.

FlaxC/Balsa DR ratios: active area 0.261×; modeled power 0.161×. Remaining non-load areas: Balsa DR 2.26920 mm²; FlaxC 0.65320 mm².
The native mapped-before-constraints metrics and routed cell histograms in the evidence JSON locate costs before/after physical optimization. Higher-level ownership, decomposition and sizing still need tracing before attributing the whole difference to a compiler method.

## dot4_stream

Four streamed operand pairs feed one result. Balsa uses an explicit iterative multiplier helper; FlaxC uses native multiplication. Both reuse computation across pairs; different helper/control implementations remain source-architecture confounders.

| Flow | Active cells | Load cells | Area mm² | Modeled µW | Status |
|---|---:|---:|---:|---:|---|
| Balsa bundled | 2,418 | 883 | 0.83536 | 342.73785 | PASS |
| Balsa DR | 9,539 | 3,606 | 2.68208 | 1199.82239 | PASS |
| FlaxC DR | 4,108 | 1,503 | 1.29160 | 515.79830 | PASS |

Dedicated-load area shares: Balsa bundled 22.7%, Balsa DR 33.0%, FlaxC DR 27.0%. These are area shares, not power attribution.
Reconstructed dedicated-load leakage (µW): Balsa bundled 36.816, Balsa DR 148.949, FlaxC DR 37.397. This is a Liberty/VCD model attribution, not independent analog measurement or total load-cell dynamic power.
Measured workload features: `{"maximum-inputs": 1, "multiple-products": 33, "single-product": 23, "zero": 8}`.
Protected delay cells / area share: Balsa bundled 224 / 10.7%, Balsa DR 0 / 0.0%, FlaxC DR 0 / 0.0%. These implement the existing bundled target margin, not an intrinsic language requirement or proven minimum.

FlaxC/Balsa DR ratios: active area 0.482×; modeled power 0.430×. Remaining non-load areas: Balsa DR 1.79632 mm²; FlaxC 0.94280 mm².
The native mapped-before-constraints metrics and routed cell histograms in the evidence JSON locate costs before/after physical optimization. Higher-level ownership, decomposition and sizing still need tracing before attributing the whole difference to a compiler method.

## cubic

The source multiplier architectures differ: Balsa uses an explicit iterative helper, while FlaxC uses native arithmetic expressions. Both use Horner evaluation. This large architecture/indication/template mixture is not an intrinsic compiler ranking.

| Flow | Active cells | Load cells | Area mm² | Modeled µW | Status |
|---|---:|---:|---:|---:|---|
| Balsa bundled | 3,414 | 1,246 | 1.20624 | 499.43863 | PASS |
| Balsa DR | — | — | — | — | PHYSICAL_FAILED |
| FlaxC DR | — | — | — | — | PHYSICAL_FAILED |

- Balsa DR: Native rejected checks: drc_passed. Original stage diagnostic: Unresolved tool errors in runs/demos/reference-v2-cubic-20261201/cubic/balsa-dual-rail/innovus-console.log: []
- FlaxC DR: Native rejected checks: connectivity_passed. Original stage diagnostic: Unresolved tool errors in runs/demos/reference-v2-cubic-20261201/cubic/flaxc/innovus-console.log: []

Dedicated-load area shares: Balsa bundled 23.2%. These are area shares, not power attribution.
Reconstructed dedicated-load leakage (µW): Balsa bundled 55.560. This is a Liberty/VCD model attribution, not independent analog measurement or total load-cell dynamic power.
Measured workload features: `{"maximum-inputs": 1, "x-nonzero": 63, "x-zero": 1, "zero-coefficients": 2}`.
Protected delay cells / area share: Balsa bundled 240 / 8.0%. These implement the existing bundled target margin, not an intrinsic language requirement or proven minimum.

## Reproduce

Run the immutable plan and independent collection as described in the rollout protocol. To package a fresh validated collection and regenerate figures:

```bash
source scripts/_env.sh
python3 flow/reference_publish.py runs/reference-v2-collection --output published-results/reference-v2-new
./scripts/plot-reference published-results/reference-v2-new/results.json --output published-results/reference-v2-new/figures
```

Use fresh output names. Raw native databases, PDK files, machine paths and waveforms remain outside Git. Failures and historical values are preserved.


[Cross-circuit completion comparison](../../docs/COMPLETION-ACROSS-CIRCUITS.md) traces the first six qualified pairs. [Rejections and next experiments](../../docs/REFERENCE-V2-FAILURES.md) distinguish routing shorts/dangling-wire checks from functional verification, and describe the separately unqualified reconciliation candidate.

# Final-load reconciliation controls

**6/6 rows qualified.** Historical reference tables remain unchanged.

The run completed with no rejected rows. [Matched bulk-parent comparison](paired-README.md)
checks all six input graphs and required final load multisets. The prior two GCD
DR shorts are absent; their new full replays and covered power also qualify.
No compiler/source, density, load requirement or target-specific net repair changed.
All four qualified parent pairs have identical cell counts/areas and power changes
below 0.003%. This is a robustness improvement, not a demonstrated PPA saving.
Identical starting placement/routes are not established, so no unique command is
claimed as the cause of the old shorts. The original 28/33 reference remains unchanged.

[CSV](results.csv) · [Evidence/provenance JSON](results.json) · [Rollout protocol](../../docs/REFERENCE-V2-ROLLOUT.md)

PASS requires the full independent functional fixture at all three routed corners, native electrical/geometry checks, retained cut-input SDF arcs, checked explicit nominal activity/power, identical cross-flow stimuli and known dummy-load input states during measurement. Finite tests are not formal proof.

Policies: explicit feedback cuts, reconciled final dummy loads (retaining exact matches), ungrouped placement. Preset sources are unchanged. Both circuits use 50% utilization. Pingpong physical jobs used two cores; GCD used four. Native power uses one core; all jobs ran sequentially at low priority.

Power uses 64 measured operations after explicit warmup, nominal 1.50 V / 25 C library/RC models, synthetic serial request/ack stimulus, 1,750 ns supplier response and 100,000 ns output hold. Branch/operation coverage is reported, not representative application activity. Negative-delay clamping remains accepted; analog, bending, full timing-model, peak-power, antenna and Calibre signoff are not claimed.

FlaxC uses its DR evaluation style with a documented internal-settling assumption. Balsa dual-rail templates use different indication structures. The DR label alone does not establish equivalent delay-insensitivity or bending robustness.

The historical reference mixed densities, hierarchy guides and older activity selection. Changes from that table combine several controls; they are not isolated loading-policy savings. Source multiplier architectures also differ. Do not present this as an intrinsic ranking of languages.

| Circuit | Balsa bundled: area / µW / cells | Balsa DR: area / µW / cells | FlaxC DR: area / µW / cells |
|---|---:|---:|---:|
| pingpong | 0.15832 / 107.72 / 441 | 0.28784 / 118.10 / 1,035 | 0.27944 / 103.82 / 980 |
| gcd8 | 0.43208 / 189.32 / 1,258 | 1.70008 / 729.03 / 5,981 | 1.22008 / 488.75 / 4,036 |

Area is active standard-cell area in mm², excluding fillers; core/die outlines are separate fields in CSV/JSON.

![Area](figures/01_active_area.png)
![Power](figures/02_modeled_power.png)
![Qualification](figures/03_qualification.png)

![Area composition](figures/04_area_composition.png)

## pingpong

Two communicating processes implement a byte increment. Earlier controlled studies traced feedback-buffer and redundant-load artifacts; the existing corrected layout is reused here with a new explicitly covered workload.

| Flow | Active cells | Load cells | Area mm² | Modeled µW | Status |
|---|---:|---:|---:|---:|---|
| Balsa bundled | 441 | 172 | 0.15832 | 107.72496 | PASS |
| Balsa DR | 1,035 | 401 | 0.28784 | 118.09686 | PASS |
| FlaxC DR | 980 | 366 | 0.27944 | 103.82042 | PASS |

Dedicated-load area shares: Balsa bundled 24.8%, Balsa DR 32.8%, FlaxC DR 30.3%. These are area shares, not power attribution.
Reconstructed dedicated-load leakage (µW): Balsa bundled 6.762, Balsa DR 16.877, FlaxC DR 12.842. This is a Liberty/VCD model attribution, not independent analog measurement or total load-cell dynamic power.
Measured workload features: `{"ordinary": 58, "wrap": 6}`.
Protected delay cells / area share: Balsa bundled 48 / 12.1%, Balsa DR 0 / 0.0%, FlaxC DR 0 / 0.0%. These implement the existing bundled target margin, not an intrinsic language requirement or proven minimum.

FlaxC/Balsa DR ratios: active area 0.971×; modeled power 0.879×. Remaining non-load areas: Balsa DR 0.19344 mm²; FlaxC 0.19464 mm².
The native mapped-before-constraints metrics and routed cell histograms in the evidence JSON locate costs before/after physical optimization. Higher-level ownership, decomposition and sizing still need tracing before attributing the whole difference to a compiler method.

## gcd8

Both use iterative Euclidean subtraction with zero/equal cases. Loop control, guard snapshots, read/write qualification and cell mapping can differ despite the same algorithm.

| Flow | Active cells | Load cells | Area mm² | Modeled µW | Status |
|---|---:|---:|---:|---:|---|
| Balsa bundled | 1,258 | 503 | 0.43208 | 189.32053 | PASS |
| Balsa DR | 5,981 | 2,268 | 1.70008 | 729.02997 | PASS |
| FlaxC DR | 4,036 | 1,529 | 1.22008 | 488.75115 | PASS |

Dedicated-load area shares: Balsa bundled 24.6%, Balsa DR 33.9%, FlaxC DR 28.7%. These are area shares, not power attribution.
Reconstructed dedicated-load leakage (µW): Balsa bundled 29.257, Balsa DR 85.323, FlaxC DR 39.748. This is a Liberty/VCD model attribution, not independent analog measurement or total load-cell dynamic power.
Measured workload features: `{"a-gt": 10, "a-lt": 6, "coprime": 7, "equal": 47, "zero-input": 2}`.
Protected delay cells / area share: Balsa bundled 112 / 10.4%, Balsa DR 0 / 0.0%, FlaxC DR 0 / 0.0%. These implement the existing bundled target margin, not an intrinsic language requirement or proven minimum.

FlaxC/Balsa DR ratios: active area 0.718×; modeled power 0.670×. Remaining non-load areas: Balsa DR 1.12376 mm²; FlaxC 0.86984 mm².
The native mapped-before-constraints metrics and routed cell histograms in the evidence JSON locate costs before/after physical optimization. Higher-level ownership, decomposition and sizing still need tracing before attributing the whole difference to a compiler method.

## Reproduce

Run the immutable plan and independent collection as described in the rollout protocol. To package a fresh validated collection and regenerate figures:

```bash
source scripts/_env.sh
python3 flow/reference_publish.py runs/reference-v2-collection --output published-results/reference-v2-new
./scripts/plot-reference published-results/reference-v2-new/results.json --output published-results/reference-v2-new/figures
```

Use fresh output names. Raw native databases, PDK files, machine paths and waveforms remain outside Git. Failures and historical values are preserved.


## Root cause and scope

The shared flow previously removed/recreated many already-correct owned load
cells late in routing. Reconciliation keeps exact net/type/input matches and
removes/adds only the surplus/deficit, with the same fresh all-corner target
load multiset. The schema-2 checker compares typed endpoint groups instead of
unstable net labels and separately verifies load destinations. The first attempt's
three checker failures and the later AFS/native-power timeout are preserved in
separate publications; no failed run was relabeled green.

The new GCD rows are valid implementations of the original sources under the
stated clamping/finite-test assumptions. GCD sources still contain generic
source-template choices (including unused FlaxC field/state assignments), so
this is not a source-normalized compiler ranking. Different indication assumptions
also remain. Balsa ALU/cubic earlier routing violations and FlaxC cubic dangling
wires were not tested or repaired by this six-case control.

The next approved study uses matched IIR/accumulator source profiles to separate
authored field copies from generated control/storage and physical costs. See
[the source-control protocol](../../docs/SOURCE-COPY-CONTROLS.md).

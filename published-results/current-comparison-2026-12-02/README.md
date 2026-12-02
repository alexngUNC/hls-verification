# Current completed physical comparisons — 2 December 2026

**Nine circuits / 27 selected implementations pass in all three flows.** This view includes the later qualified GCD results. Historical snapshots are preserved. No EDA jobs were run to make this report.

[CSV](results.csv) · [Selection and provenance](results.json) · [Area plot](figures/01_active_area.png) · [Power plot](figures/02_modeled_power.png) · [Qualification/investigation plot](figures/03_qualification_status.png)

Each measurement cell below is **active area mm² / modeled µW / active cell count**. PASS includes DRC/connectivity/electrical, expected-output and protocol replay at all three routed corners, covered activity/power and known load-input states, under the accepted negative-delay-clamping assumption. This consolidates saved qualification; it does not perform fresh raw-artifact qualification.

**✓ Investigated** means traced component costs or a controlled physical experiment helps explain differences. It does not mean the entire gap is causally explained or an optimization saving proved. **Partial** means initial source/inventory observations or flow qualification, with synthesis-method attribution still incomplete.

| Circuit | Balsa bundled | Balsa DR | FlaxC DR | Difference investigation |
|---|---:|---:|---:|---|
| threshold8 | 0.15992 / 72.65 / 501 | 0.39688 / 165.56 / 1,399 | 0.31264 / 118.02 / 1,070 | Partial |
| iir8 | 0.15928 / 88.07 / 496 | 0.40440 / 179.78 / 1,443 | 0.47152 / 184.54 / 1,608 | ✓ Investigated |
| accumulator8 | 0.20344 / 128.51 / 595 | 0.48424 / 216.45 / 1,758 | 0.66016 / 266.20 / 2,296 | ✓ Investigated |
| count10b | 0.13592 / 51.72 / 479 | 0.23744 / 95.51 / 856 | 0.30664 / 117.85 / 1,059 | ✓ Investigated |
| pingpong | 0.15832 / 107.72 / 441 | 0.28784 / 118.10 / 1,035 | 0.27944 / 103.82 / 980 | ✓ Investigated |
| decision_tree8 | 0.38872 / 155.49 / 1,280 | 1.35584 / 582.96 / 4,692 | 0.42304 / 163.74 / 1,495 | ✓ Investigated |
| quadratic | 0.82624 / 301.66 / 2,450 | 3.42536 / 1909.17 / 11,952 | 0.89384 / 306.83 / 2,689 | Partial |
| dot4_stream | 0.83536 / 342.74 / 2,418 | 2.68208 / 1199.82 / 9,539 | 1.29160 / 515.80 / 4,108 | ✓ Investigated |
| gcd8 | 0.43208 / 189.32 / 1,258 | 1.70008 / 729.03 / 5,981 | 1.22008 / 488.75 / 4,036 | Partial |

## What the investigations establish

| Circuit | Evidence | Scope |
|---|---|---|
| threshold8 | [Investigation](../../docs/COMPLETION-ACROSS-CIRCUITS.md) | Completion-AND inventory is traced (50 Balsa DR / 60 FlaxC); full physical-gap attribution is incomplete. |
| iir8 | [Investigation](https://github.com/alexngUNC/hls-verification/blob/reconcile-final-loads/docs/PHYSICAL-SOURCE-CONTROL-ANALYSIS.md) | Verified copy removal plus completion sharing, selector storage and join-cost tracing; named variants are separate from preset rows. |
| accumulator8 | [Investigation](https://github.com/alexngUNC/hls-verification/blob/reconcile-final-loads/docs/PHYSICAL-SOURCE-CONTROL-ANALYSIS.md) | Verified unused-write/copy removal plus completion and tree-arity accounting; current component costs are not promised savings. |
| count10b | [Investigation](../../docs/COUNTER-WRITE-COMPLETION.md) | Original-preset inventory plus separate source-matched counter controls trace write completion and tree arity; variant counts differ from the preset. |
| pingpong | [Investigation](../../docs/METHODOLOGY-AUDIT.md) | Controlled feedback/loading/placement and FlaxC DR/DIMS experiments identify flow/mapping/indication effects; residual method costs remain. |
| decision_tree8 | [Investigation](../../docs/COMPLETION-ACROSS-CIRCUITS.md#decision-tree-computational-c3-templates-dominate-another-cost-location) | Computational C3 hierarchy is bound to native area versus an AIG-based implementation; equivalent replacement savings are unproved. |
| quadratic | [Investigation](../../docs/PHYSICAL-DIFFERENCES-SUMMARY.md) | Source inspection identifies iterative Balsa squaring versus FlaxC native multiplication; no architecture-matched physical control. |
| dot4_stream | [Investigation](https://github.com/alexngUNC/hls-verification/blob/reconcile-final-loads/docs/DOT-MULTIPLIER-ARCHITECTURE.md) | Additional expanded bundled Balsa control quantifies architecture cost; expanded DR fails DRC, so matched DR/DR physical comparison remains incomplete. |
| gcd8 | [Investigation](https://github.com/alexngUNC/hls-verification/blob/reconcile-final-loads/published-results/reconciliation-controls-2026-12-02/README.md#gcd8) | New loading-policy cohort fully qualifies; higher-level attribution of the remaining HLS-method area/power gap is pending. |

## Which runs are selected

All use explicit feedback cuts and ungrouped placement. The table mixes explicitly declared load-policy cohorts; it is not a claim that all nine ran under reconcile-final. Preset sources remain unchanged. IIR/accumulator use the fresh preset controls, not the optimized FlaxC variants. Within each circuit, all three selected flows use the same load policy and fixture.

| Circuits | Cohort | Load policy | Initial utilization |
|---|---|---|---|
| threshold, decision tree, quadratic, iterative dot | Final corrected reference | rebuild-final | 50% |
| count10b | Final corrected reference | rebuild-final | 45% |
| pingpong, GCD | Qualified loading controls | reconcile-final | 50% |
| IIR, accumulator | Qualified source-control preset baselines | reconcile-final | 50% |

Exact input JSON snapshots and byte hashes are packaged under inputs/. The reference input is the finalized 28/33 cohort, not an earlier branch progress snapshot. Library views, driver/loading and active-constraint identities are checked across cohorts; per-circuit full and measured vectors match across its three flows.

Source arithmetic architecture and native handshake/indication responsibilities can differ. Quadratic and the selected dot use iterative Balsa versus native FlaxC multiplication. Power is nominal library/extracted-RC modeled power on 64 synthetic measured operations after explicit warmup, not silicon/peak power. No qualified delay, bending, analog or full physical/timing signoff is implied.

## Additional implementations, not extra complete three-flow circuits

| Circuit | Flow | Source profile | Area mm² | Modeled µW | Status |
|---|---|---|---:|---:|---|
| iir8 | flaxc | direct-fields | 0.41456 | 162.00 | PASS |
| accumulator8 | flaxc | no-unused-b | 0.61776 | 247.20 | PASS |
| accumulator8 | flaxc | direct-fields | 0.56048 | 224.32 | PASS |
| dot4_stream | balsa-bundled-data | unrolled-multiply | 1.00712 | 387.18 | PASS |
| dot4_stream | balsa-dual-rail | unrolled-multiply | — | — | PHYSICAL_FAILED |

The expanded bundled Balsa dot qualifies; expanded DR fails DRC with three shorts and has no qualified physical metrics. Both pass structural tests. The separate five-row dot comparison preserves that distinction. FlaxC cleanup variants are additional design points, not silently substituted for presets.

## Incomplete circuit triples

| Circuit | Balsa bundled | Balsa DR | FlaxC DR |
|---|---|---|---|
| alu8 | PASS | PHYSICAL_FAILED | PASS |
| cubic | PASS | PHYSICAL_FAILED | PHYSICAL_FAILED |

ALU Balsa DR and cubic Balsa DR failed DRC. Cubic FlaxC was rejected for connectivity-report dangling-wire warnings, not reported opens. Original GCD failures remain in the reference snapshot; the newer complete GCD cohort is used above.

## Reproduce the reporting, without EDA

From the repository root, choose a fresh output directory:

```bash
python3 flow/current_comparison.py \
  --reference published-results/current-comparison-2026-12-02/inputs/reference.json \
  --reconciled published-results/current-comparison-2026-12-02/inputs/reconciled.json \
  --source-controls published-results/current-comparison-2026-12-02/inputs/source-controls.json \
  --source-plan published-results/current-comparison-2026-12-02/inputs/source-plan.json \
  --dot-controls published-results/current-comparison-2026-12-02/inputs/dot-controls.json \
  --output runs/new-current-comparison
python3 flow/current_comparison_plots.py runs/new-current-comparison/results.json \
  --output runs/new-current-comparison/figures
```

Plots require NumPy/Matplotlib. Raw waveforms/databases, installed tools, PDKs and machine paths are not bundled. Historical 01_active_area.png files remain snapshots; use this directory for the consolidated current comparison.

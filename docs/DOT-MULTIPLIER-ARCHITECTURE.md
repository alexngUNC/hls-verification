# Dot product: iterative versus expanded multiplication

Documentation/results are available in this checkout; native experiment commands
use the research branch. See [snapshot and execution scope](RESEARCH-REPORT-SNAPSHOT.md).

This study adds two Balsa architecture controls to the existing corrected-flow
dot-product comparison. It separates a supplied multiplier architecture from
the remaining HLS/template differences. The original presets and both compilers
remain unchanged.

## Implementations

| Profile | Source code | Multiplication architecture | Main source expression |
|---|---|---|---|
| Balsa preset | [dot_stream.balsa](../designs/dot4_stream/dot_stream.balsa) | Eight runtime shift/add iterations per product | Call shared Multiply procedure, then accumulate product |
| Balsa unrolled-multiply | [unrolled-multiply.balsa](../designs/dot4_stream/variants/unrolled-multiply.balsa) | Eight partial products plus seven 16-bit additions, expanded expression network | Accumulate expression-function Multiply(a,b) |
| FlaxC preset | [dot.flx](../designs/dot4_stream/dot.flx) | Compiler expands native multiply into partial products and ripple-carry addition chain | Accumulate u20(u16(a) * u16(b)) |

All use four streamed unsigned-byte pairs per result and the existing 20-bit
output. FlaxC does not instantiate four parallel multipliers for four lanes.
The maximum exact result is 260,100. The multiplication architecture is now
closer, not gate-identical: AIG simplification, Balsa arithmetic templates,
completion, native input roles and indication assumptions remain different.

Source: [new Balsa variant](../designs/dot4_stream/variants/unrolled-multiply.balsa),
[iterative preset](../designs/dot4_stream/dot_stream.balsa),
[FlaxC preset](../designs/dot4_stream/dot.flx).

## Established before APR

- Exhaustive multiplier oracle: **65,536/65,536 byte pairs PASS in Breeze**.
  Expected products use repeated addition, not the implementation expression.
- Full-frame Breeze: **816/816 PASS**.
- Structural Xcelium: **816/816 PASS for bundled Balsa and 816/816 for Balsa DR**,
  with saved VCDs and request/acknowledgement, data-stability and timeout checks.
- Actual generated hierarchy: seven 16-bit adds and eight byte-wide ANDs in
  Multiply, with no storage components or loops within that subtree. Accumulator
  and frame-loop state remain outside the function.
- Across the instantiated Balsa hierarchy, logical variable bits fall from
  **150 in the iterative version to 62 in the expanded version** (both encodings).
  The FlaxC preset reports 63 register bits. These are logical storage counts,
  not physical cell counts or proof that control/indication costs are identical.
- [Reproduction and harness details](../designs/dot4_stream/variants/README.md).

These are finite functional checks, not timing-model or physical qualification.
Zero multiplier storage means zero explicit variables/registers; Balsa DR
operator templates can still contain state-holding C-elements.
Exhaustiveness applies to the multiplier's two byte operands in Breeze, not all
dot-product frames or all hardware/environment timing schedules.

## Approved physical study

- Plan: [dot-multiplier-physical-plan.json](dot-multiplier-physical-plan.json).
- Local state/driver: `runs/dot-multiplier-physical-20261202` and matching
  `.driver.json` / `.driver.log`; the live state is authoritative.
- Physical run: `runs/demos/dot-unrolled-physical-20261202/dot4_stream/BACKEND`.
- Initial functional artifacts: `runs/dot-matched-multiply-20261202` and
  `runs/demos/dot-unrolled-verify-20261202`.
- User approved the two new Balsa physical controls up to eight logical cores.
  The existing runner uses at most four; one low-priority native job at a time.
- Match existing reference settings: 50% utilization, explicit feedback cuts,
  ungrouped placement, **rebuild-final** minimum loads, pinned compilers/library
  views, fixed driver/load constraints and the same full/covered fixtures.
- Independently verify routed expected outputs at typical/slow/fast corners;
  require native electrical/DRC/connectivity and graph/load proof, cut-input SDF
  handling, covered workload power and known load-input states before reporting
  primary physical metrics. Negative-delay clamping remains accepted.
- Workload is the existing 64 measured dot products after three warmup frames.
  Power is a Liberty/extracted-RC estimate, not silicon or representative peak
  application power. No qualified performance/bending comparison is implied.
- No density sweep, target repair, waived failure or compiler modification.

The generic source-study worker now selects the correct Balsa/FlaxC source
override option. Existing eight source-study regression tests pass. This changes
the worker hash: historical completed source-study freezes must be revalidated
at their recorded code version, not silently updated to the new worker.

## Existing physical reference (context, not new results)

| Implementation | Active cells | Cell area mm² | Modeled µW |
|---|---:|---:|---:|
| Balsa bundled, iterative | 2,418 | 0.83536 | 342.73785 |
| Balsa DR, iterative | 9,539 | 2.68208 | 1,199.82239 |
| FlaxC DR, native multiply | 4,108 | 1.29160 | 515.79830 |

[Original corrected reference](../published-results/reference-v2-2026-12-01/results.csv).
All three reference rows qualified; their source identities and results remain
unchanged. The completed new study independently qualifies **one of two**
controls. [Five-row table, plots and evidence](../published-results/dot-multiplier-architecture-2026-12-02/README.md).

## Completed physical results and interpretation

- **Expanded bundled Balsa PASS:** 3,131 active cells, **1.00712 mm²**,
  **387.18163 µW** modeled workload power. It passes 816 frames at each routed
  corner, native physical/electrical and graph/load checks, 67 covered workload
  frames (three warmups plus 64 measured), and known load-input-state auditing.
- Versus iterative bundled Balsa: mapped area **+22.43% before constraints**,
  routed area **+20.56%**, active cells **+29.49%**, modeled power **+12.97%**.
  A substantial difference is already present before APR, rather than being
  solely an unexplained router effect.
- **Expanded Balsa DR rejected:** three final shorts, one MT1 and two MT2.
  Native connectivity and all three accepted corner electrical-limit checks pass.
  The router reports two shorts before final load rebuilding, then three at
  final DRC. Counts do not identify which particular shorts persisted or which
  command caused an additional one. Routed verification/power were not run;
  primary physical metrics remain blank. Structural functional checks still pass.
- One final short joins two separately named tie-low nets; the other two join
  distinct routed signal nets. Equal logical constants do not waive a native
  DRC short. The saved report is `out/reports/drc_gen3.rpt` in the DR run.
- No new density setting, target ECO, cleanup loop, waiver or retry was used.
  This failed row remains distinct from the qualified original iterative DR row.

### Why the bundled area increased despite less storage

The following disjoint native inventory differences sum to the measured
**+0.17176 mm²**. Categories include their mapped/sized cells; they are not
predicted savings obtainable by deleting components.

| Category | Expanded minus iterative area mm² |
|---|---:|
| Computational operator templates | +0.23312 |
| Other control/selection/completion/buffers | +0.06456 |
| Dedicated loads | +0.02880 |
| Tie cells | +0.00352 |
| Variable interfaces including storage/read/write completion | −0.10704 |
| Protected acknowledgement delays | −0.05120 |
| **Total** | **+0.17176** |

The expanded expression network trades runtime reuse for additional arithmetic
and expression-handshake structure. Logical storage falls 150→62 bits, but that
does not outweigh the increased computational/control area in this target.
The variable-interface group includes more than data latches. The broad control
group is not a complete per-gate causal explanation.

Modeled power increases **44.44378 µW**: **44.13287 µW leakage** plus
**0.31092 µW dynamic**. Dedicated-load leakage increases **33.87497 µW** under
the same load policy and workload. Topology, cell mix and input states affect
load leakage; load count or area alone cannot explain the power change. This
is a state-dependent library estimate, not an independent analog measurement.

Expanded bundled Balsa is 22.03% smaller in active area and 24.94% lower in
modeled power than the existing FlaxC DR implementation. That comparison still
mixes bundled versus dual-rail encoding. The expanded Balsa DR rejection means
we do **not** yet have a qualified architecture-matched DR/DR physical comparison.
Do not infer intrinsic compiler superiority from these results.

### Physical-flow controls and script provenance

The independent comparison checks equal library views, active constraints,
driver/loading, full/covered stimuli and coverage. Balsa mappings and optional
expression-optimizer availability match the historical parent. The synthesis
script is unchanged. Three copied helper files differ from the historical run:

- `innovus_pnr_new.tcl` adds reconcile-final branches; rebuild-final executes
  the same reconstruction/placement sequence as before.
- `runtime.tcl` accepts the new policy name.
- `scripts/rebuild_loads.py` adds an optional owned-namespace argument whose
  default remains the historical import-load prefix.

The publication records both versions' hashes. Policy equality is not described
as byte-identical script provenance. Wrapper/launch changes do not establish
identical initial routing or a unique cause of a geometry failure.

## Next steps

1. The approved queue and independent collection are complete: one qualified,
   one rejected; no study/native job remains running. Preserve all attempts.
2. Diagnose DR routing with general flow controls. Two shorts predate final
   loading, so changing load policy alone is not an established solution. A new
   substantial run needs resource approval; do not silently rerun or repair nets.
3. Investigate safe constant-specialized/operator lowering versus AIG
   simplification. The arithmetic architecture now matches more closely, but
   fixed-width templates, expression handshakes and indication still differ.
   No such compiler optimization was implemented or qualified here.
4. Keep both Balsa design points and the failed expanded DR row. Extend matched
   physical comparisons only after geometry and full routed verification pass.

Independent collection and reporting (no EDA):

```bash
source scripts/_env.sh
python3 flow/source_copy_collect.py docs/dot-multiplier-physical-plan.json \
  runs/dot-multiplier-physical-20261202 --output runs/new-dot-collection
python3 flow/dot_multiplier_comparison.py runs/new-dot-collection \
  --reference-root ../hls-verification --output runs/new-dot-comparison
```

These commands require the preserved local study/reference artifacts. A fresh
checkout contains curated tables/figures, not PDK data, installed tools or raw
EDA outputs. Do not relaunch the completed native plan to regenerate a report.

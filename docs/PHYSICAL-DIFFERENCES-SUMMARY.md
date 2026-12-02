# Why the physical results differ: concise summary

**Completed corrected reference:** [28 qualified / five physical rejections](../published-results/reference-v2-2026-12-01/README.md), all 33 attempts finished. Separately, all six reconciliation controls now independently qualify, including both previously shorted GCD DR cases. Matched qualified parents have unchanged area/cell counts and less than 0.003% modeled-power change. The nine approved matched source-copy controls are running next, one native job at a time on two cores. See the [current checkpoint](INVESTIGATION-CHECKPOINT.md).

**New controlled IIR result:** removing FlaxC's explicit field copies, with the
compiler and physical policy held fixed, reduces routed area **12.08%** and
modeled workload power **12.22%**. It accounts for **84.86% of the previous area
gap to Balsa DR** in this experiment: 16.60% excess becomes 2.51%. All four IIR
implementations independently qualify. Write-completion ANDs still differ,
94 FlaxC versus 54 Balsa, after the copies are removed. This isolates both a
source-description effect and a remaining method cost. The accumulator controls
are still running. [Detailed analysis/evidence](https://github.com/alexngUNC/hls-verification/blob/reconcile-final-loads/docs/PHYSICAL-SOURCE-CONTROL-ANALYSIS.md).

We have traced differences to source architecture, generated circuit templates,
and synthesis/APR behavior. The [per-circuit analysis](REFERENCE-ANALYSIS.md)
contains the measured breakdowns for the eleven-circuit reference study.
The [December 1 controlled study](../published-results/methodology-2026-12-01/README.md)
adds ten accepted cases with tables and plots. The additional
[placement control](../published-results/placement-control-2026-12-01/README.md)
passes all three flows and rules out a large guide effect on pingpong.

| Cause | What we found |
|---|---|
| Arithmetic architecture | For dot product, Balsa computes each product iteratively across bits; FlaxC uses a native multiplication expression. Both reuse the product computation across four input pairs. This changes arithmetic hardware, storage, and handshake work. Balsa does **not inherently require** this iterative implementation. |
| Dual-rail synthesis methods | Same-source FlaxC `pingpong` measures 0.27944 mm² / 139.93 µW in DR mode versus 0.50984 mm² / 280.12 µW in DIMS mode. The compiler expands each AIG AND differently; this accounts for 432 extra mapped cells before APR. Balsa uses operator-specific/minterm templates. These are method/configuration differences, not a universal language ranking. |
| Bundled versus dual rail | Balsa bundled data uses single-rail data with separate control and delay elements. Dual rail adds data encoding and completion detection. Actual templates determine the overhead; it is more than simply doubling wires. |
| Counter structure before APR | Matched FlaxC/Balsa DR already differ by 53 AND2 and 56 NOR2 gates before timing constraints or APR. NOR2 roles expose reset/C-element/storage template differences; an all-drive AND audit traces write completion, gated reads, expressions and control separately. These differences were not introduced by an APR repair. |
| Storage and compiler temporaries | Both compilers add eight temporary bits for the counter's self-updates. Source matching matters. A traced compiler difference remains: Balsa selectively buffers conflicting guards, while FlaxC captures every `if` guard (two versus four guard bits in the matched sequential example). |
| Downstream synthesis overhead | Timing reporting recreated automatic loop buffers after cleanup. A qualified correction removes those buffers and associated loads: `pingpong` area falls 31.6% for FlaxC and 16.9% for Balsa DR, reversing their historical ordering. This was a shared-script artifact. |
| Placement guides | Removing inherited hierarchy guides leaves both dual-rail pingpong areas unchanged and changes bundled area by less than 1%. They do not explain the larger gaps in this circuit. |
| Technology mapping and loading | Rebuilding only staged dummy loads passes all three pingpong flows. Area changes by 0–4.5%; modeled power falls 3.6–26.0%. Waveform/Liberty reconstruction explains essentially all the leakage reduction. The residual Balsa DR/FlaxC area gap is mainly load-cell area. This is a shared policy/mapping effect. |

**Source-controlled counter:** with explicit initialization, matching source
profiles, 45% utilization and corrected feedback, the original loading policy
puts FlaxC area about 2.5% above Balsa DR for sequential self-update and 7% above
for scratch/parallel. Rebuilding final loads changes the sequential gap to
about 7.0%; scratch was not rerun with rebuilt loads. The remaining differences
still include mapping/loading effects. [Paired counter control](../published-results/counter-loading-control-2026-12-01/README.md).

The [loading control](../published-results/loading-control-2026-12-01/README.md)
includes a concrete two-inverter → one-inverter example: equal area, much lower
state-dependent leakage. The corrected pingpong DR area gap shrinks from
0.02184 to 0.00840 mm². Counter loading generalization also passes all three flows. Its default
power stimulus was found to contain only loads. A [balanced activity follow-up](../published-results/counter-balanced-workload-2026-12-01/README.md)
passes all three: 80.52 / 116.32 / 117.86 µW for bundled / Balsa DR / FlaxC.
Full functional suites passed. No compiler changes were required for these fixes.

**What remains incomplete:** isolating every contribution across the full study.
Register counts alone do not predict area: per-bit technology costs differ.
Power attribution is less complete than area attribution.

Present these results as comparisons of **our current implementations and flow
configurations**, rather than an isolated ranking of languages or compilers.
Reported area in these controls is active cell area; paired die outlines stay
fixed. Power and energy are modeled estimates; routed verification uses the stated
negative-delay clamping assumption and does not qualify analog or bending behavior.

## Investigation priorities

- Complete the eleven-circuit corrected reference and explicit workload
  coverage; separate source-copy effects and remaining mapping/sizing costs. Qualify the bundled target's 16-cell
  write-ack margin; these are engineering policies, not intrinsic compiler costs.
- Extend matched source/architecture controls to arithmetic circuits.
- Evaluate template or compiler changes individually, preserving baseline evidence
  and running the full verification/physical pipeline before claiming a gain.

See the [detailed methodology audit](METHODOLOGY-AUDIT.md) for traced root causes,
qualified results, unresolved assumptions and next experiments.


The [source-artifact audit](SOURCE-ARTIFACT-AUDIT.md) identifies additional
confounders outside APR: copied IIR command fields, an unused accumulator field
write, generic-template state, and arithmetic widths. For IIR, ten copied source
bits plus four generated selectors explain a logical-storage-count difference;
their physical area contribution has not yet been isolated by a source control.


The [counter completion analysis](COUNTER-WRITE-COMPLETION.md) traces a method
choice: write-completion comparisons are built per write site in FlaxC and
shared through the variable interface in Balsa. Their AND2 components occupy
0.02880 versus 0.01600 mm² in the matched counter. This is a cost location, not
an isolated optimization saving or a correctness bug. An earlier X2-only role
split was corrected to include all drive strengths; measured totals were correct.


The [cross-circuit completion audit](COMPLETION-ACROSS-CIRCUITS.md) extends the
write-completion trace to six corrected circuit pairs. It also locates the
decision-tree gap: 392 of 402 Balsa C3s occur inside comparison components. Their
1,608 mapped gates alone occupy 0.47136 mm², before 0.01056 mm² local ties and
separate dedicated loads; the whole FlaxC tree is 0.42304 mm². These are
state-holding computational templates, not removable protocol-only overhead.


The completed dot-product triple measures area 0.83536 / 2.68208 / 1.29160 mm²
and modeled power 342.74 / 1199.82 / 515.80 µW (bundled / Balsa DR / FlaxC DR).
All three pass the declared checks. The source multiplier architectures remain
different, so this is an implementation comparison, not isolated multiplication
synthesis efficiency. Cubic has only a qualified bundled row in this corrected
cohort; its two DR rows are rejected and must not receive numeric comparisons.

The new rejections expose physical-flow robustness work: GCD's first observed
shorts follow late load placement/routing; ALU/cubic Balsa DR already report a
router violation before reconstruction. FlaxC cubic has dangling wire warnings.
The [failure analysis](REFERENCE-V2-FAILURES.md) separates these from HLS logic
and records the unqualified exact-load-reuse candidate. No root cause is being
assigned to a compiler merely from a physical rejection.


The [new source-copy controls](SOURCE-ARTIFACT-AUDIT.md) now isolate compiled
logical counts under the same FlaxC binary: IIR 41→31 bits and accumulator
72→54 after removing authored field copies, leaving four generated selector
bits beyond the existing Balsa counts in each case. These new variants still
require their own simulation and physical measurements; they are not area/power
savings. The nine-case matched physical batch is approved, after qualification
of the six shared-flow controls.

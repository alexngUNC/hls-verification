# Why the physical results differ: concise summary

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
| Storage and compiler temporaries | Both compilers add eight temporary bits for the counter's self-updates. Source matching matters. A traced compiler difference remains: Balsa selectively buffers conflicting guards, while FlaxC captures every `if` guard (two versus four guard bits in the matched sequential example). |
| Downstream synthesis overhead | Timing reporting recreated automatic loop buffers after cleanup. A qualified correction removes those buffers and associated loads: `pingpong` area falls 31.6% for FlaxC and 16.9% for Balsa DR, reversing their historical ordering. This was a shared-script artifact. |
| Placement guides | Removing inherited hierarchy guides leaves both dual-rail pingpong areas unchanged and changes bundled area by less than 1%. They do not explain the larger gaps in this circuit. |
| Technology mapping and loading | Rebuilding only staged dummy loads passes all three pingpong flows. Area changes by 0–4.5%; modeled power falls 3.6–26.0%. Waveform/Liberty reconstruction explains essentially all the leakage reduction. The residual Balsa DR/FlaxC area gap is mainly load-cell area. This is a shared policy/mapping effect. |

**Current source-controlled result:** with explicit initialization, matching
source profiles, 45% utilization and the corrected flow, FlaxC counter area is
about 2.5% above Balsa DR for sequential self-update and 7% above for scratch/
parallel. Those remaining gaps still include mapping and loading effects.

The [loading control](../published-results/loading-control-2026-12-01/README.md)
includes a concrete two-inverter → one-inverter example: equal area, much lower
state-dependent leakage. The corrected pingpong DR area gap shrinks from
0.02184 to 0.00840 mm². Counter loading generalization is in progress.

**What remains incomplete:** isolating every contribution across the full study.
Register counts alone do not predict area: per-bit technology costs differ.
Power attribution is less complete than area attribution.

Present these results as comparisons of **our current implementations and flow
configurations**, rather than an isolated ranking of languages or compilers.
Power and energy are modeled estimates; routed verification uses the stated
negative-delay clamping assumption and does not qualify analog or bending behavior.

## Investigation priorities

- Qualify less conservative loading and the bundled target's 16-cell write-ack
  margin; these are engineering policies, not intrinsic compiler costs.
- Extend matched source/architecture controls to arithmetic circuits.
- Evaluate template or compiler changes individually, preserving baseline evidence
  and running the full verification/physical pipeline before claiming a gain.

See the [detailed methodology audit](METHODOLOGY-AUDIT.md) for traced root causes,
qualified results, unresolved assumptions and next experiments.

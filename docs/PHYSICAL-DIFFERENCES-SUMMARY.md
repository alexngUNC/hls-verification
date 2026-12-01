# Why the physical results differ: concise summary

We have traced differences to source architecture, generated circuit templates,
and synthesis/APR behavior. The [per-circuit analysis](REFERENCE-ANALYSIS.md)
contains the measured breakdowns for the eleven-circuit reference study.

| Cause | What we found |
|---|---|
| Arithmetic architecture | For dot product, Balsa computes each product iteratively across bits; FlaxC uses a native multiplication expression. Both reuse the product computation across four input pairs. This changes arithmetic hardware, storage, and handshake work. Balsa does **not inherently require** this iterative implementation. |
| Dual-rail synthesis methods | Balsa and FlaxC use different logic and completion templates. For example, Balsa's three-input dual-rail function uses eight three-input C-elements to implement state-holding logic. FlaxC uses a different basic-gate/C-element/latch decomposition. These are substantive circuit-generation differences. |
| Bundled versus dual rail | Balsa bundled data uses single-rail data with separate control and delay elements. Dual rail adds data encoding and completion detection. Actual templates determine the overhead; it is more than simply doubling wires. |
| Storage and compiler temporaries | Some FlaxC circuits retain initialization state, copied fields, and temporary registers. Some originate in our source descriptions; others warrant compiler optimization investigation. They do not explain every area gap. |
| Downstream synthesis overhead | Genus introduces mapped buffers around feedback loops. In `pingpong`, their area difference accounts for about **74% of the FlaxC versus Balsa DR area gap**. Fresh diagnostics confirm that timing reporting recreates them after cleanup in all three flows. Safe physical savings remain unverified. |
| Technology mapping and loading | Cell palettes, drive strengths, and required load cells contribute measurable area. Because the inputs are already structural circuits, Genus preserves much of the HLS-generated architecture. |

**What remains incomplete:** controlled experiments changing one factor at a
time. Source/netlist evidence and measured area decomposition establish concrete
contributors, but do not establish the improvement each proposed change would
deliver. Power attribution is less complete than area attribution.

Present these results as comparisons of **our current implementations and flow
configurations**, rather than an isolated ranking of languages or compilers.
Power and energy are modeled estimates; routed verification uses the stated
negative-delay clamping assumption and does not qualify analog or bending behavior.

## Investigation priorities

- Qualify a consistent handoff after the confirmed feedback-buffer reinsertion:
  timing reports recreate buffers after cleanup, and FlaxC SDF export recreates
  them again after a second cleanup. Separate tool behavior from HLS architecture.
- Compare matched arithmetic architectures and live storage requirements.
- Evaluate template or compiler changes individually, preserving baseline evidence
  and running the full verification/physical pipeline before claiming a gain.

See [feedback-buffer investigation](FEEDBACK-BUFFER-INVESTIGATION.md) for the
follow-up evidence and next experiment.

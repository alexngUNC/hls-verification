# Expanded Balsa multiplier: functional and architecture checks

- [Exhaustive Breeze check](breeze.json): **65,536 byte products PASS**, plus
  **816 dot-product frames PASS**. The product oracle uses repeated addition.
- [Structural Xcelium](structural.json): **816 frames PASS per Balsa encoding**,
  including data, ordering, handshake/stability and timeout checks.
- Generated hierarchy audits:
  [bundled data](architecture-balsa-bundled-data.json) /
  [dual rail](architecture-balsa-dual-rail.json): **seven 16-bit adds, eight
  byte-wide ANDs, zero explicit variable components and zero loops inside Multiply**.
  State-holding terms inside DR arithmetic are not counted as explicit variables.
- Initial exhaustive-harness spelling failure is preserved locally; corrected
  harness completion requires the simulation-stop marker, not just exit zero.
- These are functional/structure results. The separate physical study accepted
  expanded bundled Balsa and rejected expanded DR for routing shorts; see
  [the physical comparison](../dot-multiplier-architecture-2026-12-02/README.md).
  Structural PASS is not routed signoff.

[Source and reproducible checks](../../designs/dot4_stream/variants/README.md) ·
[Physical study protocol](../../docs/DOT-MULTIPLIER-ARCHITECTURE.md).

## View a handshake

From the repository root with Xcelium/SimVision loaded:

```bash
simvision runs/demos/dot-unrolled-verify-20261202/dot4_stream/balsa-bundled-data/verification/abstract/waveforms.vcd
simvision runs/demos/dot-unrolled-verify-20261202/dot4_stream/balsa-dual-rail/verification/abstract/waveforms.vcd
```

Inspect `tb.orq`, `tb.oa` and `tb.od` around the first three output exchanges:
`orq` rises when the result is valid; the bench raises `oa`; the circuit lowers
`orq`; then the bench lowers `oa`. Data must remain stable while valid is held.

| Encoding | First output valid / complete (ns) | Next valid times (ns) | Expected outputs |
|---|---|---|---|
| Bundled | 250145.64 / 250169.18 | 250320.39, 250494.96 | 0, 260100, 70 |
| Dual rail | 250129.26 / 250152.89 | 250284.21, 250438.08 | 0, 260100, 70 |

Check signal names against [the waveform guide](../../docs/WAVEFORMS.md).
These timestamps refer to the structural random-delay model, not routed timing
or a qualified performance comparison. VCDs stay local in ignored runs.

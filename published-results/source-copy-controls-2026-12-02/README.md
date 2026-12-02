# Source-copy controls: compiled evidence

Source-copy controls only; compiled logical counts are not functional verification or physical measurements

| Circuit / variant | Register bits: preset → variant | Abstract primitives: preset → variant | Functional / physical status |
|---|---:|---:|---|
| iir8 / direct-fields | 41 → 31 | 629 → 549 | Not yet verified |
| accumulator8 / no-unused-b | 72 → 64 | 836 → 775 | Not yet verified |
| accumulator8 / direct-fields | 72 → 54 | 836 → 695 | Not yet verified |

The compiler binary, full oracle fixture and physical policy settings match within each pair. Primitive inventories independently match compiler statistics. Oracle validation does not simulate the generated circuit. Abstract counts are not mapped cell counts or area/power savings. No Balsa or FlaxC compiler was edited.

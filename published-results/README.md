# Reference study —27 November 2026

These are curated reference results, not a run from your fresh checkout.
Eleven circuits /33 selected implementations passed the declared native and
finite structural/routed checks, with negative-delay clamping accepted.
Power and energy are model estimates, not silicon measurements.

- [Comparison table](COMPARISON.md), [CSV](comparison.csv).
- [Native/routed check matrix](PHYSICAL-CHECKS.md).
- [Per-circuit explanation and future FlaxC improvements](../docs/REFERENCE-ANALYSIS.md).
- [Area drivers](plots/07_area_drivers.png), [vector PDF](plots/07_area_drivers.pdf).
- [Area](plots/01_active_area.png), [power](plots/02_average_power.png),
  [cell counts](plots/03_cell_counts.png), [modeled energy](plots/04_modeled_energy.png),
  [checks](plots/06_physical_checks.png).

Superseded/failed attempts are excluded from numeric measurements and retained
in the lab archive. In the added circuits, one FlaxC accumulator rejection came
from a generic SDF/native instance-name parser mismatch. The checker was fixed;
a fresh run passed without changing source algorithms, mapped logic/SDC or
utilization. No failed exit status was rewritten.

Raw licensed collateral, workstation paths and full tool logs are excluded from
Git. A fresh demo generates its own hash-bound evidence under ignored runs/.

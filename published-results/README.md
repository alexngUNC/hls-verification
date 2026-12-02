# Reference study —27 November 2026

**Historical snapshot.** For the latest consolidated list and plots, use
[current completed comparisons](current-comparison-2026-12-02/README.md): nine
circuits with all three flows qualified, including the newer GCD runs, plus
investigation checkmarks and explicit cohort policies.

These are curated reference results, not a run from your fresh checkout.
Eleven circuits /33 selected implementations passed the declared native and
finite structural/routed checks, with negative-delay clamping accepted.
Power and energy are model estimates, not silicon measurements.

The [December 1 methodology audit](../docs/METHODOLOGY-AUDIT.md) identifies
feedback-loop buffers introduced by the shared flow and differences in example
source architecture. These historical layouts remain records of the
configurations tested; their ordering must not be presented as an isolated
compiler or language ranking. New controlled results are recorded separately
in the [feedback qualification](../docs/FEEDBACK-CUTS-QUALIFICATION.md).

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


December 1 follow-ups: [placement control](placement-control-2026-12-01/README.md),
[pingpong loading](loading-control-2026-12-01/README.md),
[counter loading](counter-loading-control-2026-12-01/README.md), and
[balanced counter power](counter-balanced-workload-2026-12-01/README.md).
The historical counter activity prefix contains only loads; its power is not
representative counting activity. Full functional verification still covers
counting. The new balanced table also changes source/flow relative to the original
reference study, so it must not be treated as an isolated workload delta from that
older reference. Older tables remain intact.


The [corrected-flow reference](reference-v2-2026-12-01/README.md) applies the
qualified feedback/loading policies to all eleven presets. The completed cohort
contains 28 qualified rows and five physical rejections; no rows remain pending. Historical
results above remain preserved.

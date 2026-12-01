# Physical implementation comparison

Selected implementations, three-corner finite functional verification; clamping assumed acceptable; estimated workload power; not analog/full timing qualification.

| Circuit | Flow | Active cells | Load cells | Area (mm²) | Total power (µW) | Leakage (µW) | Dynamic (µW) | Status |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| cubic | balsa-bundled-data | 3998 | 1629 | 1.37352 | 591.527 | 589.848 | 1.67896 | VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION |
| cubic | balsa-dual-rail | 25425 | 11447 | 7.36424 | 4197.62 | 4193.03 | 4.59262 | VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION |
| cubic | flaxc | 14351 | 5339 | 4.78592 | 1883.01 | 1879.44 | 3.57099 | VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION |
| alu8 | balsa-bundled-data | 1524 | 549 | 0.44608 | 186.423 | 186.116 | 0.30688 | VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION |
| alu8 | balsa-dual-rail | 10948 | 4852 | 3.1704 | 1839.91 | 1839.12 | 0.78729 | VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION |
| alu8 | flaxc | 6242 | 2740 | 1.87192 | 940.374 | 939.781 | 0.59309 | VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION |
| threshold8 | balsa-bundled-data | 566 | 260 | 0.17776 | 89.3113 | 88.9443 | 0.36707 | VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION |
| threshold8 | balsa-dual-rail | 2157 | 979 | 0.61832 | 319.619 | 319.036 | 0.58267 | VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION |
| threshold8 | flaxc | 1603 | 710 | 0.46176 | 238.099 | 237.687 | 0.41194 | VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION |
| iir8 | balsa-bundled-data | 573 | 244 | 0.17992 | 100.808 | 100.608 | 0.20044 | VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION |
| iir8 | balsa-dual-rail | 2333 | 1044 | 0.67312 | 398.604 | 398.315 | 0.28974 | VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION |
| iir8 | flaxc | 2328 | 1003 | 0.67504 | 345.699 | 345.365 | 0.33425 | VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION |
| decision_tree8 | balsa-bundled-data | 1379 | 498 | 0.41344 | 165.881 | 165.455 | 0.42597 | VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION |
| decision_tree8 | balsa-dual-rail | 5999 | 2554 | 1.67568 | 1401.83 | 1400.9 | 0.92761 | VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION |
| decision_tree8 | flaxc | 2071 | 929 | 0.57216 | 304.315 | 303.898 | 0.41645 | VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION |
| dot4_stream | balsa-bundled-data | 2899 | 1180 | 0.97128 | 453.031 | 451.854 | 1.17731 | VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION |
| dot4_stream | balsa-dual-rail | 15777 | 7083 | 4.5648 | 2472.75 | 2469.94 | 2.81717 | VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION |
| dot4_stream | flaxc | 5878 | 2460 | 1.83248 | 962.582 | 960.453 | 2.12848 | VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION |
| quadratic | balsa-bundled-data | 2751 | 997 | 0.90848 | 357.576 | 356.434 | 1.14191 | VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION |
| quadratic | balsa-dual-rail | 17365 | 7514 | 5.00656 | 3557.31 | 3554.35 | 2.96269 | VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION |
| quadratic | flaxc | 2798 | 1074 | 0.92072 | 335.971 | 335.154 | 0.81633 | VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION |
| count10b | balsa-bundled-data | 545 | 230 | 0.1548 | 65.5847 | 65.3379 | 0.24677 | VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION |
| count10b | balsa-dual-rail | 1107 | 492 | 0.30568 | 150.108 | 149.993 | 0.11493 | VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION |
| count10b | flaxc | 1538 | 663 | 0.44232 | 226.257 | 226.083 | 0.17412 | VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION |
| gcd8 | balsa-bundled-data | 1434 | 609 | 0.48464 | 227.791 | 226.875 | 0.9156 | VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION |
| gcd8 | balsa-dual-rail | 8988 | 4046 | 2.5704 | 1458.02 | 1455.57 | 2.45194 | VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION |
| gcd8 | flaxc | 6087 | 2629 | 1.82872 | 915.66 | 914.526 | 1.13401 | VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION |
| accumulator8 | balsa-bundled-data | 693 | 294 | 0.22832 | 138.865 | 138.52 | 0.34425 | VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION |
| accumulator8 | balsa-dual-rail | 2648 | 1160 | 0.75224 | 390.96 | 390.481 | 0.47899 | VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION |
| accumulator8 | flaxc | 3269 | 1400 | 0.9296 | 483.231 | 482.701 | 0.52989 | VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION |
| pingpong | balsa-bundled-data | 473 | 199 | 0.1652 | 113.797 | 113.482 | 0.3154 | VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION |
| pingpong | balsa-dual-rail | 1314 | 584 | 0.36272 | 178.613 | 178.209 | 0.40389 | VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION |
| pingpong | flaxc | 1459 | 643 | 0.40872 | 217.785 | 217.33 | 0.45497 | VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION |

Area includes actual logic/load/reset/delay/buffer/tie cells and excludes physical fillers.
Power uses the same nominal 1.50 V / 25 C Liberty/RC target, serial closed-loop stimulus, 1,750 ns supplier response and 100,000 ns receiver wait.
A deterministic checked subset (default 64 vectors) is used; two warm-up operations are excluded. The exact operation count is recorded per row. Activity coverage must be 100% of reported design nets.
Static average power uses VCD switching/duty activity and library power tables; it is an estimate, not transistor/peak-power or IR-drop signoff.
Cubic and streaming-dot multiplier architectures differ: Balsa uses explicit iterative helpers; FlaxC synthesizes native arithmetic expressions. This is not an isolated compiler-efficiency ranking.
The common inherited port-path optimization objective is 75,000 ns, without a clock; it can influence sizing and is not an achieved performance guarantee.
Espresso was unavailable for these Balsa compilations (passthrough fallback); this configuration is recorded rather than claimed fully optimized.


Preserved superseded/failed attempts (excluded from measurements): `2026-11-25/alu8/balsa-bundled-data`, `2026-11-25/alu8/balsa-dual-rail`, `2026-11-25/alu8/balsa-dual-rail-runtime`, `2026-11-25/alu8/flaxc`, `2026-11-25/alu8/flaxc-cleanup`, `2026-11-25/cubic/balsa-dual-rail`, `2026-11-25/cubic/balsa-dual-rail-u50`, `2026-11-25/decision_tree8/balsa-bundled-data`, `2026-11-25/decision_tree8/balsa-dual-rail`, `2026-11-25/decision_tree8/flaxc`, `2026-11-25/iir8/balsa-bundled-data`, `2026-11-25/iir8/balsa-dual-rail`, `2026-11-25/threshold8/balsa-bundled-data`, `2026-11-25/threshold8/balsa-dual-rail`, `2026-11-25/threshold8/balsa-dual-rail-io`, `2026-11-25/threshold8/balsa-dual-rail-u50`, `2026-11-25/threshold8/flaxc`, `2026-11-27/accumulator8/flaxc`.

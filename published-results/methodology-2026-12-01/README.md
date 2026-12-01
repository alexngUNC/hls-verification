# Controlled methodology study — December 1, 2026

Ten accepted cases distinguish shared-flow artifacts, source architecture, and
synthesis methods. [CSV](results.csv) and [hash-bound evidence index](results.json).
The [area-category CSV](area-breakdown.csv) and
[historical-control checks](historical-control.json) support the decompositions.
The [detailed audit](../../docs/METHODOLOGY-AUDIT.md) traces the causes in compiler,
mapping and flow code. Historical eleven-circuit results remain unchanged.

**PASS here:** exact independent expected values/count/order plus protocol,
stability and timeout checks; fresh native physical/electrical checks; full
typical/slow/fast routed replays with annotation checks; checked activity and
modeled power. New timing-cut input arcs remain present in routed SDF. Tests are
finite, negative-delay clamping is accepted, and power is a nominal library/RC
estimate. This is not formal, analog, bending or full timing-model qualification.

## What we learned

- **Confirmed script artifact:** explicit timing cuts prevent automatic loop
  buffers from being exported. In pingpong, removing those buffers and their
  required loads reverses the historical FlaxC/Balsa DR area ordering.
- **Confirmed source effect:** both compilers introduce self-update temporaries.
  Matching source architecture substantially reduces the apparent compiler gap.
- **Traced compiler difference:** Balsa selectively buffers conflicting guards;
  FlaxC captures each `if` guard. A bit-count difference is real, but mapping costs
  can cancel it; it is not a measured isolated area saving.
- **Confirmed method effect:** same-source FlaxC DIMS expands every AIG AND into
  minterm C-elements. Its area and modeled power are substantially higher than DR.
- **Still to qualify:** conservative load planning, bundled acknowledgement-delay
  margins, chosen sizing/fanout objectives and larger arithmetic architectures.
  The results do not establish a universal compiler ranking.

## Flow artifact: same pingpong source, 50% utilization

| Flow | Historical → corrected area, mm² | Historical → corrected power, µW |
|---|---:|---:|
| Balsa bundled | 0.16520 → 0.16264 | 113.79722 → 108.47369 |
| Balsa DR | 0.36272 → 0.30128 | 178.61270 → 143.16131 |
| FlaxC DR | 0.40872 → 0.27944 | 217.78502 → 139.93292 |

Balsa DR loses 96 loop buffers and 96 load cells. FlaxC loses 202 of each.
Their remaining active-cell categories have unchanged counts and areas.
Historical values come from the published November study; corrected rows are
included in this dataset. The selected mapping, workload and density match.

![Flow artifact control](figures/01_feedback_flow_control.png)

## Source control: counter, all flows at 45%

All six explicitly initialize state to zero and use the same 1,181 full vectors
and 64 activity transactions. Each full vector set is replayed at all three
corners. These are combined source profiles: storage/scheduling changes are not
an isolated single-register experiment.

| Flow | Variable bits: self → scratch | Active cells: self → scratch | Area, mm²: self → scratch | Power, µW: self → scratch |
|---|---:|---:|---:|---:|
| Balsa bundled | 20 → 10 | 669 → 508 | 0.19440 → 0.14352 | 83.71808 → 54.00880 |
| Balsa DR | 20 → 10 | 1,127 → 985 | 0.29928 → 0.26208 | 139.83611 → 124.03787 |
| FlaxC DR | 22 → 14 | 1,114 → 1,005 | 0.30664 → 0.28032 | 147.04402 → 133.56071 |

“Self” updates state then sends it; “scratch” reuses command storage and performs
output/state update in parallel. Both compilers allocate eight temporary bits
for the two self-updates. The matched sequential forms differ in guard storage:
two Balsa guard bits versus four FlaxC selectors. The current physical mappings
cost 880 µm² per Balsa DR storage bit versus 800 µm² per FlaxC INIT=0 SRL bit:
20 and 22 bits each total 17,600 µm² before other control/sizing/loading.

Balsa's scratch form updates record fields; the equivalent FlaxC variant writes
the whole packed command after consuming its controls. This access granularity
is an additional distinction, not a claim of identical internal state. Bundled
self-update also doubles the protected delay cells from 48 to 96.

![Source architecture control](figures/02_counter_source_controls.png)

## Indication method: unchanged FlaxC pingpong source

| Style | Variable bits | Mapped cells before optimization | Routed active cells | Area, mm² | Modeled power, µW |
|---|---:|---:|---:|---:|---:|
| DR | 24 | 578 | 1,055 | 0.27944 | 139.93292 |
| DIMS | 24 | 1,010 | 1,957 | 0.50984 | 280.12026 |

The same 27 AIG AND nodes gain 16 mapped cells each in DIMS: `27 × 16 = 432`,
exactly the initial-mapping difference. This is visible before APR. Final
physical differences also include induced sizing, buffering and loading.
The full 0.23040 mm² routed area increase decomposes into 0.12960 mm² of added
C-element gates, 0.01248 mm² of ordinary drive buffers and 0.08832 mm² of
dedicated loads; the remaining active category has unchanged count and area.
The compiler documents an internal-settling assumption for DR. DIMS and selected
Balsa minterm templates use different completion structures; whole-circuit
delay-insensitivity or bending equivalence is not established by these tests.

![Indication method control](figures/03_indication_method.png)

## Reproduction

Configure local tools/PDK as described in the root README. Run sequentially; the
commands below use two logical cores with low priority and the shared job lock.
Choose fresh IDs if these already exist, and update a copy of the cases manifest.
The source files and original preset contract/oracle are all in the repository.

```bash
./scripts/demo pingpong --flows all --through power --cpus 2 --waves \
  --feedback-policy explicit-cuts --run-id pingpong-explicit-cuts-20261201
./scripts/demo count10b --flows flaxc --through power --cpus 2 --waves \
  --feedback-policy explicit-cuts --utilization .45 --run-id count10b-explicit-cuts-u45-20261201
./scripts/demo count10b --flows flaxc --through power --cpus 2 --waves \
  --feedback-policy explicit-cuts --utilization .45 \
  --flaxc-source designs/count10b/variants/shared-command.flx --run-id count10b-shared-command-20261201
./scripts/demo count10b --flows balsa-bundled-data balsa-dual-rail --through power --cpus 2 --waves \
  --feedback-policy explicit-cuts --utilization .45 \
  --balsa-source designs/count10b/variants/self-update.balsa --run-id count10b-balsa-self-update-u45-20261201
./scripts/demo count10b --flows balsa-bundled-data balsa-dual-rail --through power --cpus 2 --waves \
  --feedback-policy explicit-cuts --utilization .45 \
  --balsa-source designs/count10b/variants/shared-command-initialized.balsa --run-id count10b-balsa-shared-init-u45-20261201
./scripts/demo pingpong --flows flaxc --through power --cpus 2 --waves \
  --feedback-policy explicit-cuts --flaxc-eval-style dims --run-id pingpong-flaxc-dims-20261201
```

Revalidate/collect on the machine holding those native runs:

```bash
source scripts/_env.sh
python3 flow/methodology_report.py docs/methodology-cases.json \
  --library "$FLX_PDK/std_cells/G3SC_T5_v1.0.1/liberty/G3SC_T5_typ_nom_1p50v_25c_nldm.lib" \
  --output runs/methodology-new-report
./scripts/plot-methodology runs/methodology-new-report
```

Collection rechecks sources, physical controls, native area, routed/activity
certificates and power before writing a fresh output directory. Plotting the
curated data needs only the optional plotting packages, not a PDK/license.
“Initial mapped cells” includes target reset/delay adaptations; variable bits
include compiler temporaries/guards but exclude internal control-primitive state.

Two failed FlaxC 50% counter attempts are retained in the evidence index. One
has the original short; the other retains it after generic global cleanup. No
power is reported for either. The unsuccessful cleanup knob was removed from
the maintained flow. Accepted counter source controls all use 45%; their results
are not mixed with the earlier 50% Balsa measurements. The default flow remains
`legacy` until broader qualification. Native artifacts and machine paths remain
excluded from Git. Each run's SUMMARY includes waveform commands and timestamps.

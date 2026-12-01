# Counter final-loading control — December 1, 2026

**All three flows pass** structural verification, native physical/electrical
checks, the full 1,181 commands at each of three routed corners, and the existing
activity/power gates. This generalizes dummy-load reconstruction beyond pingpong.
Sources use the matched sequential self-update profile and explicit initial zero.

[Six paired rows](results.csv), [hash-bound evidence](results.json), and
[area-category table](area-breakdown.csv), and
[non-load cell-type differences](nonload-cell-differences.csv).

| Flow | Active cells, old → rebuilt | Loads, old → rebuilt | Active area, mm², old → rebuilt | Load-only modeled power, µW, old → rebuilt |
|---|---:|---:|---:|---:|
| Balsa bundled | 669 → 643 | 289 → 263 | 0.19440 → 0.19056 | 83.71808 → 79.38935 |
| Balsa DR | 1,127 → 1,046 | 483 → 402 | 0.29928 → 0.28664 | 139.83611 → 116.33743 |
| FlaxC DR | 1,114 → 1,059 | 451 → 396 | 0.30664 → 0.30664 | 147.04402 → 120.20999 |

- Complete sized pin/port graphs match before reconstruction. Source, normalized
  mapped Verilog/exported SDC, maps, active constraints, stimuli, 45% utilization,
  hierarchy guides and paired floorplan areas match. Only final dummy loads change.
- Non-load active counts and areas stay unchanged. Bundled area falls 1.98%,
  Balsa DR area falls 4.22%, and FlaxC area is unchanged. The Balsa DR–FlaxC area
  difference grows from 0.00736 to 0.02000 mm²: consistent flow changes need not
  favor the same compiler in every circuit.
- Active cell area excludes fillers. Paired chip outlines remain fixed. These
  measurements do not demonstrate die-outline reduction or a universal ranking.
- Negative-delay clamping is accepted, power is library-modeled, tests are finite,
  and no full timing/analog/bending/Calibre/process-antenna signoff is claimed.
  Defaults and historical results remain unchanged.

**Power workload caveat discovered during this control:** the existing stateful
sampler preserves the first 64 vectors to preserve state history, but all 64 are
loads. The first count command in the full suite is vector 402. These are
**load-only power estimates**, not representative counting activity. In Balsa
bundled self-update, an unselected guard latch remains unknown; the strict
waveform-based leakage reconstruction refuses that unknown interval. External
valid outputs and full-suite count/wrap behavior still pass. Do not interpret
this as full internal-state initialization or representative power qualification.

A separate [balanced workload](../counter-balanced-workload-2026-12-01/README.md)
with explicit warmup passes all three on the same routed designs without
rerunning APR. Old estimates are preserved rather than silently replaced.

![Counter loading control](figures/06_counter_loading_control.png)

Reproduce the physical control after local setup, sequentially on two cores:

```bash
./scripts/demo count10b --flows all --through power --cpus 2 \
  --utilization .45 --feedback-policy explicit-cuts --load-policy rebuild-final \
  --balsa-source designs/count10b/variants/self-update.balsa \
  --run-id count10b-self-load-rebuild-20261201
```

Parent sources and runs are selected by `docs/methodology-counter-loading-cases.json`.
The [pingpong control](../loading-control-2026-12-01/README.md) documents ownership
checks, the reconstruction method and its waveform/Liberty leakage attribution.
Collection uses the same `flow/methodology_report.py` command as that study, with
the counter manifest and a fresh output directory. Plotting starts no EDA job.

The residual DR non-load area is 0.19560 mm² for Balsa and 0.21704 mm² for FlaxC.
The cell-type table accounts for the entire 0.02144 mm² gap. FlaxC has 59 more
`AND2_X2RL_T5` (+0.02360 mm²) and 56 more `NOR2_X1RL_T5` (+0.01344 mm²), offset
by fewer inverters, OAI/AOI and higher-arity gates, among other differences.
These are measured locations of cost, not yet isolated compiler causes: next
trace primitive/controller ownership and pre-/post-sizing choices.


### Confirmed before APR: some structural differences are real

The [mapped-before-constraints inventory](mapped-before-apr.csv) has **263 versus
210 AND2** and **80 versus 24 NOR2** for FlaxC versus Balsa DR. These differences
already exist at native elaboration before common timing constraints or APR.
All those function-family counts survive routing. Thus they were not created
by an Innovus repair script, though their physical decomposition is target-specific.

[Leaf-role accounting](gate-origin.json) locates the sources:

- FlaxC AND2: 208 direct `AL_AND2` gates + 55 C-element `c_and` gates.
  Balsa: 131 ordinary mapped AND2 + 79 C-element `c_and` gates. The net difference
  is 77 more ordinary AND2 minus 24 C-element AND2 = **53 more AND2** in FlaxC.
- FlaxC NOR2: 55 resettable C-element outputs + 23 SRL feedback gates + two
  direct NOR gates = 80. Balsa: two resettable C-element outputs + 22 direct
  mapped NOR gates = 24. This exposes reset/storage/template differences;
  removing reset gates would require a correctness argument, not a size-only ECO.
- Sizing changes area without changing function-family counts. Every FlaxC AND2
  becomes X2RL (400 µm²); Balsa has 204 X2RL and six X1RL (480 µm²). The final
  **whole AND2-family** gap is 0.02072 mm², not the 0.02360 mm² single-drive-cell
  difference in the first table. This library's drive labels do not order area.

The [all-drive role accounting](and-role-accounting.csv) now traces the ordinary
AND difference. **Correction:** the first role split used only X2RL gates and
missed six X1RL gates (four C-element ANDs and two operator ANDs). Total counts,
areas, and verification results were already correct; the role split above and
`gate-origin.json` now include both drive strengths.

| AND role | Balsa DR count / mm² | FlaxC count / mm² |
|---|---:|---:|
| Gated data reads | 72 / 0.02880 | 68 / 0.02720 |
| Write completion | 40 / 0.01600 | 72 / 0.02880 |
| Operator/expression ANDs | 12 / 0.00496 | 30 / 0.01200 |
| Other control/output | 7 / 0.00280 | 38 / 0.01520 |
| C-element decomposition | 79 / 0.03192 | 55 / 0.02200 |
| **All AND2** | **210 / 0.08448** | **263 / 0.10520** |

Balsa stores a bit in `DRLATCH`, whose AO22 acknowledgement checks
`(in_0 & out_0) | (in_1 & out_1)`. This comparator belongs to the variable's shared
write interface. FlaxC `write(var,d)` builds the same two-AND/OR comparison
**at each write site**, then joins the bit completions. This matched example
has 40 versus 72 physical ANDs in write completion, a **0.01280 mm² component
cost difference**. That is not a demonstrated optimization saving: factoring
completion also needs muxing and correctly routed per-caller acknowledgements.
Do not remove gates without proving write exclusivity and four-phase behavior.

The remaining AND count difference locates controller/selection and expression
structures. Balsa arithmetic uses state-holding minterms; FlaxC DR uses AND/OR
AIG data rails with a documented settling assumption. The rows are not a claim
of equal indication properties. See [counter completion analysis](../../docs/COUNTER-WRITE-COMPLETION.md)
for reproduction and the distinction between method choices and correctness bugs.

# Placement-guide control — December 1, 2026

All three `pingpong` flows pass with the inherited visual hierarchy guides
removed. This control finds **no large area effect** from those guides for this
circuit. The [six-case CSV](results.csv), [evidence index](results.json), and
[area categories](area-breakdown.csv) preserve the paired results.

| Flow | Active cells, guided → ungrouped | Area, mm², guided → ungrouped | Modeled power, µW, guided → ungrouped |
|---|---:|---:|---:|
| Balsa bundled | 467 → 463 | 0.16264 → 0.16168 | 108.47369 → 111.29669 |
| Balsa DR | 1,122 → 1,122 | 0.30128 → 0.30128 | 143.16131 → 143.16279 |
| FlaxC DR | 1,055 → 1,055 | 0.27944 → 0.27944 | 139.93292 → 139.93935 |

Area here means **active standard-cell area**, excluding fillers. Paired core/die
outlines are held fixed; these controls do not demonstrate a smaller chip outline.

- Balsa has one top-level guide; FlaxC has two, reflecting source hierarchy.
  Ungrouped runs execute zero such guides. These were soft placement constraints
  introduced for layout readability, not HLS requirements.
- The collector checks paired source, normalized mapped Verilog, normalized
  exported SDC, technology mapping, active common constraints, full/activity
  vectors, utilization (50%), indication style, and core/die floorplan areas.
  Only the placement-guide policy is intentionally changed.
- Bundled area falls 0.59%, while modeled power rises 2.60%. Area/count alone
  does not determine power. Dual-rail areas are unchanged; tiny power changes
  are not evidence of a useful optimization.
- PASS requires structural expected-value/protocol/stability/timeout checks,
  native electrical/geometry checks, typical/slow/fast routed replay with SDF
  coverage and timing-check audits, and checked activity/power extraction.
  Newly cut physical gate inputs retain delay arcs. Negative-delay clamping is
  accepted; power is modeled, finite tests are not formal proof, and no analog,
  bending, full timing-model qualification or Calibre signoff is claimed.
- This small control does not establish guide neutrality for every circuit.
  Defaults remain unchanged. Earlier eleven-circuit results are preserved.

![Placement control](figures/04_placement_control.png)

Reproduce after configuring local tools/PDK (one native job at a time):

```bash
./scripts/demo pingpong --flows all --through power --cpus 2 \
  --utilization .5 --feedback-policy explicit-cuts --placement-policy ungrouped \
  --run-id pingpong-ungrouped-20261201
```

The guided parent command and verification definitions are in the
[ten-case methodology study](../methodology-2026-12-01/README.md).
Choose fresh run IDs and a copied cases manifest if replaying this experiment.
To recollect existing native results, source `scripts/_env.sh`, then run:

```bash
python3 flow/methodology_report.py docs/methodology-placement-cases.json \
  --library "$FLX_PDK/std_cells/G3SC_T5_v1.0.1/liberty/G3SC_T5_typ_nom_1p50v_25c_nldm.lib" \
  --output runs/placement-recollection
./scripts/plot-methodology runs/placement-recollection
```

Collection checks saved native/replay/power evidence; plotting uses curated data
without starting an EDA job. Both commands preserve existing output directories.

# Final-loading control — December 1, 2026

**All three pingpong flows pass with reconstructed final dummy loads.** The old
shared flow retained loads selected before sizing, then appended more after
sizing. Reconstructing only those loads changes the physical comparison despite
unchanged compiler output. This is an infrastructure policy effect.

[Results CSV](results.csv), [evidence index](results.json),
[area categories](area-breakdown.csv), [leakage reconstruction](load-leakage.csv),
[load-cell mix](load-cell-mix.csv), [full attribution hashes](load-leakage.json).

| Flow | Active cells, old → rebuilt | Load cells, old → rebuilt | Area, mm², old → rebuilt | Modeled power, µW, old → rebuilt |
|---|---:|---:|---:|---:|
| Balsa bundled | 463 → 441 | 194 → 172 | 0.16168 → 0.15832 | 111.29669 → 107.24686 |
| Balsa DR | 1,122 → 1,035 | 488 → 401 | 0.30128 → 0.28784 | 143.16279 → 118.09412 |
| FlaxC DR | 1,055 → 980 | 441 → 366 | 0.27944 → 0.27944 | 139.93935 → 103.51332 |

Area here means **active standard-cell area**, excluding fillers. Paired core/die
outlines are held fixed; these controls do not demonstrate a smaller chip outline.

- Bundled area/power fall 2.08% / 3.64%; Balsa DR falls 4.46% / 17.51%.
  FlaxC area is unchanged while modeled power falls 26.03%.
- Every non-load active-cell category has unchanged count and area. The area
  changes are entirely in dedicated loads, not HLS logic deletion.
- The Balsa DR–FlaxC area gap shrinks from 0.02184 to 0.00840 mm². Their remaining
  non-load areas are 0.19344 and 0.19464 mm², respectively; dedicated loads are
  0.09440 and 0.08480 mm². Thus this remaining total-area difference is principally
  a mapping/loading interaction, not evidence of a large compiler-efficiency gap.
- Cell count alone is misleading: 75 FlaxC two-inverter loads become 75 larger
  single-inverter loads with **the same total area** but lower modeled leakage.

![Loading control](figures/05_loading_control.png)

## Why power changes so much

The checked native reports classify over 99% of these totals as leakage under
this library model and workload. `flow/load_power_audit.py` independently
integrates each dummy inverter input's high/low occupancy over the **same verified
activity window**, then weights the nominal Liberty state-dependent leakage.
It rejects unknown input intervals, missing pins and unsupported state models;
it does not substitute unconditional cell-average leakage.

| Flow | Reconstructed load leakage, µW, old → rebuilt | Remaining native leakage, µW, old → rebuilt |
|---|---:|---:|
| Balsa bundled | 10.89632 → 6.85257 | 100.09778 → 100.09591 |
| Balsa DR | 41.95067 → 16.88834 | 100.88356 → 100.87158 |
| FlaxC DR | 49.02883 → 12.59258 | 90.62430 → 90.63000 |

This accounts for essentially the whole leakage reduction. The remaining small
changes include activity/dwell and numerical/model differences. This reconstructs
the **same library model**, not an independent analog or measured-silicon result.
Do not apply these leakage fractions to other workloads, libraries or cells.

### Concrete FlaxC example

On final-sized net `nxt_n`, the old plan has two `INV_X4RL_T5` dummy loads. The
rebuilt plan uses one `INV_X1PC_T5` (`FLX_MINLOAD_postroute_000291`).

- Typical minimum load is 0.01000 pF. Functional receivers alone contribute a
  conservative 0.0047548 pF. One old inverter adds only 0.00312673 pF, which is
  insufficient; two give 0.01100826 pF total. The replacement adds 0.0076212 pF,
  giving 0.012376 pF total. Slow and fast checks also pass; the planner bounds
  maximum load at every corner and assumes zero wire capacitance.
- Each old inverter is 160 µm²; the replacement is 320 µm². Area is unchanged.
- With input high, nominal model leakage is **297.781 nW per old inverter**
  versus **76.1911 nW for the replacement**: 595.562 → 76.1911 nW for this load
  when high. Input-low leakage is 0.0026157 versus 0.00515323 nW per cell.
- Actual totals use each input's recorded high/low duty, not an assumption that
  every load is always high. Across FlaxC, 75 such two-to-one replacements
  explain why area stays constant while modeled power decreases materially.

The cell names' drive labels do not predict area or leakage ordering. The
planner chooses the smallest feasible worst-corner input capacitance, then area;
this study reconstructs that same rule after sizing, rather than selecting the
lowest-power cell or changing the library.

## Controls, safety and PASS definition

- Paired **complete final-sized native pin and port graphs match exactly before
  removal**. Source, normalized mapped Verilog/exported SDC, mapping, active
  constraints, full/activity vectors, 50% utilization, indication style,
  ungrouped placement and core/die floorplan areas also match.
- Keep import loading and all sizing unchanged. Validate the whole ownership
  manifest, exact inverter cell/pins, and output non-connectivity before deleting
  any load. Reject connected outputs, port connections, unknown owned instances,
  changed types or incomplete deletion. Useful HLS logic and protected delays
  are excluded. Replan against all three libraries, place/route, then extract.
- PASS requires structural exact-value/count/order/protocol/stability/timeout
  checks, native geometry/connectivity and connected electrical checks,
  typical/slow/fast full routed replay with SDF/timing-check coverage, retained
  cut-input gate arcs, checked activity, and checked modeled power. Each full
  replay has 288 transactions; power uses 64 after warmup.
- Negative-delay clamping remains accepted. Finite tests are not formal proof;
  analog, bending and full timing-model qualification are deferred. Process
  antenna data are unavailable to the native checker; Calibre signoff is not
  claimed. This small qualification is not an eleven-circuit regression.

Defaults remain `incremental` loading and historical placement guides. [Counter
qualification](../counter-loading-control-2026-12-01/README.md) also passes all
three flows; its historical load-only power is labeled separately from the
new balanced workload. Historical
results and all original native evidence are preserved.

## Reproduce

After local setup, one native job at a time, at most two cores here:

```bash
./scripts/demo pingpong --flows all --through power --cpus 2 \
  --utilization .5 --feedback-policy explicit-cuts --placement-policy ungrouped \
  --load-policy rebuild-final --timing-model clamped \
  --run-id pingpong-load-rebuild-20261201
```

Use fresh IDs if these exist. The parent run is the ungrouped
[placement control](../placement-control-2026-12-01/README.md).
Source `scripts/_env.sh` before these read-only collection commands:

```bash
python3 flow/methodology_report.py docs/methodology-loading-cases.json \
  --library "$FLX_PDK/std_cells/G3SC_T5_v1.0.1/liberty/G3SC_T5_typ_nom_1p50v_25c_nldm.lib" \
  --output runs/loading-recollection
./scripts/plot-methodology runs/loading-recollection
# Repeat for each selected run; do not overwrite attribution files.
python3 flow/load_power_audit.py \
  runs/demos/pingpong-load-rebuild-20261201/pingpong/flaxc \
  --library "$FLX_PDK/std_cells/G3SC_T5_v1.0.1/liberty/G3SC_T5_typ_nom_1p50v_25c_nldm.lib" \
  --output runs/flaxc-load-leakage.json
```

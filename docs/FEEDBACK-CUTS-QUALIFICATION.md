# Explicit feedback cuts: qualification record

Date: December 1, 2026. Follow-up to the
[buffer investigation](FEEDBACK-BUFFER-INVESTIGATION.md).

## Root cause and correction

- **Classification:** shared synthesis constraint/export correction. No changes
  to Balsa, FlaxC, the circuit algorithms, or the technology cell decompositions.
- The old script removed Genus automatic timing-loop breakers before reporting.
  Timing reports recreated them, and SDF export could recreate them again after
  an additional cleanup. They became real mapped buffers in the physical flow.
- The candidate queries the actual native design for those automatic instances,
  follows their output nets to surviving sink pins, and records explicit
  `set_disable_timing` cuts at those pins. It then uses the native removal command.
  Functional feedback wiring remains connected.
- A bounded iteration forces timing analysis and resolves any additional loop
  breakers before export. Unknown/ambiguous sinks or failure to converge stop
  the run. There are no circuit-specific instance lists or Verilog deletion ECOs.
- Guards require zero automatic loop breakers and stable instance counts after
  cleanup, reports, Verilog, SDC and SDF export. A separate checker matches every
  synthesis SDF instance and cell type to the native handoff inventory.
- The export certificate binds Verilog, SDC, SDF, native inventory and stage
  counts by SHA-256. Cached synthesis and power/report prerequisites validate it.

The implementation is opt-in as `--feedback-policy explicit-cuts`. The default
`legacy` baseline remains available. Run manifests reject resuming a run with a
different policy, and comparison reports label the policy explicitly.

## Qualification scope

The same independent oracle, vectors, PDK/corners, 50% initial utilization, cell
mapping, APR policy and workload are used. Balsa regenerated input timestamps
are compared separately from circuit contents. Native inputs and frozen run
collateral retain their original hashes; failed attempts are not overwritten.

Each accepted physical row requires:

- Full structural replay with expected values, order/count and handshake checks.
- Consistent synthesis exports, fresh APR, native connectivity/geometry and
  capacitance/slew checks under the existing declared metrics policy.
- Full routed replay at typical, slow and fast corners with annotation checks.
- A checked 64-transaction activity run, followed by activity-based nominal
  modeled power. Two warm-up operations are excluded from the measured window.

**Limits:** cutting the STA timing graph is an analysis assumption; it does not establish
physical timing correctness, isochronic-fork assumptions, matched-delay margins,
analog behavior, bending tolerance or signoff. Genus synthesis SDF can omit disabled
arcs, but the routed flow uses Innovus `write_sdf -recompute_delay_calc`: **all new
cut-input arcs are present in all three routed SDF corners for pingpong** (7, 96
and 184 cut pins respectively). Example typical FlaxC `i_a/u7/c_and/A1 → Y`
delays are 164.759–219.439 ns rising and 220.170–236.014 ns falling. They have
not been replaced by zero or omitted from replay. A new audit rejects candidate
routed SDF if any cut-input arc is missing, and runs before simulation and again
as a power/report prerequisite. Existing completed replays are audited against
their immutable SDFs without rerunning jobs or altering their evidence.

Passing replay remains finite functional evidence under the declared model,
including negative-delay clamping. Power and energy remain model estimates.
Cell area is cross-checked against the actual routed native inventory and library.

## Runs and results

All three `pingpong` candidates passed all gates above: 288 structural vectors,
288 routed vectors at each of three corners, and 64 activity transactions per
implementation. No automatic loop-named buffers remain in their routed layouts.

| Flow | Baseline cells → candidate | Area, mm²: baseline → candidate | Modeled power, µW: baseline → candidate |
|---|---:|---:|---:|
| Balsa bundled | 473 → 467 | 0.16520 → 0.16264 | 113.79722 → 108.47369 |
| Balsa DR | 1,314 → 1,122 | 0.36272 → 0.30128 | 178.61270 → 143.16131 |
| FlaxC DR | 1,459 → 1,055 | 0.40872 → 0.27944 | 217.78502 → 139.93292 |

The complete pingpong batch took 9 minutes 31 seconds of wall time, including generation,
verification, native physical jobs, power and report checks. This is a run record,
not a controlled runtime benchmark.

### Original-source count10b qualification

All three selected counter implementations pass the full gates with 1,181
structural vectors, 1,181 routed vectors per corner and 64 activity transactions.
All new cut-input arcs are present in each routed corner: 7, 91 and 211 pins for
bundled Balsa, Balsa DR and FlaxC respectively.

| Flow | Initial utilization | Active cells | Area, mm² | Modeled power, µW |
|---|---:|---:|---:|---:|
| Balsa bundled | 50% | 494 | 0.13848 | 53.29209 |
| Balsa DR | 50% | 932 | 0.24960 | 118.02365 |
| FlaxC DR | **45% retry** | 1,114 | 0.30664 | 147.04402 |

**Control limitation:** this counter table mixes utilization. Do not attribute
its changes from the historical baseline entirely to the feedback policy, or
treat it as a density-controlled compiler comparison. Pingpong above retains
the matched 50% control. The lower-density counter is functional/physical
qualification evidence and a baseline for source experiments at the same 45%.

The original 50% FlaxC attempt has one MT1 short between two distinct OR-gate
input nets. A separately named retry with one generic global cleanup retains
the same short. Neither is counted as passing, and neither has power results.
The successful retry changes only utilization to 45%; no individual wires or
cells were repaired, no geometry checks were waived, and the HLS source is
unchanged. Failed logs and the diagnostic DEF export are retained.

### Why the pingpong area changes

- Balsa DR loses exactly 96 loop buffers (0.03072 mm²) and 96 dedicated load
  cells (another 0.03072 mm²). The other active category stays at 634 cells /
  0.19344 mm². These categories fully account for its 0.06144 mm² reduction.
- FlaxC loses exactly 202 loop buffers (0.06464 mm²) and 202 load cells
  (another 0.06464 mm²). Its other active category stays at 614 cells /
  0.19464 mm². These account for the full 0.12928 mm² reduction.
- Balsa bundled loses seven loop buffers, three net load cells, and gains four
  other active cells. The corresponding area changes are −0.00224, −0.00064
  and +0.00032 mm², summing to −0.00256 mm².
- Consequently FlaxC now has **less active area than Balsa DR** for `pingpong`;
  the baseline ordering was reversed. The shared flow affected the two feedback
  networks differently. This is evidence for this circuit, not a universal
  compiler ranking or a prediction for all eleven reference circuits.
- Required load cells disappear because the removed buffer outputs no longer
  exist. Loading on the remaining circuit still passes native electrical checks;
  no limits were relaxed. Reducing useful logic is a separate optimization.
- Lower cell count and different cell families/drive/duty states can reduce
  modeled static power. The measured power delta cannot be assigned entirely to
  one category: the analysis cuts also change modeled delays and workload dwell
  fractions, and APR can change sizing and loading. No per-function power
  attribution or qualified timing improvement is claimed.

Evidence stays under ignored `runs/demos/pingpong-explicit-cuts-20261201/`.
Open `SUMMARY.md` for stage results and wall times, and `reports/COMPARISON.md`
for the gated physical table. Structural VCDs are captured for this run.

Counter evidence: `runs/demos/count10b-explicit-cuts-20261201/` holds the accepted
Balsa rows and failed 50% FlaxC row; `count10b-explicit-cuts-drc-20261201/` holds
the unsuccessful generic cleanup retry; `count10b-explicit-cuts-u45-20261201/`
holds the accepted 45% FlaxC row. Do not substitute the failed rows in a combined
report. See [methodology/source audit](METHODOLOGY-AUDIT.md) for the next experiments.

Reproduce with a new run ID after configuring local compilers, modules and PDK:

```bash
./scripts/demo pingpong --flows all --through power --cpus 2 --waves \
  --feedback-policy explicit-cuts --run-id my-pingpong-explicit-cuts
```

The common native-job lock, low priority and bounded CPU affinity remain active;
jobs run sequentially. Nothing in this experiment changes the historical
eleven-circuit published comparison.

## Next qualification steps

- Completed: pingpong all three modes at 50%, and counter all three modes with
  the explicitly labeled 45% FlaxC capacity retry.
- Completed: six counter source controls with matched initialization and 45%
  utilization, plus same-source FlaxC DR/DIMS pingpong. See the
  [controlled results](../published-results/methodology-2026-12-01/README.md).
- Next: qualify conservative loading and bundled delay margins; do not promote
  the candidate to all circuits or replace the historical table yet.
- Keep changes to arithmetic architectures, compiler optimizations and custom
  C-elements as separate experiments. Do not assign their potential savings to
  this shared synthesis correction.

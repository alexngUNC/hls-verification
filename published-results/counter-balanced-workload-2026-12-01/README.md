# Counter: balanced activity on unchanged routed layouts

**All three pass the named nominal routed workload.** No source, compiler,
synthesis, sizing, placement, routing or physical cell changes were made for
this control. [CSV](results.csv) and [evidence hashes](results.json).

| Flow | Active area, mm² | Old load-only power, µW | Balanced power, µW |
|---|---:|---:|---:|
| Balsa bundled | 0.19056 | 79.38935 | 80.52329 |
| Balsa DR | 0.28664 | 116.33743 | 116.31643 |
| FlaxC DR | 0.30664 | 120.20999 | 117.86046 |

- These are the **matched sequential self-update** sources, explicit initial zero,
  corrected feedback, rebuilt loads, 45% utilization and historical guides from
  the [counter loading control](../counter-loading-control-2026-12-01/README.md).
- The old power sampler took a state-preserving 64-vector prefix. All were loads;
  the full suite's first count command is number 402. An unselected Balsa bundled
  up-count guard latch stayed X, and strict leakage attribution refused it.
  This was an activity-workload coverage flaw, **not a failing full functional
  counter test or a reason to force/reset additional RTL**.
- The new ordered fixture checks **68 transactions**: four warmup operations
  (load 5, down, up, load 0), followed by **64 measured operations**: 16 loads,
  24 up, 24 down, including both wraparounds. Warmup writes the previously unused
  guard/temporary paths before capture. State history is preserved.
- New typical routed replay passes exact oracle values/count/order, handshakes,
  stability, unknown valid outputs, timeout, SDF coverage and available timing
  checks. Each layout already passes all 1,181 full-suite commands at each of
  typical/slow/fast corners and the native electrical/geometry gates. This named
  power activity is replayed at nominal, **not separately at all three corners**.
- The same physical inventory is checked after restoring the layout for power.
  All design nets are annotated in the power engine. Strict waveform/Liberty
  leakage reconstruction finds **no unknown dummy-load input intervals** in the
  measured window. This check does not certify every possible internal state.
- Balanced power changes by +1.43%, −0.02%, −1.95% from the load-only estimates.
  Thus this workload flaw has a modest measured effect here; it does not explain
  the much larger pingpong dummy-load leakage artifact. Do not infer general
  application power from one synthetic transaction schedule.
- FlaxC area is 6.98% above Balsa DR here; nominal modeled power is 1.33% above.
  These are conditional implementation/mapping/workload results, not intrinsic
  compiler rankings. Active area excludes fillers; die outlines are unchanged.
- Negative-delay clamping remains accepted. Power uses the same nominal Liberty
  and extracted RC model, not analog/silicon measurement or qualified bending,
  peak-power, full timing-model, antenna or Calibre signoff.

## Reproduce without rerunning APR

After the physical control has passed and local tools/PDK are configured:

```bash
./scripts/power-workload \
  runs/demos/count10b-self-load-rebuild-20261201/count10b/balsa-bundled-data \
  runs/demos/count10b-self-load-rebuild-20261201/count10b/balsa-dual-rail \
  runs/demos/count10b-self-load-rebuild-20261201/count10b/flaxc \
  --vectors designs/count10b/activity-balanced.json --warmup 4 \
  --label balanced-counter-v1 --output runs/counter-balanced-workload-20261201
```

The wrapper uses one low-priority core and the shared native-job lock, sequentially.
It writes `verification/route-typical-activity-balanced-counter-v1/` and
`power-balanced-counter-v1/` inside each existing run. Original activity and power
are preserved. Reuse validates cached evidence and refuses changed inputs;
choose a fresh label/output directory for a different workload. Failed or
interrupted attempts remain intact. Summary output retains the fixture and
producer hashes. The root demo's historical default activity selection is unchanged;
use this named command for balanced counter power.

For another design, supply ordered rows in its normal fixture schema with an
independent expected result, and warm up the state its measurements use. The
existing oracle must accept every row. This command requires prior full physical
and three-corner functional qualification; compilation alone is insufficient.

# Corrected-flow reference rollout

The user approved the complete remaining cohort, including larger cases,
sequentially at low priority on **at most four logical cores**. Only one native
EDA job may run at once. This is a new reference study; historical tables remain
unchanged. The plan is [reference-v2-plan.json](reference-v2-plan.json).

## Scope and controls

All eleven comparison presets, each in Balsa bundled data, Balsa dual rail and
FlaxC DR: threshold8, iir8, accumulator8, count10b, pingpong, decision_tree8,
alu8, gcd8, quadratic, dot4_stream and cubic. Use original preset source files;
do not substitute the counter self-update experiment for its preset.

- Feedback: `explicit-cuts`, with stable exports and real cut-input SDF arcs.
- Loading: `rebuild-final`, validating ownership/types/unused outputs before removal.
- Placement: `ungrouped`, removing visual hierarchy guides in every flow.
- Initial utilization: 50% for every circuit/flow except count10b, **45% in all
  three flows**, because a 50% FlaxC counter previously failed native geometry.
- Small circuits use two cores; larger cases use four. Every native stage has
  affinity, low priority, serialization and watchdogs. No parallel builds/jobs.
- Clamped SDF remains the accepted assumption; negative-delay/timing-model,
  analog and bending qualification are deferred. No Calibre/antenna signoff claim.

The historical study mixed 50%/70% densities and hierarchy guides. This rollout
also changes power workload selection. Therefore a before/after row is **not an
isolated estimate of loading-policy savings**. The separate pingpong/counter
controls establish those causal effects; this cohort establishes new qualified
reference values under explicit common policies. Source arithmetic architectures
still differ across compilers. No compiler edit is needed for this rollout.

## Power workloads

Every preset now has `activity-comparison-v2.json` plus a `.contract.json` in its
design directory. Each contains explicit ordered warmup followed by **64 measured
operations**. Stateful fixtures preserve complete history; commands are never
sampled independently. Stateless fixtures include declared branches/boundaries,
then deterministic seed-573 fixture sampling. Their reported frequencies are
synthetic, **not representative application activity** or formal coverage.

`flow/activity_contract.py` validates each fixture with the independent expected
value oracle and checks coverage inside the measured window, not just warmup:

| Circuit | Required measured behavior |
|---|---|
| count10b | Load, up, down, both wraparounds (16/24/24 operations) |
| iir8 | Clear, load, update, hold (16 of each) |
| accumulator8 | Clear, load, add, hold (16 of each), add wrap |
| alu8 | All four operations; both operand-order branches of abs/min |
| threshold8 | Below, equal, above threshold |
| decision_tree8 | All eight leaf regions |
| gcd8 | Zero input, equal, both strict operand orders, coprime |
| pingpong | Ordinary transfers and modulo wrap |
| quadratic | Zero, maximum byte, interior input |
| cubic | Zero/nonzero x, zero coefficients, maximum inputs |
| dot4_stream | Zero, single/multiple nonzero products, maximum inputs |

Named replay/power reuses the fully checked routed layout. Each primary power
value requires exact expected results, protocol/stability/timeout and nominal
SDF/timing-check coverage, effective native activity coverage, unchanged physical
inventory, and **no unknown dummy-load input intervals** in the measured window.
This last condition does not certify every possible internal state. The full
fixture still runs at typical/slow/fast before any primary metrics are accepted.

Default `scripts/demo` activity remains preserved as prerequisite/baseline
activity. Its power is not this study's primary value. The named comparison-v2
workload is stored separately; no old capture or estimate is overwritten.

## Execute and resume

After configuring local tools/PDK:

```bash
./scripts/reference-study docs/reference-v2-plan.json \
  --output runs/reference-v2-20261201
# Resume the same immutable plan after interruption, once no native job remains:
./scripts/reference-study docs/reference-v2-plan.json \
  --output runs/reference-v2-20261201 --resume
```

For a long queue, use the detached launcher so a terminal-session lease cannot
terminate the orchestration process (use `--resume` for the existing study):

```bash
./scripts/launch-reference-study docs/reference-v2-plan.json \
  --output runs/reference-v2-20261201 --resume
```

It writes sibling `reference-v2-20261201.driver.log` and `.driver.json` files
with the PID/start identity. It refuses an already-live driver or native job.
The driver retains the same finite plan, low priority, core limits, cohort lock,
native serialization and independent watchdogs. A detached driver is not an
unbounded retry service. Process liveness checks must run on the actual host;
a sandbox PID namespace can read shared status files but cannot see host PIDs.
Do not infer that a host driver is dead from a sandbox-only `/proc` check.

The runner freezes physical-flow inputs, compiler pin file, maps, presets,
full fixtures and activity contracts. Changed inputs stop subsequent launches.
Existing completed native stages are checked through the demo's resume path.
The completed corrected pingpong physical run is reused rather than rerun.

`runs/reference-v2-20261201/status.json`, `results.csv`, and `RESULTS.md` update
as the study advances; per-design demo logs and per-flow workload logs remain
in that directory. Each physical batch also has its normal SUMMARY.md and native
logs. Failed targets remain failed, without net-specific repairs or automatic
utilization retries. A failed activity/known-state check gets no primary power.
Pending is not PASS. Native area can remain qualified when named power is rejected.

After completion, independently revalidate the saved evidence with one core:

```bash
source scripts/_env.sh
python3 flow/reference_collect.py docs/reference-v2-plan.json \
  runs/reference-v2-20261201 --output runs/reference-v2-collection
```

Collection checks physical policy/source/density, compiler pins, active common
constraints, external driver/load settings, three corner libraries, maps,
full and named replay evidence, native area, identical cross-flow stimuli,
explicit semantic coverage, power hashes/totals/annotation, restored inventory,
and strict load leakage reconstruction. It also records mapped-before-constraint
counts/area, routed cell histograms and dedicated-load leakage. It starts no EDA job and preserves old
collections. Only curated tables/plots/docs belong in Git; raw native databases,
waveforms, PDK files, host paths and local configuration stay ignored.

To package a **fresh independently collected** dataset and create presentation
figures without EDA:

```bash
python3 flow/reference_publish.py runs/reference-v2-collection \
  --output published-results/reference-v2-new
./scripts/plot-reference published-results/reference-v2-new/results.json \
  --output published-results/reference-v2-new/figures
```

The publisher labels every unqualified row, preserves failures and generates a
per-circuit observations section. Area and power charts omit missing rows rather
than plotting failure as zero. The qualification grid defines exactly what PASS
means. Publication does not turn a partial cohort into a completed result.

## Current checkpoint

The first threshold8 physical batch and its explicit named workloads pass all
three flows. The sequential cohort runner is active in
`runs/reference-v2-20261201/`; its status/table identify the current action.
Do not launch a second rollout or another native job while this runner is active.
Its own cohort lock and the native pipeline/lease guards reject overlap.

The rollout reuses the completed threshold8 physical batch and corrected
pingpong layout. Check live status rather than restarting completed jobs.
After interruption, confirm that no native watchdog/lease is still active before
using `--resume`. The original user approval covers the larger plan entries at
up to four cores, sequentially and at low priority.


## Completed outcome

All 33 rows were attempted; independent final collection accepts 28 and rejects
five, with no pending rows. [Final tables and figures](../published-results/reference-v2-2026-12-01/README.md).
Rejections are Balsa DR ALU/GCD/cubic and FlaxC GCD/cubic: four shorts and two
dangling-wire warnings in the fifth case. Those layouts have no qualified
primary area/power measurements. [Failure evidence and next controls](REFERENCE-V2-FAILURES.md).
The approved driver has stopped. No reconciliation experiment is queued.

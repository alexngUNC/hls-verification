# Fresh-clone check — 30 November 2026

Code commit: d554577. Both submodules were fetched from their GitHub remotes at
the commits in toolchains.lock.json. The compiler builds were created locally
from those pins; the separate clone used those installed tools through its own
ignored local configuration. It did not copy the historical runs or installed
legacy toolchain. Licensed Cadence tools and PDK remained external prerequisites.

## Confirmed on the original Linux server

- Balsa and FlaxC setup completed locally using one low-priority core/job.
- Balsa's formerly local Guile while-name fix is now an explicit, hash-pinned
  build-copy patch. Submodule source checkouts stay unchanged.
- 35 unit/interface/checker tests pass locally and in GitHub Actions.
- count10b structural Xcelium: PASS, 1,181 commands per flow, all three flows.
- pingpong structural Xcelium: PASS, 288 transactions per flow, all three flows.
- All six structural demos produced actual VCDs and first-transaction timestamps.
- count10b full physical demo: PASS native DRC/connectivity/connected electrical
  checks and all 1,181 commands at each of three routed corners, per flow.
  This is 10,629 full routed output comparisons.
- Checked activity and nominal power estimation completed in all three flows.
- The source repository and compiler submodules remain clean after runs; local
  settings, build outputs and generated evidence are ignored.

Counter modeled power: Balsa bundled 65.58466 µW; Balsa DR 150.10768 µW;
FlaxC 226.25746 µW. Negative-delay clamping is the declared modeling assumption.
These are estimates, not silicon power or qualified timing/bending/analog signoff.

The first clean Balsa build exposed the missing Guile compatibility step and
failed before simulation; those failed attempts remain locally preserved. The
corrected fresh runs use new IDs. No failed result was relabeled a pass.
A regression also checks that configs/local.env is ignored.

## Demo commands

After setup/site configuration, use a fresh run ID in your clone:

```bash
./scripts/demo count10b --flows all --through verify --waves --run-id counter-demo
./scripts/demo pingpong --flows all --through verify --waves --run-id handshake-demo
# Optional: extend the same counter run through the physical flow.
./scripts/demo count10b --flows all --through power --waves --run-id counter-demo --resume --cpus 3
./scripts/plot runs/demos/counter-demo/reports
```

For a short live presentation use the structural demos; physical jobs take
minutes. Show SUMMARY.md/index.html, the waveform timestamps, and reference
plots while explaining the longer physical stages. Interactive SimVision GUI
use was not tested headlessly; the VCD capture itself was tested.

No EDA jobs from these checks remain running after completion. The complete
local certificates/logs are in the fresh-clone test runs; they are intentionally
not published with licensed or machine-specific collateral.

## Runtime-reporting follow-up

The runtime breakdown was checked with a new, one-core FlaxC pingpong simulation
and a cached resume. The fresh invocation recorded generation and structural
verification as EXECUTED; the resume recorded REUSED, with current checking time
separate from the earlier execution time. Both passed the same functional suite.

The existing full counter was resumed serially across all three flows without
rerunning EDA. Its nine stages per flow were explicitly REUSED, with earlier
native execution durations where available. Unknown older generation durations
remained blank. Reports preserve separate invocation history; no old timing was
silently relabeled as new work. The unit/checker suite now has 40 passing tests,
including failed/interrupted stages, missing timings, and resume history.
# December 1 controlled methodology follow-up

The [controlled study](../published-results/methodology-2026-12-01/README.md)
adds ten accepted cases: corrected pingpong in all three flows, six counter
source controls at 45% utilization with matched explicit initialization, and
same-source FlaxC DIMS pingpong. Each passes native checks, full three-corner
routed replay, checked activity and modeled power gates. Sources, maps, all
three library views, constraints and result evidence are revalidated by the
methodology collector. Negative-delay clamping remains accepted, with physical
input arcs at new timing cuts explicitly checked in routed SDF.

The original 50% FlaxC counter and one generic-cleanup retry failed geometry;
both remain failed. No power was accepted from them. The successful 45% retry
is separately labeled. Default `legacy` remains available; the new candidate
has not been rerun across all eleven presets. No compiler repository changed.

The dependency-free checks now total 50 passing tests (32 public-flow tests and
18 common tests). A completed DIMS case also resumed successfully with every
stage labeled REUSED and no new EDA execution. Curated plots are generated with
the installed matplotlib 3.7.1 using one numerical-library thread.


## Placement/loading controls follow-up

Three additional ungrouped pingpong cases pass the same full pipeline. Paired
synthesis topology, exported SDC, stimulus and floorplan areas match the guided
parents. The [placement-control publication](../published-results/placement-control-2026-12-01/README.md)
contains the six paired rows and presentation figure. Both DR areas are unchanged;
bundled area changes by less than 1%.

The loading reconstruction safety tests reject unowned/changed cells and outputs
with consumers or ports. Controlled-case checks reject changes to synthesis,
workload, density, floorplan, placement or the sized graph when those must remain
fixed. There are now 62 passing dependency-free checks (44 public-flow and
18 common). All three pingpong loading reconstructions pass the full native/replay/power
pipeline; matched sized pin/port graphs are checked, and VCD/Liberty leakage
reconstruction explains the power change. Counter generalization is tracked
in the investigation checkpoint; unit tests alone do not qualify it.


The self-update counter loading control also passes all three flows, each with
1,181 transactions per routed corner; native pin/port graphs match the parents
before reconstruction. A subsequent activity audit found that the historical
64-vector prefix contains only loads and leaves a bundled guard latch unwritten.
That strict leakage reconstruction was rejected and preserved; no state was forced.

The separate named balanced workload passes 68 nominal routed transactions per
flow, measuring 64 after four warmups (16 loads, 24 up, 24 down, including wraps).
Checked native power and strict known-load-input leakage reconstruction pass
for all three unchanged routed designs. Cached named-workload validation passes
without EDA reruns. Unit tests enforce operation coverage, warmup-window placement,
invalid empty measurement rejection, and matching nominal characterization.


## Full corrected-reference rollout (active)

The dependency-free suite now passes **70 checks** (52 public-flow, 18 common).
New regressions check semantic coverage inside the measured window for every
preset, reject a load-only counter prefix and a GCD workload missing one strict
operand order, reject changed cohort inputs, and prevent failed rows from
publishing stale area/power values.

Threshold8 passes all 1,664 commands at all three routed corners in all three
flows, native checks, explicit coverage workloads, known dummy-load states and
checked power. The independent reference collector revalidates those rows.
The rest of the 33-row cohort is active, not claimed complete. Read the live
rollout status and the investigation checkpoint before launching native jobs.


The counter role audit now includes every AND2 drive class and explicitly leaves
unknown source ownership unattributed. Its regression covers mixed X1/X2 cells;
whole-family counts and physical metrics were already correct, while an earlier
X2-only ownership split was corrected. Another regression rejects any unrecorded
prepared-file edit or instance-specific target-repair configuration at collection.


Live collection now hashes and preserves the exact status snapshot it read,
preventing a concurrently advancing queue from changing the selection hash.
The regression changes the live status during collection and verifies that the
saved snapshot/hash remain consistent. Native measurements are not rerun by this
accounting correction. Older checkpoint collections remain locally preserved.


December 1 corrected-reference collection/report update: **53 public-flow tests
and 18 common checker tests pass (71 total)**. The suite includes failed-row
metric exclusion, immutable selection snapshots, prepared-input edits, native
geometry rejection reporting and all-drive AND ownership. Plot generation was
smoke-tested from independently collected data, including the partial failure
matrix and area composition. These software checks do not replace EDA/replay
certificates; the live 33-row cohort remains separately reported.


The read-only routing-stage/reuse audit adds four passing regressions (57 public
flow tests total, plus the previously passing 18 common checks). Tests cover
missing/ambiguous markers, non-causal warning interpretation, obsolete import
net labels, cell-type mismatch, changed functional wiring and connected dummy
outputs. It does not execute EDA or qualify a future reuse policy.


The load-reconciliation planning prototype adds two unit regressions; **59 public
flow tests pass**, with the 18 common checks unchanged (77 total). Six saved-data
CLI checks independently reproduce the bulk-rebuild desired load multiset using
the real all-corner planner/ownership validator. No native integration or new
physical qualification is claimed for this prototype.


Original corrected-reference cohort completed: independent final collection
accepts 28/33 rows and preserves five native geometry/connectivity rejections.
The separate experimental branch has 65 public plus 18 common passing tests
(83 total), including six new native-plan/receipt fixtures. Its Cadence
qualification is still pending; software tests are not a native flow pass.

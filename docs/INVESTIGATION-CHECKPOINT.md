# Investigation checkpoint — December 1, 2026

**Current resume state:** the original cohort finished: **28 qualified / five physical rejections**, no pending reference rows. [Final results](../published-results/reference-v2-2026-12-01/README.md).
The [pause checkpoint](PAUSE-CHECKPOINT-2026-12-01.md) is historical. Experimental reconciliation remains separate: its first six controls finished with three qualified and three experimental-checker rejections. See the current pause update below.

## Current state — 2 December, six controls complete; source study active

**All six reconciliation controls independently qualify.** Pingpong checks 288
and GCD 369 full transactions at each of three routed corners, plus native
physical/electrical checks, typed graph/load proof, real SDF cut-input arcs,
covered nominal workload and known-load-state power. Both previous GCD DR shorts
are absent without an HLS/compiler/source or target-net repair change.

All six parent fingerprints match, including desired final loads. Four qualified
parent pairs have identical cell counts/areas and power changes below 0.003%.
The two rejected GCD DR parents have no qualified comparison metrics. New GCD
rows qualify at 1.70008 mm² / 729.02997 µW Balsa DR and 1.22008 mm² / 488.75115 µW
FlaxC. Identical starting placement or a unique causal command is not established.

Original reference remains **28/33 qualified**; no historical row was relabeled.
The experimental branch separately publishes all-six results and figures in
`published-results/reconciliation-controls-2026-12-02`.

The nine approved source-copy controls are now running in the sibling checkout,
one native job at a time on two cores (eight-core authorization ceiling).
State: `runs/source-copy-physical-20261202/status.json`; host driver identity:
corresponding `.driver.json`. Do not edit frozen source/helpers. No new source-
variant simulation or physical pass is claimed before independent collection.
The new collector records mapped hardware before constraints as well as routed
cells/area, loads and covered power. Seven software tests and read-only positive/
negative native-evidence collector probes passed; source-study native execution
is still in progress.

The earlier AFS timeout remains preserved. A real retry succeeded in about
54 seconds with no environment or timeout change. The short isolated startup
probe was too conservative as a stop/go test; actual bounded jobs are the evidence.

## First qualified source effect — IIR complete, accumulator running

Independent collection in `runs/source-copy-physical-partial-02-20261202` accepts
4/9 rows (all IIR). The direct-field FlaxC variant passes all 4,737 transactions
at each routed corner and full native/covered-power checks. Area falls 12.08%
and modeled power 12.22% versus its matched FlaxC preset; 84.86% of the previous
area gap to Balsa DR is removed. A real method difference remains in completion
ANDs (94 versus 54). See the [source audit](SOURCE-ARTIFACT-AUDIT.md).

The sibling checkout's `docs/PHYSICAL-SOURCE-CONTROL-ANALYSIS.md` records the
causal analysis, component counts and qualified values. Progress figures/evidence
are in `published-results/source-copy-progress-2026-12-02`. Five accumulator
cases are still incomplete. The native worker continues serially on two cores;
do not alter frozen source/helpers or start another EDA job.

## New source-control evidence — 2 December

Three FlaxC source variants compile under the same binary as fresh baselines:
IIR direct fields 41→31 register bits; accumulator unused-b removal 72→64;
accumulator direct fields 72→54. Both direct variants retain four generated
selector bits. These are logical counts, not new functional or physical results.
See [the source audit update](SOURCE-ARTIFACT-AUDIT.md).

Earlier bounded startup probes timed out; a real native workload subsequently
passed without a flow change. The three new variants still await simulation. The nine matched
physical controls are now approved up to eight cores, one job at a time (plan
two cores); the original six reconciliation controls retain their four-core cap.
Finish those controls first when startup recovers, then the matched-source batch.
The sibling experimental checkout has the concrete sources, compiled-count
report/manifest and `docs/source-copy-physical-plan.json`. Approval is recorded;
do not ask again for either batch.

## Objective and present conclusion

Separate physical differences caused by HLS methods from shared script artifacts,
technology mapping, and the way we wrote the examples. There are traced method
differences, but the historical branded area rankings mixed these factors.

Start with the [concise summary](PHYSICAL-DIFFERENCES-SUMMARY.md),
[controlled tables/figures](../published-results/methodology-2026-12-01/README.md),
and [root-cause audit](METHODOLOGY-AUDIT.md). The original ten controlled cases plus three placement and six loading
follow-ups are fully accepted under the stated negative-delay clamping/modeling assumptions. Do not
replace the eleven-circuit historical table or claim universal compiler rankings.

No compiler repository was edited. Source experiments live in the parent
repository under `designs/count10b/variants/`. Default physical policy remains
`legacy`; `explicit-cuts` is qualified here for the selected small circuits.

## Completed work

- General Genus feedback policy: derive explicit timing cuts at surviving sink
  pins, remove automatic loop breakers, and guard every export boundary.
  Never cut a protected bundled-data delay input. Handoff certificates bind
  native inventory, Verilog, SDC, SDF and stage counts; cached resumes validate them.
- Routed SDF audit: every newly cut physical input still has its gate-delay arc
  in typical/slow/fast routed SDF. Checks run before simulation and at power/report
  prerequisites. This avoids getting a pass by omitting the gate delays.
- `pingpong` all three flows at 50% utilization: all gates pass. Removing automatic
  buffers and their load cells reverses the FlaxC/Balsa DR area order.
- Counter original sources: Balsa modes pass at 50%; FlaxC fails geometry at 50%
  and passes a recorded 45% capacity retry. The mixed-density rows are qualification
  evidence, not the controlled compiler comparison.
- Counter source controls: six accepted cases at **45%, explicit initial zero**,
  comparing sequential self-update and scratch/parallel in all three flows.
  Both compilers introduce eight self-update temporary bits. Balsa's conflict
  analysis captures only two guards in the sequential form; FlaxC captures four.
- FlaxC `pingpong` DR versus DIMS, same source and 50% flow: both pass. Four C2
  minterms per AIG AND add exactly 432 initial mapped cells. The final area delta
  is fully accounted for by C-element gates, ordinary buffers and dedicated loads.
- Read-only loading audit: staged additions can be consolidated after sizing;
  zero-wire planning is conservative. Nominal SPEF screening joins by physical
  pin identity, not unstable net labels, and excludes coupling capacitance.
  These are predictions, not replacement layouts or verified savings.
- Identified the bundled target's fixed 16-delay acknowledgement margin as a
  technology correctness repair with unoptimized margin. Earlier latch pulse
  violations justify some correction; 16 is not a proven global minimum.
- Text elaboration inventories are now emitted before physical optimization.
- Failed optional global routing cleanup did not fix the counter short. Its
  knob/code were removed from the maintained flow. A separate placement-guide
  policy control passes all three pingpong flows, as described below.
- Aggregate collection revalidates sources, all three library hashes, mapping,
  constraints, native area, replay/activity/power evidence and absence of physical
  automatic loop buffers. Figures are reproducible from curated data without EDA.

## Evidence locations and failures

**Completed placement control:** `runs/demos/pingpong-ungrouped-20261201/`
passes all three flows at 50%, two cores, same preset sources/DR styles and
explicit feedback cuts. Removing one Balsa / two FlaxC guides leaves both DR
areas unchanged and reduces bundled area by 0.59%, with bundled power up 2.60%.
The collector verifies identical normalized synthesis topology and exported SDC,
source, mapping, constraints, vectors, utilization, and floorplan areas.
[Curated paired results and figure](../published-results/placement-control-2026-12-01/README.md).

**Completed final-loading control:** `runs/demos/pingpong-load-rebuild-20261201/`
passes all three flows at 50%, two cores, explicit cuts and ungrouped placement.
Complete sized pin/port graphs match parents. All non-load active categories
retain counts/areas. Rebuilding only owned dummy loads reduces area 2.08% /
4.46% / 0%, and modeled power 3.64% / 17.51% / 26.03%, respectively. Independent
Liberty-state/VCD integration explains essentially all the leakage decrease.
[Curated paired table, plot and concrete FlaxC example](../published-results/loading-control-2026-12-01/README.md).
The generic opt-in `--load-policy rebuild-final` validates ownership, exact
inverter types and unused outputs before removal; native completion and immutable
input hashes are checked on reuse. All-corner zero-wire min/max planning and
all existing native/replay/power gates remain mandatory. Default is `incremental`.

**Completed counter generalization:** `runs/demos/count10b-self-load-rebuild-20261201/`
passes all three flows, matched self-update sources/explicit initial zero, 45%,
two cores and historical guides. All three full routed corner replays check
1,181 commands. Paired sized graphs match; only load categories change. See
[counter paired results](../published-results/counter-loading-control-2026-12-01/README.md).

**New root cause: counter power stimulus.** Default stateful activity takes the
first 64 vectors; all are loads, and the first count operation is vector 402.
The full correctness suite still covers counting. In bundled self-update,
`raw/I15/I2/u` (`LAT_X4PC_T5`) drives `c42_d`, the one-bit up-count `guard`
(Breeze component 15, source `if count_reg /= max_count`). The load-only prefix
never writes it: VCD stays X throughout the measured window. A strict dummy-load
leakage reconstruction rejected `FLX_MINLOAD_import_000251/A`; no binary duty
or attribution was invented. The rejected read-only attempt is documented,
not a functional failure of externally valid results.

**Completed activity correction:** `scripts/power-workload` runs a named ordered activity
fixture and separately named power directory on an already qualified routed
run, with the shared lock and one low-priority core. It never reruns synthesis
or APR and never overwrites old power. New `designs/count10b/activity-balanced.json`
has four warmup operations (load 5, down, up, load 0), then 64 measured operations:
16 loads, 24 up, 24 down, including both wraparounds. Independent oracle and
normal protocol/timing/annotation checks apply; strict load-input leakage
integration must find no unknown intervals. The invocation is
`runs/counter-balanced-workload-20261201/` and uses the three reconstructed
counter layouts above, activity/power label `balanced-counter-v1`. Check its
completion receipts if resuming. All three named activity/power estimates pass:
80.52329 / 116.31643 / 117.86046 µW (bundled / Balsa DR / FlaxC). Each checks
68 transactions and measures 64 after four warmups. Strict reconstruction finds
no unknown dummy-load input interval. A cached invocation revalidates all three
without EDA. [Balanced workload report](../published-results/counter-balanced-workload-2026-12-01/README.md).
No compiler changed. Those controlled jobs are complete; the later full-reference
rollout described at the end of this checkpoint is now active.

`docs/methodology-cases.json` selects the ten accepted cases. Its relative batch
paths resolve under ignored `runs/demos/`; the curated results JSON binds receipts
by hash. The new study README contains exact reproduction/collection commands.

Preserve these failures:

- `runs/demos/count10b-explicit-cuts-20261201/count10b/flaxc`: one MT1 short at 50%.
- `runs/demos/count10b-explicit-cuts-drc-20261201/count10b/flaxc`: same short after
  generic global cleanup, not an accepted physical/power result.
- `runs/investigations/feedback-2026-12-01/short-query/`: diagnostic DEF shows two
  distinct OR-gate input nets crossing; no net-specific repair was applied.
- Earlier feedback probes preserve their rejected prerequisite/Tcl attempts.
- `runs/investigations/feedback-2026-12-01/elaboration-query/`: native database
  restore failed because the database references deleted tmpfs library/LEF paths.
  Genus process exit zero did not mean successful restore. No restored inventory
  was accepted. New text inventories and existing preserved-instance logs provide
  accounting; native restart relocation is still unresolved tooling work.

Original raw runs and tables were not overwritten. Earlier versions of the
aggregate collection are under ignored `runs/methodology-first-collection-20261201/`
and `runs/methodology-final-audit*-20261201/`; primary measurements did not change
when provenance and area-category checks were strengthened.

## Prioritized next experiments

1. **Trace the residual counter non-load area by logical owner and sizing.**
   After matched self-update sources and load reconstruction, Balsa DR has
   0.19560 mm² non-load area versus FlaxC 0.21704. The cell-type CSV sums exactly
   to the 0.02144 difference: +59 AND2 and +56 NOR2 in FlaxC are partly offset by
   fewer INV/OAI/AOI/higher-arity gates. Initial inventory confirms the complete
   AND2 family is 263 versus 210 and NOR2 is 80 versus 24 **before constraints/APR**.
   FlaxC has 77 extra ordinary AND2 but 24 fewer C-element AND2 (all drive strengths included). NOR2 roles trace
   to 55 reset C-element outputs + 23 SRL feedback + two direct gates in FlaxC
   versus two reset C outputs + 22 direct gates in Balsa. The mapped-before-APR
   CSV and gate-origin JSON record this evidence. The all-drive role audit now accounts for every AND2: write completion 72
   versus 40, gated reads 68 versus 72, expression/operator 30 versus 12, other
   control 38 versus 7, C-element decomposition 55 versus 79 (FlaxC versus Balsa).
   Completion is per write site in FlaxC versus per shared variable interface in
   Balsa. Any factoring optimization needs per-caller ack routing and exclusivity
   proof, not gate deletion. See COUNTER-WRITE-COMPLETION.md. Do not call the entire remaining gap intrinsic
   to HLS: reset/C-element decomposition and drive choices remain confounders.
2. **Promote explicit workload/coverage contracts.** Named balanced counter power
   is complete, but `scripts/demo` retains historical activity selection for
   compatibility. Add design-specific workload metadata/semantic coverage and
   warmup requirements before interpreting all other stateful powers. Preserve
   state history; do not independently sample commands that depend on earlier
   state. Check unknown activity separately from external functional correctness.
3. **Broader policy qualification.** Final-load reconstruction passes pingpong
   and the self-update counter in all three flows. Scratch-counter, DIMS and the
   other presets have not been rerun with it. Keep defaults unchanged until the
   chosen reference policy is qualified. Larger arithmetic APR jobs require the
   user's shared-server resource approval; do not silently launch an eleven-case
   batch. Preserve routing failures and density changes as separate results.
4. **Bundled acknowledgement margin.** A named delay-depth sweep on small circuits
   can test whether 16 protected cells is excessive. Retain pulse-width/setup/hold
   and all three corners; do not suppress a violation to shrink area. A finite
   passing depth is not universal matched-delay or bending qualification.
5. **Architecture-matched arithmetic and compiler methods.** Normalize sharing,
   widths, initialization, source lifetimes and indication assumptions for cubic/
   dot before assigning their large gaps to HLS. Balsa need not be bit serial.
   Guard or temporary elimination requires sound liveness/stability reasoning;
   both compilers snapshot self-updates. Use an isolated compiler branch if a
   necessary compiler change is demonstrated, preserving the teammate's checkout.
6. **Sizing/environment sensitivity.** Measure inherited 75,000 ns path objectives,
   fanout 8, external driver/load and physical palette effects one at a time.
   These are engineering choices, not clocks or qualified performance limits.
   Higher drive labels can have smaller area in this PDK. Use actual native mix.
7. **Extracted-aware loading and power stimulus.** Nominal wire screening is not
   all-corner proof; wires routed solely to removed loads may disappear. Never
   waive explicit library minimum capacitance or count coupling as a fixed floor.
   Current power still uses synthetic serial 1,750 ns supplier / 100,000 ns output
   hold. Representative/fixed-arrival workloads and per-instance native power
   would separate structural cost from dwell assumptions. Model-based energies
   and event durations are not maximum-throughput or bending qualification.

The future custom C-element is for **FlaxC only**, per the user's plan. DR and
DIMS have 75 and 183 AL_C2 instances in pingpong, so report their custom-cell
scenarios separately. Do not predict final savings from a four-to-one gate-count
replacement: real cell area/power/loading/reset views and full reruns are needed.

## Shared-server and verification rules

- At most four logical cores combined, low priority, one native job at a time.
  This phase used two cores for physical jobs and one for other tool jobs.
- Ask before materially heavier work; avoid large parallel builds and broad scans.
- Keep generated native/PDK files, local paths and credentials out of Git.
- Preserve failed runs, exact sources and parameter changes. No forces, targeted
  repair lists, timing-violation waivers or compilation-only functional passes.
- Negative-delay clamping is accepted for current comparisons; full timing-model,
  analog and bending qualification remain deferred. Calibre signoff is not claimed.
- The nineteen controlled physical cases and three named balanced nominal
  activity/power cases are complete. See the active full-reference rollout below
  before launching jobs; that later cohort is still running.
  Do not restart completed
  physical jobs merely to regenerate tables/plots; collection and plotting are
  separate commands. Extend the candidate to other presets only with new evidence.


## Active full-reference rollout (user authorized December 1)

The user requested all remaining physical-comparison circuits and explicitly
approved the larger cases, sequentially at low priority on at most four cores.
[Rollout plan and commands](REFERENCE-V2-ROLLOUT.md). All eleven presets / three
flows use explicit cuts, rebuilt loads and ungrouped placement. Initial density
is 50%, with all counter flows at 45%; source presets remain unchanged. Historical
mixed-density values remain separate. Each primary power uses an explicit
warmup + 64-operation semantic-coverage contract and known-load-state checks.

First batch: `runs/demos/reference-v2-threshold8-20261201/` passes all three
flows, each with 1,664 full transactions at each routed corner. Named comparison-v2
activity and power also pass (strict known dummy-load input checks included).
Primary area / power: bundled 0.15992 mm² / 72.65380 µW; Balsa DR 0.39688 /
165.55987; FlaxC 0.31264 / 118.01890. These are not isolated loading-policy deltas.

**The cohort runner is active:** `runs/reference-v2-20261201/` holds status.json,
RESULTS.md and CSV. Read current_action for live progress.
Do not launch another native job or a second cohort. The cohort/native locks
and watchdog lease protect against overlap. Source plan/infrastructure/activity
contracts were committed and pushed as d5ceccb. All larger cases are already
user-approved on up to four cores, serially at low priority.

Resume only if the driver has ended and no native lease remains:
`scripts/reference-study docs/reference-v2-plan.json --output runs/reference-v2-20261201 --resume`.
The runner reuses completed physical stages; failed targets remain retained.
Independent final collection is mandatory before publishing the full comparison.


The foreground cohort terminal wrapper later ended with SIGTERM after the
completed iir8 physical batch. All three full 4,737-vector / three-corner replays
and default power receipts were already complete; they were not relabeled or
rerun. The detached launcher resumed the same study using checked cached stages.
Read `runs/reference-v2-20261201.driver.log` and `.driver.json` alongside live
status. The host PID/start identity was verified alive; host native leases still
serialize jobs. **Use host/escalated execution for PID/lease checks and launching
EDA**: sandbox `/proc` has a different PID namespace and cannot establish host
liveness. Do not launch a second driver based on a sandbox-only dead-PID result.
The active driver now continues the explicit workloads and remaining cohort.


The detached queue subsequently completed iir8 explicit comparison-v2 workloads
in all flows: bundled 88.08802 µW, Balsa DR 179.78526 µW, FlaxC 184.52948 µW.
All 4,737 full vectors already passed at all three routed corners. Six of 33
rows are qualified; the live status has advanced to accumulator8. These are
progress values, not a claim that the remaining circuits passed. The source
runner/publication infrastructure was pushed through 8c76f81 before this update.


A read-only all-drive counter role audit corrected an earlier attribution scope:
Balsa's role split had filtered X2RL, omitting four X1 C-element ANDs and two X1
operator ANDs. Total 210/263 family counts and areas were already correct.
Correct roles are published with hashes; the new `and_gate_roles.py` regression
includes both drive strengths and leaves unknown ownership explicit. This did
not change a circuit or affect the running reference cohort.


The independently collected [corrected-reference snapshot](../published-results/reference-v2-2026-12-01/README.md)
now contains **18/33 qualified rows**: threshold, IIR, accumulator, original counter,
pingpong and decision tree, in all three flows. ALU physical stages have finished
and its explicit workloads are in progress; read live status before launching
anything. The larger cases are already approved. The detached host driver
PID/start identity is recorded in its driver JSON and was verified alive.
Collection now freezes the exact status bytes used for selection, validates
all prepared-file hashes, and preserves a status snapshot with the published
evidence. Earlier qualified measurements and recorded hashes are unchanged.

Read-only source audits confirm retained accumulator `b` storage and IIR field
copies. The [completion analysis](COUNTER-WRITE-COMPLETION.md) traces per-write-site
versus shared-interface comparators, plus binary versus higher-arity completion
trees. No compiler or native flow was changed for these observations. Next: let
the approved serial cohort finish, independently collect all rows, refresh plots,
and distinguish rejected rows from qualified metrics. Then test source-normalized
controls separately before assigning remaining gaps to HLS methods.


The ALU completed: bundled and FlaxC qualify; Balsa DR is rejected for one MT1
short at 50%. Structural tests and all three native electrical-limit checks
passed, but geometry failed; no routed replay/power was launched for that row.
[Failure evidence and next diagnostic steps](REFERENCE-V2-FAILURES.md). The queue
continues to GCD without target repairs. Twenty rows now qualify. A separate
[cross-circuit AND audit](COMPLETION-ACROSS-CIRCUITS.md) traces the first six
qualified dual-rail circuit pairs; no extra EDA was needed.


GCD native routing rejects both dual-rail flows at 50% (one MT1 short each);
bundled passes physical/three-corner replay and is completing explicit workload.
The Balsa short involves tie-low routing/storage pin; FlaxC involves a signal
wire/C-element feedback pin. These are retained physical failures, not proven
compiler functional bugs or one established shared cause. The larger approved
queue continues to quadratic, dot product and cubic. No extra native diagnostic
job or target repair was launched.


Published snapshot now independently accepts **21/33**, rejects three native
routing rows and leaves nine pending. It includes native-derived area shares
for dedicated loads/protected delays/other cells. All previously qualified
measurements and recorded hashes are unchanged. GCD bundled named workload
passes; quadratic bundled full three-corner replay passes while its dual-rail
APR is running. The custom read-only GDS/LEF pin-coordinate diagnostic remains
inconclusive and stays ignored; native database querying is the next step after
the serial cohort. Do not claim its guessed placement matching as a root cause.


All quadratic variants qualify, so live totals are **24 accepted / 3 routing
rejections / 6 pending**, with dot product then cubic running on approved four
cores. Independent collection checkpoint-09 revalidates those 24 rows. The
read-only route-stage audit localizes GCD’s first observed DRC count change to
the late load replacement/placement/routing sequence (0 before, 1 afterward
in each DR flow). ALU already reported a violation before that stage.
Eco-place ratio warnings also occur in all 24 passing rows; they alone are not
a root cause. No physical helper or compiler was changed.

A generic candidate is to reconcile, rather than recreate, the exact final load
multiset. Read-only matching on **current native nets** finds 1,380/1,529 FlaxC
GCD and 1,736/2,268 Balsa GCD loads reusable, with identical non-load pin graphs
and primary ports. The new route_stage_audit.py and four regressions record
that projection without claiming a verified repair or area/power saving. The
[rejection document](REFERENCE-V2-FAILURES.md) specifies proof obligations and
next controls. Finish the immutable cohort before changing physical helpers.


The non-mutating `flow/load_reconcile_plan.py` prototype now computes the full
fresh desired plan on a virtual graph and reuses exact type/net/pin matches.
Its reproducible CLI exactly matches all six saved final load multisets (GCD DR
pair, failed ALU DR, pingpong all flows), with two extra unit regressions.
Aggregate proof is curated as `load-reconciliation-prototype.json`; full actions
stay ignored. This is **not** native integration or a routing/functional pass.
The active cohort remains unchanged; do not edit frozen common helpers yet.


On resume, independent final collection verified 28/33 rows. Cubic bundled
passes; Balsa DR cubic has one MT2 short and FlaxC cubic has two dangling-wire
warnings (DRC itself passes). The full reference publication was refreshed,
preserving every earlier accepted measurement/hash and all supplemental evidence.
The detached driver and native lease were confirmed stopped on the host.

The separate branch now has 83 passing software tests, including six native-
receipt fixtures. They exposed/fixed acceptance of incorrect cached action
counts. Tcl completeness/legacy/zero-addition guards pass without EDA. Native
qualification remains unverified. Branch `reconcile-final-loads`, commit 3a38814,
has a concrete six-case GCD/pingpong plan; additional resource permission was
requested asynchronously and then granted by the user for all six controls.


**Additional controls approved and started:** the user authorized pingpong/GCD
in all three flows, at low priority, one native job at a time, at most four
cores. The separate checkout is at `f19306c` (branch `reconcile-final-loads`);
85 software tests pass, with eight dedicated receipt tests. Its three pingpong
structural suites pass (288 each). A first FlaxC pingpong physical control is
running on two cores before the remaining controls. No reconciliation native
result is accepted yet. The first case is prepared under the all-flow contract
`reconcile-final-pingpong-20261201` so the cohort can reuse its stages.

The six-case frozen plan is `docs/reconciliation-controls-plan.json` in the
experimental checkout. Preserve the original reference helpers in this checkout.
The new study driver has not started yet: inspect the manual smoke's native
exit/log/evidence before launching the rest, and check host lease liveness.

# Investigation checkpoint — December 1, 2026

## Objective and present conclusion

Separate physical differences caused by HLS methods from shared script artifacts,
technology mapping, and the way we wrote the examples. There are traced method
differences, but the historical branded area rankings mixed these factors.

Start with the [concise summary](PHYSICAL-DIFFERENCES-SUMMARY.md),
[controlled tables/figures](../published-results/methodology-2026-12-01/README.md),
and [root-cause audit](METHODOLOGY-AUDIT.md). The original ten controlled cases plus three placement and three loading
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

**Active generalization:** `runs/demos/count10b-self-load-rebuild-20261201/`, all
three flows at 45%, two cores, explicit cuts, historical hierarchy guides and
matched sequential self-update sources (explicit initial zero). It compares to
the corresponding existing self-update cases, changing only final loading.
`docs/methodology-counter-loading-cases.json` declares the pairs. Do not claim
this counter batch passes until each native/replay/power gate finishes. Check its
status/logs before launching another native job. No compiler repository changed.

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

1. **Extend final-loading reconstruction beyond pingpong.** The controlled
   pingpong experiment passes; finish the counter generalization above. It tests
   rebuilding only the flow-owned dummy loads after the last sizing pass, rather
   than retaining early loads and appending more. Validate ownership/cell types
   and unused outputs before removal; do not delete useful logic. Keep initial
   sizing/placement policy fixed to isolate this change. The pingpong area predictions were confirmed, including
   unchanged FlaxC area despite fewer cells. Model leakage attribution now
   explains the large power reduction. All three corners, native limits, routed replay and
   checked power must pass before calling a saving real.
2. **Extracted-aware loading is a separate experiment.** Nominal wire screening
   is not all-corner proof. Wire routed solely to dummy cells can disappear when
   they are removed. Route/extract the functional network and use actual bounds;
   never waive explicit library minimum capacitance or count coupling as a fixed
   minimum-load floor. Keep first-failure evidence and do not chase best QoR.
3. **Bundled acknowledgement margin.** A named delay-depth sweep on small circuits
   can test whether 16 cells is excessive. Retain protected delay types and all
   pulse-width/setup/hold checks; do not suppress a violation to shrink area.
   A finite passing depth is not universal matched-delay/bending qualification.
4. **Compiler guard/liveness methods.** Trace stable guards and temporary sharing
   before proposing a compiler branch. FlaxC's guard registers have a stability
   purpose; eliminating them requires a sound controller/evaluation change, not
   deleting registers in emitted Verilog. Both compilers snapshot self-updates.
   Preserve the teammate's working async-hls checkout; any necessary compiler
   experiment should use an isolated branch/checkout and explicit patches.
5. **Architecture-matched arithmetic.** Normalize sharing, widths, initialization,
   source lifetimes and indication assumptions for cubic/dot before assigning
   their large gaps to HLS. Both cubic sources already use Horner form. Balsa need
   not be bit serial; its current iterative helper is a source architecture choice.
6. **Sizing/environment sensitivity.** Record the effect of the 75,000 ns path
   objective, fanout 8 and fixed external driver/load. They are choices, not clock
   periods or qualified performance limits. In this library a higher drive label
   can have smaller area; use actual native cell mix, not generic CMOS intuition.
7. **Power stimulus sensitivity.** Current power uses a synthetic serial workload
   with 1,750 ns supplier response and 100,000 ns output hold. Logical vectors
   match, but internal dwell times and completed operations per second can differ.
   Representative/fixed-arrival-rate workloads and per-instance power attribution
   would separate structural cost from this environment; do not assign area
   category percentages directly to power.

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
- The original ten controlled cases are complete; check the loading-control
  batch above for current activity before launching another job. Do not restart completed
  physical jobs merely to regenerate tables/plots; collection and plotting are
  separate commands. Extend the candidate to other presets only with new evidence.

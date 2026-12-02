# Load reconciliation branch checkpoint — 1 December 2026

**Work in progress. Native integration has not run in Innovus or Xcelium.**
Software tests pass: 67 public-flow plus 18 common tests (85 total), including
eight dedicated native-plan/receipt tests with synthetic views. Tcl completeness
and the zero-addition/legacy placement guards were checked without EDA. Real
Innovus command execution and Xcelium qualification remain unverified. Do not describe this branch as a verified
physical repair.

## Purpose and root-cause evidence

The original corrected-reference cohort uses bulk final load reconstruction.
Its two GCD DR layouts report zero router DRCs before reconstruction and one
short after the late placement/routing sequence. The failed Balsa DR ALU already
reports a violation before reconstruction. This localizes GCD's failure stage;
it does not prove a specific command caused the short.

The bulk sequence deletes/recreates roughly 38% of instances. The ecoPlace
warning also occurs in passing cases, so the warning alone is not a diagnosis.
A virtual-graph prototype reproduces the exact final desired load multiset for
six saved cases. Reusing exact current-net/type/input matches would retain
1,380/1,529 FlaxC GCD loads and 1,736/2,268 Balsa GCD loads. This is shared flow
engineering, with no HLS/compiler change or hard-coded target-net repair.

## Implemented, not yet natively qualified

- Opt-in `reconcile-final` configuration; defaults remain unchanged.
- Shared all-corner ownership validator accepts the explicitly reserved new load
  namespace when validating final mixed retained/new loads. Default import-only
  validation remains intact.
- Native planner computes the desired plan on a virtual graph without old owned
  loads, preserves exact matches, and emits keep/remove/add actions.
- Tcl preflights old types/input nets and new-name collisions before mutation,
  changes only owned unused-output inverter loads, and places new cells.
- A final native snapshot is planned after all timing/SDF reports. Its verifier
  independently recomputes the plan, checks final load ownership/multiset,
  unchanged non-load connectivity/ports, native completion and bound file hashes.
- Cached execution checks require the new graph receipt and matching restored
  load inventory. The receipt explicitly is **not** functional/physical acceptance.
- Existing geometry/electrical, three-corner replay, SDF coverage and workload
  power prerequisites remain required. No density changes or waivers are added.

## Required next work

1. Dedicated tests now check native-plan file generation, stale/missing proof,
   wrong counts/restored inventory, changed non-load wiring/ports, consumed
   outputs, wrong load types and zero additions. They exposed and fixed acceptance
   of incorrect cached action counts. These are software tests, not a native pass. The cached-count weakness existed only in this unqualified candidate; no published physical result used it.
2. Check the Tcl command/API path and zero-addition path. No native tool has run
   this code. Review the complete diff against the original branch before launch.
3. Finish and independently collect the original immutable cohort in its original
   checkout first. Its background runner is bounded to cubic and then exits.
   Keep its physical helpers untouched so its freeze/provenance remains valid.
4. Ask for approval before an additional physical batch, per the user's shared-
   server constraint. Suggested first controls: GCD and pingpong, all three flows,
   same 50% density, explicit cuts, ungrouped placement and comparison-v2 activity;
   one low-priority native job at a time, at most four logical cores.
5. Use new run IDs. Compare the pre-treatment sized graphs and exact final load
   multisets with the saved bulk-rebuild parents. Require native DRC/electrical
   checks, full typical/slow/fast replay, covered nominal power and known load
   inputs. Preserve failed attempts and exclude their primary measurements.
6. If GCD still shorts, investigate native pin-access/routing evidence; do not
   promise reconciliation fixes it. The ALU's earlier short requires separate
   diagnosis. No hand-written net repair lists or automatic density search.
7. Qualify the policy on controls before a uniform new reference sweep or merge.

## Checkout and resource notes

This branch is `reconcile-final-loads`, in the separate local checkout
`hls-verification-flow-control`. Its ignored local configuration reuses the
already-built pinned compilers/PDK; no compiler build/install ran. Submodule
checkouts are clean at the same pins. Their local clone URLs live only in Git
configuration, not tracked files. The teammate's async-hls checkout is untouched.

All native locks must be checked on the host, not the sandbox PID namespace.
No native job from this experimental branch has been launched. The original
checkout owns the currently approved cohort. Never run native jobs concurrently.


The original reference cohort is complete: 28 accepted, five native geometry/
connectivity rejections. The next six-case plan is
[reconciliation-controls-plan.json](reconciliation-controls-plan.json). Its
additional resource approval was granted on 1 December. No experiment has been launched.

Additional receipt regressions reject unexpected loads, incomplete planning
bindings, duplicate restored loads and repeated corner files. All native
qualification remains pending; no additional EDA job has been launched.

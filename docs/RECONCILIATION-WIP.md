# Reconciliation checkpoint — pause after first six controls

**Complete checkpoint: six reconciliation controls and nine source controls
independently qualify. No study/native EDA job remains running.**

- [Six loading controls](../published-results/reconciliation-controls-2026-12-02/README.md).
- [Nine source controls](../published-results/source-copy-physical-2026-12-02/README.md).
- [Causal analysis, remaining factors and next experiments](PHYSICAL-SOURCE-CONTROL-ANALYSIS.md).

Source cleanup saves 12.08% area / 12.22% modeled power in IIR and 15.10% /
15.73% in the accumulator, removing 84.86% / 56.66% of their previous area gaps
to Balsa DR. Native completion structures still differ; disjoint cell accounting
closes their residual area budgets without claiming removable optimization gains.
Interface protocols, indication, mapping/preservation and other source choices
remain comparison factors. No compiler or original preset was changed.

Do not relaunch completed batches. Native code/fixtures remain unchanged so
final independent collections can revalidate. Historical failures and progress
snapshots below are retained; their running/pending language is historical.

## Confirmed results

- [Schema-2 interrupted results](../published-results/reconciliation-v2-interrupted-2026-12-02/README.md):
  one fully qualified row and all three independently checked routed pingpong results.
  The failed named power invocation and incomplete states are retained.

- Original immutable reference: **28/33 qualified, five physical rejections**.
  Its helpers and published results remain unchanged.
- First reconciliation attempt: **3/6 qualified, three checker rejections**.
  Pingpong Balsa DR and FlaxC, plus GCD FlaxC, pass full routed verification/power.
- All six native runs have clean DRC/connectivity/electrical reports. Both earlier
  GCD dual-rail shorts are absent; Balsa DR GCD still lacks routed replay/power.
- Rejected cases: pingpong bundled, GCD bundled, GCD Balsa DR. The new checker
  incorrectly treated cosmetic net renaming as changed wiring. Independent typed
  endpoint diagnosis confirms preserved functional wiring and load destinations.
  Original failed exits/statuses remain failed; no metrics were invented.
- [First-attempt publication](../published-results/reconciliation-attempt-1-2026-12-01/README.md)
  preserves independently collected outcomes and diagnostic evidence.

## Changes and their root cause

- `reconcile-final` retains existing owned load cells that exactly match the fresh
  all-corner required net/type/input plan, removing surplus and adding deficits.
  Bulk reconstruction needlessly replaced many cells late in routing. GCD's old
  shorts first appeared during that late sequence; this localizes a stage rather
  than proving one particular command caused the short.
- Schema-2 checker compares exact typed endpoint partitions instead of unstable
  labels. It also explicitly checks every load's functional destination, a missing
  predicate found in review. It rejects real net merges and wrong attachments.
  This is a conceptual verification-model correction and implementation fix in
  our experimental infrastructure, not a Balsa or FlaxC synthesis change.
- Native failure messages now retain the underlying failure detail instead of an
  opaque empty error list. Failed native stages remain rejected.
- **94 software tests passed (76 public-flow + 18 common).** Schema-2 native graph
  checks and full routed replay pass for all three pingpong flows; the complete
  six-case physical/power qualification remains pending. No compiler repository was modified.
- The default loading policy remains unchanged; no target repair list, waiver,
  density retry, bundled delay-margin change or timing-arc omission was added.

## Resume here

1. Read this document and inspect host study/native leases before launching.
   Keep the original checkout's reference cohort frozen.
2. The schema-2 launch below is historical; do not relaunch it. After the AFS
   stall is resolved, use the fresh-label retry plan in the interruption document:

   ```bash
   ./scripts/launch-reference-study docs/reconciliation-controls-v2-plan.json \
     --output runs/reconciliation-controls-v2-20261201
   ```

   Run on the host with the configured module environment. User approval covers
   these six controls and their corrected-checker rerun: one low-priority native
   job at a time, pingpong two cores, GCD at most four. Do not edit frozen helpers
   while running. No larger sweep has been authorized by this six-case approval.
3. Require clean native electrical/DRC/connectivity, schema-2 graph/load proof,
   full expected-output replay at all three routed corners, real SDF cut-input
   arc coverage, and covered nominal workload power with known load inputs.
4. Independently collect into a fresh output directory:

   ```bash
   source scripts/_env.sh
   python3 flow/reference_collect.py docs/reconciliation-controls-v2-plan.json \
     runs/reconciliation-controls-v2-20261201 --output runs/reconciliation-controls-v2-collection
   python3 flow/reconciliation_report.py runs/reconciliation-controls-v2-collection \
     --parent-root ../hls-verification --output runs/reconciliation-v2-parent-comparison
   ```

5. Compare source/library/mapping/constraint hashes, pre-intervention typed
   graphs and final required load multisets against bulk parents. Identical
   starting placement/routes are not established. Failed parent rows have no
   qualified primary metrics for a numerical comparison.
6. Publish this experiment separately; do not overwrite original 28/33 outcomes.
   Qualify controls before proposing merge or a new full reference sweep.
7. Remaining original rejections need separate diagnosis: Balsa DR ALU/cubic
   already had router violations before load reconstruction; FlaxC cubic has two
   dangling-wire connectivity warnings, not reported opens. No waiver planned.
8. After shared-flow qualification, investigate source-normalized IIR/accumulator
   and matched arithmetic architectures before claiming intrinsic language rankings.

## Evidence and checkout

- Branch: `reconcile-final-loads`, separate `hls-verification-flow-control` checkout.
- Attempt 1 plan: `docs/reconciliation-controls-plan.json`.
- Attempt 1 raw state: `runs/reconciliation-controls-20261201/status.json`.
- Archived independent collection: `runs/reconciliation-controls-v1-collection`.
- Interrupted plan: `docs/reconciliation-controls-v2-plan.json`; preserved study:
  `runs/reconciliation-controls-v2-20261201/status.json`.
- Both pinned compiler checkouts and teammate async-hls sources are unchanged.
- Negative-delay clamping remains accepted; no timing-model/analog/bending signoff.

## Source-control progress and resource approval — 2 December

- The native-library-path loader probe still times out at five seconds; an
  Xcelium version query also timed out at ten seconds. No new EDA run was launched.
- [Three named FlaxC source variants now compile](SOURCE-COPY-CONTROLS.md), using
  the same binary as fresh baseline compiles. IIR register bits 41→31;
  accumulator 72→64 (unused b only) and 72→54 (all copied fields removed).
- The direct variants retain four generated selector bits. These are compiled
  logical counts, **not new functional PASS or physical savings**.
- The user approved the [nine-case matched physical batch](source-copy-physical-plan.json)
  up to **eight logical cores**, one native job at a time. Plan two for these
  small jobs; keep the earlier six-control plan at its own four-core limit.
- First complete the six-case qualification when startup is responsive, then
  verify the source variants and execute matched baselines/candidates. Do not
  change the PDK, circuit timing or tool-installation files to mask AFS delays.

## Completed qualification evidence

- Final independent collection: `runs/reconciliation-controls-v2-retry-final-20261202`.
- Paired audit: `runs/reconciliation-retry-parent-final-20261202`.
- All six parent control fingerprints match, including desired final load multisets.
  All four qualified parent pairs retain identical cell counts/areas and change
  modeled power by less than 0.003%. The two failed GCD DR parents have no
  qualified numeric metrics; new rows qualify at 1.70008 / 1.22008 mm² and
  729.02997 / 488.75115 µW (Balsa DR / FlaxC).
- Both earlier GCD shorts are absent with retained-load placement. No exact
  starting placement equivalence or unique faulty native command is established.
- The new source collector passes a read-only integration probe on an existing
  qualified native run, and rejects that run if presented as another source.
  Its required elaborated inventory separates pre-constraint hardware from APR.

## IIR source control qualified; accumulator ongoing

Independent collection `runs/source-copy-physical-partial-02-20261202` accepts
four of nine rows, all IIR. [Progress publication](../published-results/source-copy-progress-2026-12-02/README.md)
and [analysis](PHYSICAL-SOURCE-CONTROL-ANALYSIS.md). Direct-field FlaxC saves
12.08% routed area / 12.22% modeled power against its matched preset, eliminating
84.86% of the earlier IIR area gap to Balsa DR. Residual completion ANDs 94 versus
54 trace method differences after authored copies are removed. The final source-
study publication must remain separate from this progress snapshot.

## Final source-study checkpoint

- Driver `runs/source-copy-physical-20261202.driver.json` is stopped; host native
  lease was confirmed idle. Study and independent collection both accept 9/9.
- Final source collection `runs/source-copy-physical-collection-20261202`;
  final publication `published-results/source-copy-physical-2026-12-02`.
- Current component audit supports single-procedure Breeze variables, verifies
  stored-bit acknowledgement tree topology, rejects unsupported scope, and
  prevents double-counting native areas. Six audit regressions passed; native
  data from seven qualified DR profiles were checked. Three publisher safety
  tests (including selection-snapshot integrity) passed.
- Main checkout keeps the original historical reference helpers. Research
  implementation is on `reconcile-final-loads`; review integration separately
  without overwriting original references/default sources. No PR/merge yet.
- Next: protocol-normalized input comparison; inspect safely removable constant
  cones versus necessary asynchronous preservation; then compiler completion-
  sharing/stable-guard experiments and arithmetic architecture controls. These
  are new experiments, not missing native checks for the completed nine cases.

# Investigation checkpoint — 2 December 2026

**Reporting update:** [current completed comparisons](../published-results/current-comparison-2026-12-02/README.md)
consolidates nine qualified preset triples, including GCD, with investigation
checkmarks, policy labels and new area/power plots. Generated only from saved
evidence; no EDA runs. Historical 28/33 reference and failures remain unchanged.

**Earlier completed checkpoint: six reconciliation controls and nine source
controls independently qualify.**
An additional two-case Balsa dot-product multiplier architecture study is now
complete on `reconcile-final-loads`; its state is
`runs/dot-multiplier-physical-20261202/status.json` in the experimental checkout.
The user approved up to eight cores; the serial runner uses at most four.
The expanded multiplier passed all 65,536 Breeze byte products and 816 full
frames, plus both encodings' structural Xcelium tests. Expanded bundled Balsa
independently qualifies at **1.00712 mm² / 387.18163 µW** (+20.56% area / +12.97%
modeled power versus iterative bundled Balsa). Expanded DR is **physically
rejected for three shorts**; no routed replay/power or qualified metrics for
that row. Two shorts were reported before final load rebuilding. No retry or
target repair. No study/native job remains running. Follow
[the study protocol](https://github.com/alexngUNC/hls-verification/blob/reconcile-final-loads/docs/DOT-MULTIPLIER-ARCHITECTURE.md).
The objective is to separate HLS-method costs from shared-flow and source-authoring
artifacts, not to select a universally best language from unnormalized examples.

## Checkouts and evidence

- This checkout: `hls-verification`, branch `main`; original reference helpers
  and baseline source presets remain unchanged. Current research code/results
  live in sibling `hls-verification-flow-control`, branch `reconcile-final-loads`.
  No PR/merge yet; source-study commands must run from that checkout/branch.
- Original reference: `docs/reference-v2-plan.json`, state
  `runs/reference-v2-20261201`, final collection `runs/reference-v2-final-20261201`,
  publication `published-results/reference-v2-2026-12-01`. **28/33** accepted;
  no historical failed row was relabeled.
- Six controls, experimental checkout: plan
  `docs/reconciliation-controls-v2-retry-plan.json`, state
  `runs/reconciliation-controls-v2-retry-20261202`, final collection
  `runs/reconciliation-controls-v2-retry-final-20261202`, publication
  `published-results/reconciliation-controls-2026-12-02`. **6/6** accepted.
- Nine source controls: plan `docs/source-copy-physical-plan.json`, state
  `runs/source-copy-physical-20261202`, final collection
  `runs/source-copy-physical-collection-20261202`, publication
  `published-results/source-copy-physical-2026-12-02`. **9/9** accepted.
- Earlier checker failures, interrupted AFS run and 4/9 source progress snapshot
  remain separate. Their pending/running labels are historical. Check host PID/
  start identity and the shared lease before launching anything.

[Concise findings](PHYSICAL-DIFFERENCES-SUMMARY.md) ·
[Final source analysis](https://github.com/alexngUNC/hls-verification/blob/reconcile-final-loads/docs/PHYSICAL-SOURCE-CONTROL-ANALYSIS.md) ·
[Final source table/figures](https://github.com/alexngUNC/hls-verification/blob/reconcile-final-loads/published-results/source-copy-physical-2026-12-02/README.md).

## What is now established

- Feedback-report side effects and redundant staged loads caused substantial
  earlier physical artifacts. Their corrected controls are separately published.
- Exact-match load retention keeps the required final all-corner load multiset
  while avoiding wholesale late replacement. Both earlier GCD DR shorts are absent
  in the six new controls; full replay and covered power pass. Four accepted
  parent pairs retain identical area/cell counts and change modeled power by
  less than 0.003%. Exact starting placement equivalence / a unique faulty native
  command remain unproved. Default policy has not silently changed.
- A literal-net-name graph comparison was an experimental checker bug. Schema 2
  uses exact typed endpoint partitions and verifies actual load attachments.
  Earlier checker-rejected exits remain rejected, not retroactively green.
- The AFS/native-power timeout was preserved. A real bounded retry succeeded in
  about 54 seconds without an environment or timeout change, despite a slow short
  standalone probe. That probe was too conservative as a stop/go gate; prefer
  bounded actual job evidence and preserve any failure.
- IIR direct-field FlaxC: **12.08% area / 12.22% modeled-power** reduction versus
  its matched preset; **84.86%** of the prior area gap to Balsa DR removed.
  Native area 0.47152→0.41456 mm², power 184.53887→161.99618 µW.
- Accumulator unused-b-only control: **6.42% / 7.14%** reductions. Full direct
  fields: **15.10% / 15.73%**, removing **56.66%** of the prior area gap.
  Native area 0.66016→0.56048 mm², power 266.20128→224.32360 µW.
- All source variants pass their own complete native/three-corner/covered-power
  qualification. IIR checks 4,737 outputs per corner, accumulator 1,153. All five
  FlaxC structural inputs match initial compiled records byte for byte. No compiler
  or original preset was modified; the changes are named source variants.
- Method structures remain: IIR normalized FlaxC/Balsa completion ANDs 94/54,
  joins 48/15; accumulator 132/100 ANDs, 70/26 joins. Sharing, captured selectors
  and binary versus mixed-arity trees differ before APR. Seven qualified DR
  inventories have a topology-checked, disjoint area partition that closes both
  residual gaps. These current costs are not promised optimization savings.

## Resources and verification limits

- Shared server: one low-priority native EDA job at a time. The completed six-case
  batch used at most four logical cores; the nine-case batch was authorized up to
  eight but used two (native power one). Existing native runner supports up to
  four; no change was needed to stay below the authorized ceiling.
- No blanket approval for further substantial batches is inferred. Ask before
  new compute-intensive work, per the user's shared-server constraint. Avoid
  recursive filesystem scans; use targeted paths/rg.
- Native PID/lease checks must run on the host, not sandbox /proc or /tmp.
  All native jobs have independent watchdogs. Do not edit frozen helpers/source
  during a study or overwrite failed attempts.
- PASS combines independent expected outputs, protocol/timing/timeout checks,
  real SDF cut-input arcs, native electrical/DRC/connectivity, graph/load proof,
  covered nominal activity/power and known load-input states. It is finite
  verification with accepted negative-delay clamping, not full timing-model,
  analog, bending, antenna or Calibre signoff. No qualified delay comparison.
- Eight source-study regression tests cover grouping, collection bindings and
  publication integrity. Six topology/area-partition tests passed; actual native
  audits cover seven DR profiles. Do not report an unrun full-suite total.

## Next work, without repeating completed native jobs

1. Review integration of the qualified opt-in flow/research branch. Preserve
   original reference provenance/default sources; use a deliberate code version
   when revalidating historical freezes. Do not copy raw/PDK/machine artifacts
   into Git. Keep original teammate async-hls untouched.
2. Normalize native input roles for an isolated core comparison, or count an
   explicit protocol bridge. These Balsa inputs request data; FlaxC inputs accept
   pushed data and acknowledge it. Testbench adapters equalize transactions but
   sit outside mapped area. Canonical native-interface comparison is still valid
   as labeled; it is not a pin-identical core comparison.
3. Audit constant cones versus necessary asynchronous preservation. FlaxC AIG
   simplification precedes physical synthesis; Balsa emits state-holding templates.
   Do not relax feedback/indication protection or claim every current template
   irreducible without a protocol-safe specialization/control experiment.
4. Use the measured completion budget to design exclusive-write sharing, stable-
   guard capture or tree-arity experiments on isolated compiler branches. They
   are optimization strategies, not diagnosed correctness bugs. Selection/reset/
   acknowledgement and return-to-zero behavior must qualify after a change.
5. Dot now has an expanded Balsa architecture control, but its DR layout is
   rejected. Diagnose general routing controls before a matched DR/DR physical
   comparison; do not waive shorts or apply target repairs. Quadratic/cubic
   architectures remain unmatched. Further substantial runs need resource
   approval. [Dot results and analysis](https://github.com/alexngUNC/hls-verification/blob/reconcile-final-loads/docs/DOT-MULTIPLIER-ARCHITECTURE.md).
6. Original Balsa DR ALU/cubic router failures predate final load replacement;
   FlaxC cubic has two dangling-wire warnings, not reported opens. They need
   separate general diagnosis, no density sweep/target ECO/waiver. Original GCD
   rejected rows remain historical; new-policy GCD qualifies separately.
7. A future custom C-element is FlaxC only and a separate technology study. Match
   reset/RTL/Liberty/LEF and physical/power semantics before use. Source cleanup
   changes C2 counts (IIR 84→74, accumulator 131→123→113); cell counts change
   meaning when four mapped gates become one macro. Do not simply subtract area.

Revalidation/reporting commands are in the experimental branch's
`docs/SOURCE-COPY-CONTROLS.md`; detailed source and inventory hashes accompany the
published results. The historical pause document remains available at
[PAUSE-CHECKPOINT-2026-12-01.md](PAUSE-CHECKPOINT-2026-12-01.md).

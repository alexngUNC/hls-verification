# Source-copy controls — 2 December 2026

Documentation/results are available in this checkout; native experiment commands
use the research branch. See [snapshot and execution scope](RESEARCH-REPORT-SNAPSHOT.md).

**Complete: all nine cases independently qualify. No study/EDA job is running.**
[Final table, provenance and figures](../published-results/source-copy-physical-2026-12-02/README.md) ·
[Why the differences occur](PHYSICAL-SOURCE-CONTROL-ANALYSIS.md).

## Initial compiled evidence (historical)

The original FlaxC examples explicitly stored copies that the Balsa examples
accessed directly. Three named source variants compiled using the same
pinned compiler binary as fresh original-source baselines. All five FlaxC
structural inputs later matched those compiled records byte for byte in the
qualified physical study. The table below records the initial compilation stage. No compiler was edited.

| Circuit / FlaxC profile | Register bits | Abstract primitives |
|---|---:|---:|
| IIR preset | 41 | 629 |
| IIR direct fields | 31 | 549 |
| Accumulator preset | 72 | 836 |
| Accumulator remove unused b only | 64 | 775 |
| Accumulator direct fields | 54 | 695 |

[Audited compiled results and hashes](../published-results/source-copy-controls-2026-12-02/README.md).
The report independently counts generated primitives and checks compiler
statistics, identical compiler binary, original/variant source hashes, unchanged
oracle fixtures and physical settings. It does not simulate a circuit.

## What this isolates, and what it does not

- Ten IIR copied bits and eighteen accumulator copied bits disappear when we
  change only the authored field copies. The accumulator intermediate variant
  isolates eight retained bits due to the unread b assignment.
- The direct variants still contain four generated selector bits, explicitly
  labeled `_s0[0..3]` in the netlists. The accumulator also retains its eight-bit
  self-update snapshot `_t1`, as expected. Those are compiler-generated choices.
- Existing Balsa logical-variable counts are 27 IIR / 50 accumulator. The direct
  FlaxC counts are 31 / 54: the remaining logical-storage difference is four
  selector bits in each case. This is a storage-count decomposition, not a full
  area decomposition or an argument that selector state can safely be deleted.
- Datapath AIG AND-node counts stay 75 IIR / 72 accumulator in all corresponding
  variants. Changes include fewer register/write/read/control primitives.
- AL_C2 and AL_SRL are abstract primitives with distinct physical mappings.
  Abstract primitive percentages must not be reported as area/power savings.
- These unverified variants require the original full self-checking Xcelium
  tests before physical measurements. Oracle-file validation alone is insufficient.
- Earlier AFS/startup probes timed out. A subsequent real pingpong workload
  passed Xcelium and native power without a flow/environment change, and the
  six-case qualification queue has resumed. All three source variants subsequently passed their own simulations and
  physical/workload qualification; no preset pass was substituted for a variant.

## Reproduction and next gates

1. The [compiled-control manifest](source-copy-controls-plan.json) lists sources
   and prepared run directories. Reproduce a fresh compiled audit without EDA:

   ```bash
   python3 flow/source_copy_report.py docs/source-copy-controls-plan.json \
     --output runs/source-copy-audit-new
   ```

2. After AFS recovery, first finish the already-approved six reconciliation
   controls and independently qualify them. No default-policy change yet.
3. The [proposed nine-case physical plan](source-copy-physical-plan.json) contains
   six preset baselines (both circuits, all three flows) and three FlaxC variants.
   This uses identical corrected loading policy on every baseline and candidate;
   comparing new candidates against old bulk-rebuild parents alone would confound
   the source change with a flow change. The user approved this nine-case batch on 2 December, up to eight logical
   cores. Plan two for these small cases and keep one native job at a time.
4. Use the existing demo source-override interface. For example, a structural
   check of the direct IIR source, with a fresh run ID:

   ```bash
   ./scripts/demo iir8 --flows flaxc --through verify --cpus 1 \
     --flaxc-source designs/iir8/variants/direct-fields.flx \
     --feedback-policy explicit-cuts --placement-policy ungrouped \
     --load-policy reconcile-final --utilization .5 \
     --run-id iir8-direct-fields-demo-NEW-ID
   ```

5. After structural PASS, use the same command with `--resume --through power`
   and the planned two cores (authorization permits up to eight). Require
   native DRC/connectivity/electrical, full three-corner replay, real SDF cut arcs
   and graph/load receipts. Preserve any rejection; no density search or net ECO.
6. Run `scripts/power-workload` on each qualified routed run using its plan's
   `activity_vectors`, warmup and common `source-copy-v1` label. Independently
   check operation/branch coverage and known load-input states. Default power
   from the demo is not the final paired workload comparison.
7. Independently collect these source-override cases with appropriate checks:
   the preset-only reference collector intentionally rejects source overrides.
   Reuse its evidence validators; do not loosen the original reference gate.
8. Only then publish paired area/power changes, checking primitive/cell roles
   and separating source-copy costs from residual compiler/template costs.

The original presets, reference results, compiler checkouts and teammate's
async-hls tree are unchanged. The nine-case physical batch is approved separately from the six reconciliation
controls. The six-case plan retains its four-core cap; no additional permission
is needed for either approved batch. Both wait for tool responsiveness.

## Executable serial study (recorded commands)

The finite runner uses the existing demo and covered-workload commands. It
freezes sources/helpers and preserves failed cases; the independent collector
explicitly checks authorized source overrides without weakening the preset-only
reference collector. The launcher supports both worker types with the same
host PID/lease checks. Eight source-study regressions cover grouping/source collisions, collection
manifest binding and publication/snapshot safety. The runner and collector have
now been exercised by the independently qualified nine-case matrix.

After the approved reconciliation controls qualify:

```bash
./scripts/launch-source-copy-study docs/source-copy-physical-plan.json \
  --output runs/source-copy-physical-20261202
```

When the study completes, independently collect on one low-priority core:

```bash
source scripts/_env.sh
python3 flow/source_copy_collect.py docs/source-copy-physical-plan.json \
  runs/source-copy-physical-20261202 --output runs/source-copy-physical-collection-20261202
```

No circuit-specific physical repair is added. Native jobs remain sequential,
using two cores for these cases; eight is the authorized ceiling, not a request
to consume eight. Do not edit frozen helpers while a study is running.


The collector also requires and hashes the native `elaboration-instances.tsv`
inventory. Its cell count/histogram/Liberty area precede timing constraints and
APR; routed functional cells, dedicated loads and modeled power are recorded
separately. A read-only integration probe accepts an existing qualified native
baseline and rejects it when presented with a different source override. These
checks do not claim a new native simulation for any source variant.

Publish a completed, independently validated source collection:

```bash
python3 flow/source_copy_publish.py runs/source-copy-physical-collection-20261202 \
  --output published-results/source-copy-physical-2026-12-02
```

Profiles are keyed separately. Duplicate profiles and primary numbers on failed
rows are rejected rather than silently overwriting or publishing misleading CSVs.


Generate static presentation figures from the independently collected JSON:

```bash
./scripts/plot-source-copy published-results/source-copy-physical-2026-12-02/results.json \
  --output published-results/source-copy-physical-2026-12-02/figures
```

The area/power figure keeps every source profile separate. A second figure
compares the mapped area before constraints against routed area, separating
final dedicated loads. A third shows full qualification; missing/unqualified
metrics never become zero-height results. The plotting runtime requires the
existing scientific Python (NumPy/Matplotlib), not a new EDA execution.


## Independently qualified IIR result

The four IIR cases now independently qualify: all three presets plus direct-
field FlaxC. Relative to the matched FlaxC preset, direct fields reduce routed
area **12.08%** and modeled workload power **12.22%**, accounting for **84.86%**
of the previous IIR area gap to Balsa DR. The residual write-completion AND count
is 94 versus Balsa's 54: source overhead was removed, and a method difference
remains. See the [causal analysis](PHYSICAL-SOURCE-CONTROL-ANALYSIS.md) and
[progress evidence/figures](../published-results/source-copy-progress-2026-12-02/README.md).
The accumulator variants subsequently qualified as well; the final study
reports 6.42% area / 7.14% power reduction for unused-b removal and 15.10% /
15.73% for full field-copy removal versus the matched FlaxC preset.


## Completed evidence and next work

- Immutable study: `runs/source-copy-physical-20261202/status.json`, complete 9/9.
- Independent collection: `runs/source-copy-physical-collection-20261202`, 9/9.
- Final publication: `published-results/source-copy-physical-2026-12-02`.
- The initial 4/9 IIR snapshot is preserved separately; its pending accumulator
  rows were not failures and were not retroactively relabeled.
- Seven qualified DR profiles also have topology-checked completion joins and
  disjoint native area partitions. Reproduce without EDA:

  ```bash
  python3 flow/completion_cost_report.py runs/source-copy-physical-collection-20261202 \
    --output runs/new-source-cost-audit
  ```

- For the final component figure, add the cost evidence to the normal plotting
  command, using a fresh figure directory:

  ```bash
  ./scripts/plot-source-copy published-results/source-copy-physical-2026-12-02/results.json \
    --costs published-results/source-copy-physical-2026-12-02/cost-analysis/costs.json \
    --output runs/new-source-figures
  ```

Native source-study code/fixtures remain frozen for revalidation. No more batch
permission is needed for the already completed studies, but no additional native
sweep has been launched. Next investigate port-protocol normalization and safe
constant/template preservation before changing compiler methods; compare matched
arithmetic architectures separately. The detailed analysis distinguishes these
unresolved factors from the now-verified source-copy effects.


The recorded matrix is complete. On this machine, use independent collection
with a fresh output to revalidate; do not repeat native work merely to regenerate
reports. A fresh clone can run the matrix directly. On a populated checkout,
`--resume` revalidates/reuses existing stages; an intentionally fresh physical
experiment needs new run IDs in a new plan. The example single-design run ID
above is a placeholder, not an instruction to overwrite an existing run.

The final native area accounting and topology audit are read-only, support the
current single-procedure Breeze scope, and explicitly reject ambiguous graphs.
They do not change synthesis or APR settings or assert removable optimization
savings. Input protocol and conservative preservation remain research factors,
not missing correctness checks for these completed rows.

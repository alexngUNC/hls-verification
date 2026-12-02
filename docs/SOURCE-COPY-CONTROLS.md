# Source-copy controls — 2 December 2026

## New compiled evidence

The original FlaxC examples explicitly stored copies that the Balsa examples
accessed directly. Three named source variants now compile using the same
pinned compiler binary as fresh original-source baselines. No compiler was edited.

| Circuit / FlaxC profile | Register bits | Abstract primitives | Status |
|---|---:|---:|---|
| IIR preset | 41 | 629 | Compiled; original preset previously verified |
| IIR direct fields | 31 | 549 | Compiled only; new variant not simulated |
| Accumulator preset | 72 | 836 | Compiled; original preset previously verified |
| Accumulator remove unused b only | 64 | 775 | Compiled only; new variant not simulated |
| Accumulator direct fields | 54 | 695 | Compiled only; new variant not simulated |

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
- Tool startup remains blocked by AFS lookup delays; even the Xcelium version
  query timed out at ten seconds. No new native circuit run was launched.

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
     --run-id source-copy-iir8-direct-fields-20261202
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

# Write-completion cost across the corrected reference

This read-only audit uses the first six fully qualified original presets in the
December 1 corrected reference. It does not change or rerun a native design.
[Aggregate roles and hashes](../published-results/reference-v2-2026-12-01/and-roles.json)
and [role table](../published-results/reference-v2-2026-12-01/and-roles.csv).

## Observed component counts

| Circuit | Balsa DR: all AND2 / completion AND2 | FlaxC DR: all AND2 / completion AND2 | Completion AND area difference, FlaxC − Balsa (mm²) |
|---|---:|---:|---:|
| threshold8 | 197 / 50 | 250 / 60 | +0.00400 |
| iir8 | 217 / 54 | 399 / 114 | +0.02400 |
| accumulator8 | 291 / 100 | 549 / 168 | +0.02656 |
| count10b | 163 / 20 | 263 / 72 | +0.02080 |
| pingpong | 186 / 48 | 210 / 48 | +0.00000 |
| decision_tree8 | 316 / 56 | 301 / 98 | +0.01680 |

Completion counts include every AND2 drive strength in the final native
inventory, attributed through generated hierarchy/comments. No AND2 ownership
was unknown in these twelve audited netlists. This does not classify every
other cell family or prove all semantic roles through formal analysis.

## What this supports

- The [matched-counter trace](COUNTER-WRITE-COMPLETION.md) establishes an actual
  implementation difference: FlaxC builds stored-data completion comparisons
  per write site; Balsa shares a variable write interface. The observed pattern
  extends beyond that one counter.
- The original counter here differs from the matched self-update counter in that
  analysis. Its 20 Balsa completion ANDs must not be substituted for the matched
  experiment’s 40. Source storage and scheduling choices are still confounders.
- IIR and accumulator source field copies also add registers and writes. Their
  additional completion gates combine authored-source choices and compiler
  lowering; the [source audit](SOURCE-ARTIFACT-AUDIT.md) separates those facts.
- Decision tree demonstrates why this is only one cost component: FlaxC has
  more completion-comparison ANDs, yet its total routed area is 0.42304 mm²
  versus 1.35584 mm² for Balsa DR. Balsa’s computational/completion templates
  elsewhere dominate that particular total.
- Equal pingpong completion counts do not imply equal physical results. Other
  logic, indication structure, technology mapping, sizing and dedicated loads
  remain. No isolated optimization saving is claimed by subtracting this table.

## Next experiment

First finish the approved full-reference cohort and preserve failures. Then use
named source-normalized IIR/accumulator controls before considering compiler
changes. A completion-sharing change would need exclusive-write reasoning,
input selection and per-caller acknowledgements; it must preserve return-to-zero
and stall behavior and pass the full functional/physical pipeline. The teammate’s
checkout remains untouched.

## Reproduce

For each qualified dual-rail run listed in the reference evidence JSON, use:

```bash
python3 flow/and_gate_roles.py RUN_DIRECTORY --output runs/and-role-audit-new
```

This reads the generated `input/TOP.v` hierarchy and the native
`power/physical-inventory.tsv`. Keep detailed per-instance CSVs in ignored runs.
The published aggregate stores source, inventory and helper hashes. No EDA job
or PDK access is needed for this attribution.


## Decision tree: computational C3 templates dominate another cost location

The same generated-hierarchy/native-inventory audit finds **402 C3 instances**
in Balsa DR: 392 inside constant-comparison components and ten in variable/
concurrency completion. Forty-nine `DRAO21` blocks each generate eight C3
minterms. These are data evaluation terms, not 402 independent protocol joins.

Each three-input dual-rail function enumerates eight rail combinations with
state-holding C3 terms, then combines them with ordinary gates. For example,
`DRAO21` generates one C3 for `(a1,b1,c1)`, another for `(a1,b1,c0)`, and so on.
The pinned target maps a C3 to OR3 + AND3 + AOI21 feedback + INV. The shared
Genus policy preserves asynchronous gate structure while allowing resizing;
it cannot arbitrarily turn that state-holding network into ordinary combinational
logic. The FlaxC DR builder starts from an AIG-based network with different
indication/settling assumptions. The operation set and source branch conditions
match, but the generated computational structures do not.

[Native C3 cost and source/inventory hashes](../published-results/reference-v2-2026-12-01/tree-c3-cost.json):

- The 402 C3s account for 1,608 mapped functional gates occupying **0.47136 mm²**.
- Their hierarchy also owns 132 local tie cells, **0.01056 mm²**. Together that
  is **0.48192 mm²**; dedicated load cells are separately identified by the
  physical flow and are not included in this C3 figure.
- The complete qualified FlaxC tree occupies **0.42304 mm²**, compared with
  **1.35584 mm²** for Balsa DR. Thus this is a substantial traced Balsa cost
  location, rather than an unexplained post-route area difference.
- It is not a demonstrated saving available by deleting the C3s. Constant-aware
  template specialization would need a protocol/indication argument and fresh
  verification; asynchronous state and completion must survive the change.
- These counts still include technology mapping and allowed sizing. Their
  physical cost is not an intrinsic language constant or a measure of equivalent
  bending robustness. The source expressions and indication contracts require
  separate controls before comparing synthesis methods in isolation.


A source-control candidate for this specific tree is to express its power-of-two
thresholds as top-bit predicates (for example, byte `a < 64` equals its top two
bits being zero, and `c >= 224` equals its top three bits being seven). This could
separate front-end constant-comparison lowering from the rest of the flow. It is
an unrun experiment, not a proposed gate deletion: the all-input validity/
completion contract still has to be maintained. Do not assume a smaller Boolean
expression is interchangeable with a strongly indicating dual-rail template.


## Why ordinary Genus logic optimization is restricted

The pinned teammate flow already uses `set_db $leaf .preserve size_ok` in
`flaxc/flow/genus_flex_ic.tcl`, immediately after elaboration. Our shared flow
retains that policy for both backends. This was inherited to protect asynchronous
feedback/handshake topology; it was not added to make SDF tests pass. It allows
cell resizing but blocks merging, deletion and Boolean restructuring of mapped
leaf gates. It is nevertheless a physical-flow policy, not a language rule.

Consequently, front-end simplification before structural lowering matters.
The pinned FlaxC builder calls `buildAig()` and, in DR mode, maps an AIG AND to
an ordinary true-rail AND and false-rail OR. Balsa's comparator templates above
contain state-holding minterms. Applying unrestricted Genus optimization to both
would not establish a fair or correct replacement: their internal indication
requirements differ. A qualified constant-aware HLS/template transformation is
a more defensible control than simply removing preservation.


The FlaxC tree compiler statistics report **20 AIG AND nodes** across 13
expression sites, versus Balsa's 49 eight-minterm `DRAO21` blocks. AIG nodes
count expression evaluation only: they do not include every control, storage or
completion gate (the full FlaxC tree has 191 abstract `AL_AND2`s). Its 37 stored
register bits comprise the same 28 source bits (a/b/c/label) plus nine generated
selector bits. Thus its smaller routed implementation is not explained by fewer
source data registers. The published trace also binds the FlaxC statistics hash.
The two sources use the same branch predicates and parallel input acquisition;
this case is a stronger method/template comparison than IIR's unmatched copies,
while indication assumptions and physical mapping still differ.

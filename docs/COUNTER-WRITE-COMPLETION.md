# Matched counter: a traced write-completion method difference

This analysis uses the already-qualified **sequential self-update counter**,
explicit initial zero, corrected feedback/final loads, 45% and historical guides.
It is separate from the ongoing original-preset reference rollout. No RTL,
compiler, synthesis or APR job was changed or rerun for this read-only audit.

The [native AND-role table](../published-results/counter-loading-control-2026-12-01/and-role-accounting.csv)
accounts for every AND2 across both drive strengths. [Provenance](../published-results/counter-loading-control-2026-12-01/and-role-accounting.json).

## Confirmed mechanism

- Balsa's dual-rail `DRLATCH` generates write acknowledgement with AO22:
  `(in_0 & out_0) | (in_1 & out_1)`. The generated variable shares that stored-bit
  acknowledgement across its write interface; call/mux control routes accesses.
- FlaxC's pinned `build_netlist.cpp` `write(var,d)` adds each write to `r.wports`
  and emits `OR(AND(d.t,q), AND(d.f,qn))` per bit **for each invocation**, followed
  by a C-element tree. The native instance comments mark those gates `wc`.
- Thus both check that stored data matches the requested value. Their placement
  and sharing of completion logic differ; this is **not a correctness bug**.
- In this matched source example, native write-completion ANDs are **40 Balsa DR
  versus 72 FlaxC**. All use 400 µm² AND2_X2RL cells: 0.01600 versus 0.02880 mm².
- The 0.01280 mm² difference is an identified component cost. It is **not** a
  predicted net saving from changing FlaxC: shared completion requires input
  selection, per-caller ack qualification and a proof of exclusive writes.

Other roles account for the rest of the 53-AND family difference:

| Role | Balsa DR | FlaxC |
|---|---:|---:|
| Gated reads | 72 | 68 |
| Write completion | 40 | 72 |
| Operator/expression ANDs | 12 | 30 |
| Other control/output | 7 | 38 |
| C-element decomposition | 79 | 55 |
| **Total** | **210** | **263** |

These roles have different protocol boundaries. Balsa's state-holding arithmetic
minterms and FlaxC's DR AIG rails have different indication/settling assumptions;
the table does not establish delay-insensitivity equivalence. Technology
mapping, resets, sizing and load cells remain separate costs.

## Completion-tree arity is another explicit method choice

The six-bit Balsa command variable joins its six stored-bit acknowledgements with
**two C3 elements and one C2**. FlaxC `cTree()` uses a binary `c2(a,b)` tree, so
six inputs need **five C2** elements. This is visible in the generated variable
module and the pinned builder, before APR. It is separate from per-site sharing.

Higher-arity trees are an optimization candidate, not a demonstrated saving.
Reset behavior, indication assumptions, actual C3 versus C2 technology costs and
the future custom FlaxC C-element must be matched and verified. Do not exchange
completion trees solely from a gate-count estimate.

## Attribution correction

The initial role report inspected AND2_X2RL only and omitted six Balsa X1RL
cells: four `c_and` gates and two operator gates. That incorrectly suggested
135 ordinary / 75 C-element ANDs for the entire family. The correct split is
**131 / 79**. Total family counts, total area, full cell-type CSV, all functional
and physical results were already correct. They were not recomputed to change
the measured result; only ownership attribution changed.

The new helper groups **all `AND2_` types**, walks generated logical hierarchy,
uses explicit generated comments/primitive structures, and preserves an
`unattributed` bucket rather than guessing. Regressions cover mixed drive classes.

## Reproduce

From the repository root, against the retained qualified layouts:

```bash
python3 flow/and_gate_roles.py \
  runs/demos/count10b-self-load-rebuild-20261201/count10b/balsa-dual-rail \
  --output runs/balsa-counter-and-roles-new
python3 flow/and_gate_roles.py \
  runs/demos/count10b-self-load-rebuild-20261201/count10b/flaxc \
  --output runs/flaxc-counter-and-roles-new
```

These are read-only Python audits, no EDA or PDK access. Source and native
inventory hashes bind the output. Detailed per-instance CSVs stay in ignored
runs; only aggregate tables are curated. Do not edit the teammate's compiler
checkout. A future necessary sharing experiment belongs in an isolated compiler
branch and must pass the complete functional/physical pipeline before claiming
a physical improvement.

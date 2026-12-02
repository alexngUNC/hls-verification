# Source-controlled physical differences — 2 December 2026

The IIR controls now separate a source-description effect from remaining
compiler/template costs. The accumulator controls are still running. The
original presets and both compiler repositories are unchanged. All comparisons
below use the same corrected feedback/loading/placement policies, 50% density,
library views, oracle fixtures and covered nominal activity. Negative-delay
clamping is accepted; indication/settling assumptions still differ across flows.

## IIR: most of the original area gap was authored field copies

All four rows independently pass native physical/electrical and graph/load
checks, 4,737 expected transactions at each routed corner, and covered nominal
power with known load-input states. [Evidence and figures](../published-results/source-copy-progress-2026-12-02/README.md).

| Implementation | Before constraints: cells / mm² | Routed cells / mm² | Modeled µW |
|---|---:|---:|---:|
| Balsa bundled, preset | 246 / 0.12128 | 496 / 0.15928 | 88.07262 |
| Balsa DR, preset | 808 / 0.32408 | 1,443 / 0.40440 | 179.78143 |
| FlaxC DR, copied fields | 965 / 0.39560 | 1,608 / 0.47152 | 184.53887 |
| FlaxC DR, direct fields | 835 / 0.34504 | 1,402 / 0.41456 | 161.99618 |

- The only FlaxC source intervention removes the eight-bit sample and two-bit
  mode copies; it reads the stable received command directly. Nine-bit sum,
  state update, output ordering, interface and full fixture remain unchanged.
- Register bits fall 41→31; datapath AIG AND-node count stays 75. Ten fewer
  authored storage bits remove associated read/write/control hardware.
- Native mapped area falls **12.78% before timing constraints/APR**. Routed area
  falls **12.08%**, modeled workload power **12.22%**. This cannot be explained
  solely by a routing-script change: the source intervention already changes
  hardware before that stage, with the physical policies held fixed.
- FlaxC's area excess over Balsa DR falls **16.60%→2.51%**. Removing field copies
  accounts for **84.86% of that original area gap in this experiment**. This is
  not a statement that 85% of every FlaxC/Balsa difference is source overhead.
- FlaxC direct-field modeled power is **9.89% below Balsa DR**, despite remaining
  slightly larger in area. Area and power rankings need not agree.

### Hardware and loading account for the observed area change

- Routed area decreases by 0.05696 mm²: 0.04224 mm² from other active cells and
  0.01472 mm² from dedicated loads. Load counts fall 601→529. The same load rule
  is applied to both circuits; fewer required loads are a consequence of the
  changed hardware topology, not another load-policy repair.
- Before-constraint area decreases by 0.05056 mm². It cannot simply be added to
  the later load reduction: subsequent sizing and other physical changes also
  affect the final non-load area. The routed partition above is additive;
  comparisons between optimization stages are not an additive causal budget.
- The 22.54269 µW modeled-power reduction is almost entirely leakage: leakage
  drops 22.51100 µW, dynamic power 0.03169 µW. Dedicated-load leakage accounts
  for 3.08369 µW of that leakage decrease; other-cell leakage accounts for the
  remaining 19.42731 µW. Both models use the same 64-operation synthetic workload
  after warmup, not representative application or peak activity.

### A real method difference remains after removing copied fields

[Native AND-role accounting](../published-results/source-copy-progress-2026-12-02/and-role-evidence.json)
binds generated hierarchy/comments and native inventory hashes, across all AND2
drive strengths. It locates costs rather than predicting an optimization saving.

| AND2 role | Balsa DR | FlaxC copied fields | FlaxC direct fields |
|---|---:|---:|---:|
| Gated data reads | 84 | 104 | 84 |
| Stored-data write completion | 54 | 114 | 94 |

- Balsa shares write completion through each variable interface: request ten
  bits contributes 20 ANDs, state eight bits 16, half-sum nine bits 18.
- Direct FlaxC still builds completion per write site. State initialization
  contributes eight ANDs, clear eight, load 16 and update 16: 48 total for state,
  versus Balsa's shared 16. Command receipt contributes 20 and sum write 18.
- Four compiler-generated selector bits add eight completion ANDs. Thus the
  remaining difference of **40 AND gates in completion checks** comprises
  32 from state write-site handling and eight from selector storage. Removing copied-field writes
  explains the earlier 114→94 reduction, but does not remove this method choice.
- The extra 40 ANDs occupy 0.01600 mm² in these native inventories. That exceeds
  the net 0.01016 mm² total-area residual because other components offset costs.
  It is not an isolated saving available by deleting gates.
- Four generated selector bits remain beyond Balsa's 27 logical-variable bits
  (31 FlaxC versus 27 Balsa). Completion/storage templates, sizing and dedicated
  loads are also different. Do not assign the entire residual to those four bits.

### Implications and possible improvements

- Prefer direct stable command-field access in the examples. A compiler dead-
  store/copy-propagation optimization could make equivalent source choices
  automatic, but the measured preset overhead was not an inevitable language cost.
- Consider selective guard capture when a stability analysis proves the guard
  inputs are not changed during the branch. Selector storage is a conservative
  implementation choice, not a demonstrated correctness bug.
- Investigate sharing completion across provably exclusive writes, with input
  selection and per-caller acknowledgements. The per-site gates cannot simply
  be removed; return-to-zero, stall and initialization behavior must survive.
- Computational templates have different indication properties. Optimizing
  constant inputs or templates requires an asynchronous protocol argument;
  arbitrary Boolean optimization by the physical tool may be unsafe. Current
  template costs are not proved irreducible costs of either language.
- Bundled Balsa retains the existing conservative write-acknowledgement delay
  margin, another target-engineering cost. This experiment did not optimize it.

## Accumulator: in progress

- Original, no-unused-b and direct-field FlaxC sources compile to 72, 64 and 54
  register bits, respectively. All retain the same external 18-bit command and
  16-bit output contract. The direct form still has four generated selector bits
  and an eight-bit self-update snapshot.
- The nine-case batch includes matched new-policy Balsa bundled/DR and FlaxC
  presets before the two FlaxC variants. Full qualification is required before
  reporting source-effect area or power numbers. Compiled count reductions alone
  are not simulation passes or physical savings.

The six prior load-reconciliation controls all qualify separately. Their matched
qualified parents have identical areas and less than 0.003% modeled-power changes;
that robustness result must not be conflated with the source savings above.
No physical failures, original tables or unverified variants have been relabeled.

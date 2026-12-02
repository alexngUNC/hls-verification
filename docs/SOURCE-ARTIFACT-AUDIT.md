# Source-description differences that remain after flow repairs

The corrected reference preserves original presets to isolate a new **flow
configuration**. It does not make their source storage/scheduling choices
identical. These observations motivated the IIR/accumulator controls documented below,
which now independently qualify. Other proposed variants remain untested. No
original preset or compiler was edited; savings are claimed only for the
qualified source versions and fixed physical configurations.

## IIR: explicit field copies versus direct record access

- FlaxC source declares `cmd:u10`, `state:u8`, `sample:u8`, `mode:u2`, `sum:u9`:
  37 explicitly declared bits. It copies sample and mode from cmd every iteration.
- The current compiled FlaxC statistics report **41 register bits** and 42 AL_SRL
  instances: declared bits plus four generated selector bits (`_s0[0..3]`), and a separate startup
  control latch. Selector capture has a controller-stability purpose.
- Balsa reads fields directly from a 10-bit request record. Its compiled Breeze
  variables are request 10, state 8 and half-sum 9: **27 logical variable bits**.
- Thus ten copied field bits are an authored source difference; four selector
  bits are a generated-control difference (one four-bit captured selector). These counts do not by themselves
  predict physical area: mappings, controller gates, sizing and loading differ.
- The initial native gate counts are 965 FlaxC versus 808 Balsa DR before timing
  constraints/APR. The corrected routed areas are 0.47152 versus 0.40440 mm².
  **The original reference alone did not isolate this contribution; the qualified control below now does.**
- The qualified named source control below uses direct `u8(cmd)` / `u2(cmd >> 8)` access
  in FlaxC, retaining the same state-update schedule, signature and oracle.
  That source version subsequently passed the full pipeline; its results are below.

## Accumulator: an unnecessary copied field

- FlaxC copies `a`, `b` and `op` from the command. Its accumulator never reads b
  after assigning it. Balsa accesses request.a/op directly; its local a/b
  declarations are unused.
- Removing an unused write and inlining stable command fields are source-control
  candidates. Do not call all resulting hardware inevitable FlaxC overhead.
- The current FlaxC netlist actually retains eight AL_SRL instances labeled
  `reg b[0..7]`. Statistics report 72 register bits / 73 AL_SRLs including startup.
  Balsa's Breeze variables total 50 bits: request 18, state 8, answer 16 and an
  eight-bit self-update snapshot. FlaxC adds 18 copied field bits and four selector
  bits to that logical total. Both retain a self-update snapshot.
- This confirms an unused stored-field opportunity in this example. It does not
  isolate the area saving or prove that every unread declaration survives either
  compiler. The named source cleanups below now qualify; a general compiler dead-store/
  copy-propagation optimization remains a separate, unimplemented proposal.

## GCD and ALU: generic-template leftovers

- The FlaxC GCD source assigns op but never uses it, and initializes state to zero
  without ever reading it. The ALU also initializes an unused state variable.
- Similar generic-template declarations appear in Balsa descriptions. Inspect
  generated retention on both sides before claiming equal cost or unequal DCE.
- A normalized pair should retain only required source state/assignments, using
  named variants and unchanged contracts. Keep the original reference intact.

## Arithmetic architecture and width

- Cubic, quadratic and dot-product Balsa sources use explicit iterative helpers;
  FlaxC uses native multiplication expressions. Balsa is not inherently required
  to be bit serial. Matching sharing/scheduling is a separate control.
- The ALU's sum needs nine result bits and its ordered absolute difference needs
  eight, while the external output is sixteen bits. Existing source expressions
  use wider casts. Compare explicit tight arithmetic widths on both sides and
  inspect each compiler's constant/width pruning; do not assume either result.

## Interpretation

Some differences already exist before APR, but that places them in the combined
**source + compiler + technology-mapping** stage. It does not prove they are
inherent to a language. The earlier matched counter experiment demonstrates why
this distinction matters. Additional controls should preserve the completed reference/source-study
provenance and the teammate's compiler checkout.

## 2 December: named variants compiled, physical attribution pending

In the isolated `reconcile-final-loads` branch, fresh original-source compiles
and three named variants use the same compiler binary and full oracle fixtures:

| FlaxC control | Register bits, original → variant | Abstract primitives, original → variant |
|---|---:|---:|
| IIR direct command fields | 41 → 31 | 629 → 549 |
| Accumulator remove unread b write only | 72 → 64 | 836 → 775 |
| Accumulator direct command fields | 72 → 54 | 836 → 695 |

All corresponding datapath AIG AND-node counts remain unchanged (75 IIR / 72
accumulator). Generated netlists retain four `_s0` selector bits; the accumulator
retains its eight-bit self-update snapshot. Against existing Balsa logical counts
27 / 50, the normalized FlaxC counts 31 / 54 leave four selector bits each.
This isolates a logical-storage-count source effect, **not verified physical
area/power savings**. These were initially compiled-only results. All three source variants
now independently qualify as detailed below. All six preceding load-reconciliation controls also qualify. Original preset
verification does not verify a variant.

The user approved nine matched physical controls up to eight cores; plan one
native job at a time and two cores for these small cases. Both the six reconciliation controls and all nine source controls now
independently qualify; the original timeout remains preserved. Use matched new-policy preset
baselines, not old-policy parents, to isolate source effects. No compiler was edited.
[Protocol and compiled evidence on the experimental branch](https://github.com/alexngUNC/hls-verification/blob/reconcile-final-loads/docs/SOURCE-COPY-CONTROLS.md).


## Qualified IIR source effect

The matched new-policy IIR study independently qualifies all three preset flows
and direct-field FlaxC: 4,737 expected transactions at each routed corner, native
checks and covered nominal power. FlaxC preset → direct fields:

- Before-constraint native mapped area: 0.39560 → 0.34504 mm² (−12.78%).
- Routed active area: 0.47152 → 0.41456 mm² (−12.08%).
- Modeled power: 184.53887 → 161.99618 µW (−12.22%).
- Balsa DR matched baseline: 0.40440 mm² / 179.78143 µW.

This removes 84.86% of the prior FlaxC/Balsa DR area gap within this experiment.
It is a source-description effect under fixed compiler/mapping/physical policies,
not a claim about every circuit or an APR-only explanation. The remaining
completion comparisons use 94 FlaxC versus 54 Balsa AND gates; generated selector
storage and per-write-site versus shared-variable completion are traced method
choices. The entire residual area is not assigned to one component. Most modeled
power savings are leakage. [Analysis and hashes](https://github.com/alexngUNC/hls-verification/blob/reconcile-final-loads/docs/PHYSICAL-SOURCE-CONTROL-ANALYSIS.md).


## Qualified accumulator and final nine-case matrix

All nine source-copy controls independently qualify. The accumulator passes
1,153 expected transactions at each routed corner plus native and covered-power
checks. Removing unused b alone changes 0.66016→0.61776 mm² and
266.20128→247.20371 µW. Direct fields give 0.56048 mm² / 224.32360 µW:
15.10% area / 15.73% modeled-power reductions versus its matched FlaxC preset,
removing 56.66% of the previous area gap to Balsa DR (0.48424 mm²).

Native completion ANDs remain 132 FlaxC / 100 Balsa DR; completion joins 70/26.
Their different sharing/arity is generated before APR. Disjoint native cost
accounting closes the residual inventory budget, but interface roles, indication,
reset/mapping and preservation still affect the comparison. No universal ranking
or optimization saving is inferred from a gate-count difference.
[Final evidence and analysis](https://github.com/alexngUNC/hls-verification/blob/reconcile-final-loads/docs/PHYSICAL-SOURCE-CONTROL-ANALYSIS.md).
All five FlaxC structural inputs match the initial compiled records byte for
byte. No original preset or compiler was modified; no study job remains running.

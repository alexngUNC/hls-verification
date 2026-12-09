# Why the physical results differ

[Current nine-circuit table, investigation checkmarks and plots](../published-results/current-comparison-2026-12-02/README.md)
include the later qualified GCD cohort and selected copy-free FlaxC IIR/accumulator.
Original-source and additional multiplier results remain separate design points.

**We found real synthesis-method differences, substantial shared-flow artifacts,
and source-description differences. No single factor explains every circuit.**
The latest six loading controls and nine source controls all independently qualify.
Original reference results remain 28/33; historical failures are not relabeled.

## Concise synthesis-method differences

- **Sequencing and handshake cleanup — traced in IIR:** Balsa chooses overlapping
  outer sequencing using access analysis; FlaxC waits for each statement’s full
  handshake and separately stores the branch selector. All 64 saved activity
  operations show this ordering difference. A clear command takes 14.994 versus
  37.483 µs, with about 87% of the extra time present before branch activation.
  This is an observed interval attribution, not isolated optimization savings or
  proof for other circuits. [Waveform and compiler trace](IIR-RESPONSE-TIME-TRACE.md).
- **Write-completion sharing:** Balsa shares completion circuitry across writes
  to a variable; FlaxC generates it per write site. Multiple assignments can
  therefore cost more in the tested FlaxC implementation.
- **Completion-tree structure:** Balsa uses mixed two-/three-input joins;
  FlaxC uses binary C-element trees. This changes gate counts and area in our
  current cell mapping.
- **Branch-selection storage:** FlaxC captures branch decisions in explicit
  selector registers. After field-copy cleanup, the tested IIR and accumulator
  retain four more logical storage bits than their Balsa implementations.
- **Datapath construction:** FlaxC simplifies expression logic through AIGs;
  Balsa uses handshake-component implementations of operators. Constant handling,
  logic sharing and operator structure can differ; the overall physical effect
  is not isolated by this observation alone.
- **Input protocol:** Our Balsa interfaces request input data; FlaxC interfaces
  accept pushed data and acknowledge it. These different hardware responsibilities
  affect area. Testbench adapters equalize transactions, but the measured cores
  do not have identical native interfaces.

Two qualifications prevent attributing every difference to the synthesis method:

- **Source choices also mattered:** unnecessary field copies inflated our
  original FlaxC examples. Both compilers can retain explicit copies: a subsequent
  Balsa compilation probe also retained extra eight-bit and two-bit Breeze
  variables. That Balsa probe has not undergone physical measurement. Copy
  propagation followed by dead-code/dead-store elimination is an optimization
  opportunity, subject to value-stability and handshake/sequencing analysis.
- **Arithmetic architectures remain unmatched:** iterative versus expanded
  multiplication affects the original dot-product/calibration comparisons. This
  reflects our supplied implementations, not a requirement that Balsa be bit
  serial. An additional expanded Balsa dot now qualifies in bundled data;
  its dual-rail layout is rejected for shorts, so the architecture-matched DR/DR
  physical comparison remains incomplete.

The completion and selector differences are directly traced in generated
circuits. Their current measured costs are not guaranteed removable savings or
a universal ranking of the languages.

### Circuit evidence for each method difference

Tracing the cost of existing circuitry is distinct from changing one compiler
feature and measuring the resulting net savings.

| Difference | Demonstrating circuit | Evidence and limits |
|---|---|---|
| Sequencing / return to zero | IIR | Generated outer `TT` sequence overlaps cleanup in Balsa; FlaxC uses full-handshake sequencing plus selector storage. Saved waveforms confirm the difference in all 64 measured operations. [Event timing, phase budgets and code](IIR-RESPONSE-TIME-TRACE.md); no changed-compiler control or other-circuit extrapolation. |
| Write-completion sharing | IIR, accumulator, matched counter | IIR state writes use 48 completion ANDs in FlaxC versus 16 shared ANDs in Balsa DR. The extra 32 mapped ANDs occupy 0.01280 mm². Ownership is traced; sharing has not been implemented in FlaxC to measure net savings. |
| Completion-tree structure | Accumulator | Its 18-bit command completion uses 17 C2 elements in FlaxC versus nine mixed C2/C3 elements in Balsa, demonstrating arity without multiple write sites. Total completion-tree area is 0.08400 versus 0.02912 mm²; that total also includes sharing and selector differences. |
| Branch-selection storage | IIR, accumulator | FlaxC retains four additional selector bits, including eight completion ANDs. Extra hardware is traced; its complete physical cost has not been isolated, nor a version without it verified. |
| Datapath construction | Decision tree | Balsa DR's computational/completion C3 structures occupy 0.47136 mm²; the entire FlaxC circuit occupies 0.42304 mm². This locates substantial template cost. Different indication assumptions and preservation policies prevent calling it automatically removable overhead. |
| Input protocol | IIR, accumulator | Different native request/acknowledgement responsibilities are confirmed. Their isolated area/power impact has not been measured; a matched-interface control is still needed. |

The strongest controlled before/after evidence concerns source copies: removing
them reduced FlaxC IIR area 12.08% and accumulator area 15.10%, with both versions
independently verified. We can identify generated structures contributing
physical cost, but cannot claim that changing a synthesis method saves exactly
their current area: replacement control, routing and loading also matter.

Evidence: [source-control analysis](PHYSICAL-SOURCE-CONTROL-ANALYSIS.md),
[matched-counter trace](COUNTER-WRITE-COMPLETION.md), and
[cross-circuit method audit](COMPLETION-ACROSS-CIRCUITS.md).

## Strongest controlled results

| Factor | Confirmed result | Interpretation |
|---|---|---|
| Shared feedback scripts | Removing recreated automatic loop buffers reduces pingpong area 31.6% FlaxC / 16.9% Balsa DR and reverses their ordering. | A substantial physical-flow artifact affected earlier rankings. |
| Shared load insertion | Consolidating redundant loads changes pingpong area 0–4.5% and modeled power 3.6–26%. | Physical policy and state-dependent load leakage mattered. |
| Late load replacement | All six retained-load controls qualify, including both formerly shorted GCD DR cases. Four accepted parent pairs retain identical area/counts and differ in power by less than 0.003%. | A robustness improvement, not new PPA savings; exact initial placement equivalence and a unique faulty command are unproved. |
| Authored source copies | Controlled IIR cleanup saves 12.08% routed area / 12.22% modeled power; accumulator cleanup 15.10% / 15.73%. | Much of their original gap was how we wrote FlaxC, not an inevitable compiler/language cost or an APR change. |
| Generated completion | After cleanup, completion ANDs are 94/54 in IIR and 132/100 in accumulator (FlaxC/Balsa DR); joins are 48/15 and 70/26. | Per-write-site versus shared-variable completion, selector state and tree arity remain real implementation differences before APR. |
| Computational templates | Balsa DR decision-tree C3 gates occupy 0.47136 mm², versus 0.42304 mm² for the entire qualified FlaxC tree. | A substantial template cost is traced, but not proved irreducible; preservation, constant specialization and indication requirements matter. |
| Arithmetic architecture | Original dot/quad/cubic use Balsa iterative helpers versus FlaxC native multiply. New expanded bundled Balsa dot qualifies at 1.00712 mm² / 387.18163 µW, +20.56% area / +12.97% modeled power versus iterative bundled Balsa. Expanded DR fails final DRC. | Architecture changes have measured physical effects; the matched DR/DR comparison is still incomplete. Balsa is not inherently required to be bit serial. |

## Qualified source controls: what changed

| Circuit | FlaxC original → direct-field area mm² | Modeled µW | Previous area gap to Balsa DR removed | Remaining area excess |
|---|---:|---:|---:|---:|
| IIR | 0.47152 → 0.41456 | 184.53887 → 161.99618 | 84.86% | 2.51% |
| Accumulator | 0.66016 → 0.56048 | 266.20128 → 224.32360 | 56.66% | 15.74% |

The accumulator intermediate control removes only the unread b write: 6.42%
area / 7.14% modeled-power savings. Removing the additional eight-bit value and
two-bit mode copies removes the same 130 mapped cells / 0.05056 mm² before
constraints in both circuits. Datapath AIG AND-node counts remain unchanged.
This replicated effect precedes APR.

Direct FlaxC retains four generated selector bits beyond Balsa's logical storage
counts. In the accumulator, completion joins occupy 0.08400 versus 0.02912 mm²;
completion ANDs 0.05280 versus 0.04064 mm². A disjoint native inventory partition
accounts for both remaining area gaps. It locates costs rather than predicting
what a compiler optimization would save: data selection, acknowledgement routing,
loading, reset and sizing interact. The broad other-cell category is not fully
attributed semantically.

Cell counts do not determine area/power: IIR direct FlaxC has 1,402 cells versus
Balsa DR's 1,443 yet is slightly larger, while its modeled power is 9.89% lower.
Current power reductions are overwhelmingly leakage in this synthetic workload.

[Final nine-case table, provenance and figures](../published-results/source-copy-physical-2026-12-02/README.md) ·
[Detailed analysis and cost budget](PHYSICAL-SOURCE-CONTROL-ANALYSIS.md).

## What remains unresolved

- Native input roles differ: these Balsa designs request data; FlaxC accepts
  pushed data and acknowledges it. Simulation adapters normalize transactions,
  but are outside physical area. Normalize port roles or count equivalent
  bridges before claiming an isolated computational-core comparison.
- FlaxC AIG simplification and Balsa state-holding templates enter the physical
  tool at different levels. Conservative asynchronous preservation may retain
  optimizable constant structure. No relaxed preservation policy or safe
  constant-template specialization has been qualified.
- Completion sharing, selective guard capture and higher-arity trees are
  optimization candidates requiring protocol/stall/reset proofs and full replay.
  They are not demonstrated correctness bugs or guaranteed savings.
- Match multiplier architectures before attributing dot/quad/cubic gaps. The
  corrected dot triple qualifies at 0.83536 / 2.68208 / 1.29160 mm² (bundled /
  Balsa DR / FlaxC DR). The additional expanded bundled control trades logical
  variable bits 150→62 for more arithmetic/control area. Expanded DR passes
  structural simulation but fails physical DRC (three shorts; two already
  reported before final load rebuilding), with routed/power checks unperformed.
  [Five-row dot study](../published-results/dot-multiplier-architecture-2026-12-02/README.md).
- Original Balsa DR ALU/cubic router violations and FlaxC cubic dangling-wire
  warnings remain outside these controls. Their rejected rows have no primary
  area/power comparison values.
- A custom C-element for FlaxC is a separate technology intervention, requiring
  matching reset/RTL/Liberty/LEF and verification. It is not used in these results.

All reported physical rows use the declared finite three-corner tests and
negative-delay clamping assumption. Power is nominal Liberty/extracted-RC modeled
on covered synthetic activity, not silicon/peak power. Indication/settling, full
timing-model, analog and bending equivalence are not qualified. Do not present
these data as a universal language ranking.

Earlier evidence: [methodology audit](METHODOLOGY-AUDIT.md),
[matched counter completion](COUNTER-WRITE-COMPLETION.md),
[cross-circuit roles](COMPLETION-ACROSS-CIRCUITS.md),
[source audit](SOURCE-ARTIFACT-AUDIT.md),
[historical eleven-circuit analysis](REFERENCE-ANALYSIS.md).

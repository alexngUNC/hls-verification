# Source-description differences that remain after flow repairs

The corrected reference preserves original presets to isolate a new **flow
configuration**. It does not make their source storage/scheduling choices
identical. These source observations require controls before assigning all
remaining physical differences to an HLS method. No preset or compiler was edited
for this audit, and no area saving is claimed from an unrun source variant.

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
  **The contribution of the copied fields to that area gap is not isolated.**
- A useful next named source control is direct `u8(cmd)` / `u2(cmd >> 8)` access
  in FlaxC, retaining the same state-update schedule, signature and oracle.
  It must pass the full verification/physical pipeline before any saving is real.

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
  compiler. A named source cleanup or general dead-store/copy-propagation pass
  still needs independent validation.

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
this distinction matters. The remaining source controls should follow completion
of the current full-reference rollout, preserving the teammate's compiler checkout.

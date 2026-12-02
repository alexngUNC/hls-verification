# Dot-product multiplier architecture control

`unrolled-multiply.balsa` is an additional implementation; it does not replace
the iterative preset. Both accept four concurrent byte pairs on A/B and return
the exact dot product on the existing 20-bit output.

- **Iterative preset:** reuse shift/add arithmetic across eight runtime bit
  iterations per product, with multiplier-loop state and acknowledgements.
- **New expression function:** eight gated, constantly shifted partial products
  feed a left-associated chain of seven 16-bit additions. No runtime multiplier
  loop, partial-sum registers or product variable. The main loop calls
  `Multiply(a,b)` inside the accumulation expression.
- **FlaxC preset:** its native multiplication lowering constructs the same
  partial-product/addition-chain architecture at compilation time. Its AIG uses
  ripple-carry addition and Boolean simplification. Matching architecture does
  not force identical gates, adder templates, indication or handshake behavior.

Bit masks and constant shifts are expressed through records/casts, which become
wiring and AND operations rather than runtime shifts or multiplication. Source
functions are expression networks; calling them does not imply stored procedure
results. The extra helper definition is source code the Balsa programmer must
provide because runtime `*` is not synthesized by this compiler.

## Functional evidence

- Exhaustive Breeze multiplier test: **65,536 operand pairs PASS**. Its oracle
  builds expected products by repeated addition, independently of the partial
  products under test. Completion requires `BalsaSimulationStop called`.
- Full Breeze dot-product test: **816 frames PASS**, with independent numeric
  expected values and frame sequencing.
- Structural Xcelium: **816 frames PASS in each Balsa encoding**, including
  handshake/stability, unknown/illegal data and stall timeout checks. Waveforms
  are saved with the local run. This is not routed/SDF qualification.
- Generated hierarchy audit in both encodings: exactly **seven 16-bit adds,
  eight 8-bit AND operations, zero storage and zero loops inside Multiply**.
  Overall accumulation/frame-loop storage remains.

Zero storage here means zero explicit variable/register components in Multiply;
dual-rail operator templates can still contain state-holding C-elements.

The first exhaustive harness attempt used unsupported `true`/`false` names;
that compilation failure is retained under the initial local `breeze` directory.
The corrected harness uses bit literals and passes under `breeze-v2`. This was a
test-harness spelling error, not a design/compiler correction.

## Reproduce without physical tools

From the repository root, with the local tool configuration loaded:

```bash
source scripts/_env.sh
python3 designs/dot4_stream/variants/verify_breeze.py --output runs/new-dot-breeze
scripts/demo dot4_stream --flows balsa-bundled-data balsa-dual-rail \
  --through verify --cpus 1 --feedback-policy explicit-cuts \
  --placement-policy ungrouped --load-policy rebuild-final \
  --balsa-source designs/dot4_stream/variants/unrolled-multiply.balsa \
  --run-id new-dot-unrolled --waves
python3 designs/dot4_stream/variants/audit_architecture.py \
  runs/demos/new-dot-unrolled/dot4_stream/balsa-dual-rail \
  --output runs/new-dot-architecture.json
```

Use fresh output/run names; failures and earlier evidence must be preserved.
The actual first structural-only run used `reconcile-final`, which does not run
load insertion at that stage. The physical study deliberately uses the reference
`rebuild-final` policy to match the existing dot-product physical controls.

## Physical measurements

The two new physical controls were approved up to eight logical cores, and run
one job at a time at low priority on at most four, the existing runner limit.
See [study protocol](../../../docs/DOT-MULTIPLIER-ARCHITECTURE.md) for current
status, settings and comparison limits. The study is complete: expanded bundled
Balsa qualifies at **1.00712 mm² / 387.18163 µW**; expanded DR is rejected for
three routing shorts, so its physical metrics are withheld. Both encodings'
structural tests pass. [Five-row physical table and plots](../../../published-results/dot-multiplier-architecture-2026-12-02/README.md).
No HLS compiler or original preset was changed. No study job remains running.

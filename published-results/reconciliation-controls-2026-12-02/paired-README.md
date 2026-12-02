# Reconciliation controls

Qualified outcomes with matched semantic controls and final load multiset; identical initial placement/routing is not established; finite replay with clamping and modeled power

| Circuit | Flow | Candidate | Parent | Logical inputs / final loads match | Area mm² | Modeled µW |
|---|---|---|---|---|---:|---:|
| pingpong | balsa-bundled-data | QUALIFIED | PASS | True | 0.15832 | 107.72496 |
| pingpong | balsa-dual-rail | QUALIFIED | PASS | True | 0.28784 | 118.09686 |
| pingpong | flaxc | QUALIFIED | PASS | True | 0.27944 | 103.82042 |
| gcd8 | balsa-bundled-data | QUALIFIED | PASS | True | 0.43208 | 189.32053 |
| gcd8 | balsa-dual-rail | QUALIFIED | PHYSICAL_FAILED | True | 1.70008 | 729.02997 |
| gcd8 | flaxc | QUALIFIED | PHYSICAL_FAILED | True | 1.22008 | 488.75115 |

## Paired changes from qualified bulk-rebuild parents

| Circuit | Flow | Area change | Modeled power change | Active cell change |
|---|---|---:|---:|---:|
| pingpong | balsa-bundled-data | +0.0000% | +0.0025% | +0 |
| pingpong | balsa-dual-rail | +0.0000% | +0.0004% | +0 |
| pingpong | flaxc | +0.0000% | -0.0028% | +0 |
| gcd8 | balsa-bundled-data | +0.0000% | -0.0009% | +0 |

Deltas require qualified parent and candidate rows plus matching recorded controls. A previously rejected parent has no qualified physical metrics. Matching input graphs and desired cells does not prove identical starting placement or isolate a unique cause for a changed routing outcome. No native failure is waived.

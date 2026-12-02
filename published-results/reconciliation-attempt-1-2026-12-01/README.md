# Final-load reconciliation: first native attempt

This experimental cohort is separate from the immutable 28/33 corrected reference.
The first attempt completed all six configurations, with **three qualified and
three checker rejections**. Failed statuses and original exits remain unchanged.

| Circuit | Balsa bundled | Balsa dual rail | FlaxC DR |
|---|---|---|---|
| pingpong | Checker rejected | Qualified | Qualified |
| gcd8 | Checker rejected | Checker rejected | Qualified |

- Qualified means clean native electrical/DRC/connectivity, accepted graph receipt,
  full expected-output replay at typical/slow/fast routed corners with handshake
  checks/timeouts, and a covered 64-operation nominal power workload after warmup.
- Pingpong qualified replays check 288 transactions per corner; FlaxC GCD checks 369.
- All six saved native runs have clean geometry/connectivity and electrical limits.
  The [read-only diagnosis](net-label-diagnosis.json) confirms equivalent functional
  endpoint groups and correct load attachments. It is not a replacement for replay.
- Three runs stopped because the experimental checker compared literal net labels.
  Labels changed while typed pin/port connectivity stayed unchanged. Those runs
  have no qualified routed replay or power; their primary metrics remain absent.
- Both previously observed GCD dual-rail shorts are absent in these native reports.
  FlaxC GCD also passes the full pipeline. Balsa DR GCD still needs full qualification.
- [Independently collected first-attempt results](results.json) preserve the original
  outcomes. Machine-specific checkout prefixes were removed for publication;
  the ignored raw collection remains unchanged.

The generic checker correction compares exact typed endpoint partitions, allows
cosmetic net renaming, rejects actual merges/miswiring, and verifies each desired
load is attached to the correct functional net. Fresh runs will use schema 2;
these schema-1 attempts will not be relabeled as schema-2 passes.

This is a shared physical-flow/checker change, with no compiler, source,
library, delay-margin, density or target-specific net repair change. Matching
final loads does not prove identical starting placement or sole causality.
Negative-delay clamping remains the accepted comparison assumption; these are
modeled finite-test results, not full timing/analog/physical signoff.

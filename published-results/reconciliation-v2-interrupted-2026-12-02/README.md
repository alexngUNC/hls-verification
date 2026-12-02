# Schema-2 reconciliation — interrupted control study, 2 December

**One of six rows fully qualified; all three pingpong flows passed full native
physical checks and three-corner replay.** The remaining covered-power/GCD work
is incomplete. This is separate from both attempt 1 and the original 28/33 reference.

| Circuit | Flow | Native physical + full routed replay | Covered power | Overall |
|---|---|---|---|---|
| pingpong | Balsa bundled | PASS, 288 per corner | PASS | Qualified |
| pingpong | Balsa DR | PASS, 288 per corner | Timeout in OS helper | Incomplete |
| pingpong | FlaxC DR | PASS, 288 per corner | Not started | Incomplete |
| gcd8 | All three | Not started in this study | Not started | Incomplete |

- Bundled pingpong: 441 active cells, 172 dedicated loads, **0.15832 mm²**,
  **107.72496 µW** modeled power. Its matched qualified bulk parent has the same
  area/cell counts and 107.72226 µW: +0.00251%, not a meaningful saving claim.
- The previously blocked bundled graph now passes despite ten cosmetic net
  renamings. Exact typed endpoints and actual load destinations are checked.
- Balsa DR named power hit its 600-second watchdog (601.18 seconds, exit 124).
  OS-only probes/trace found slow AFS missing-file/library-path lookups before
  system-helper startup. No circuit/timing change or timeout extension was made.
- The queue was held before another EDA job could start, then stopped. The raw
  last state can still say RUNNING_WORKLOAD; host PID/lease checks establish
  that it is no longer running. This artifact records interruption separately.
- The raw independently collected five incomplete rows remain incomplete. The
  supplemental routed-check evidence does not promote them to qualified power.

[Collected results](results.json) · [Parent control comparison](comparison.json) ·
[Interruption and independently checked routed evidence](interruption.json) ·
[Root cause, limits and retry instructions](../../docs/NATIVE-STARTUP-STALL-2026-12-02.md).

The retry uses the same circuits/constraints/fixtures and existing physical run
IDs, with a fresh named activity/power output. Preserve the failed directory;
revalidate and reuse completed APR rather than repeating it. Wait for installation
responsiveness before launching; one low-priority EDA job, at most four cores.
Negative-delay clamping remains accepted; power is a library/RC model estimate,
not silicon measurement or signoff. Identical starting placement is unproved.

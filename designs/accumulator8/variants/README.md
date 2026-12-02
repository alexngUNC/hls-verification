# Named accumulator source-copy controls

Both variants now independently qualify: native electrical/geometry and graph/
load checks, 1,153 expected outputs at each routed corner, covered nominal power
and known load-input states.

- `no-unused-b.flx` removes only the private b write: 6.42% routed-area and 7.14%
  modeled-power reduction versus the matched FlaxC preset.
- `direct-fields.flx` removes all private field copies: 15.10% area and 15.73%
  modeled-power reduction versus that preset. The 18-bit command interface,
  16-bit output, selectors and self-update snapshot remain.

[Protocol](../../../docs/SOURCE-COPY-CONTROLS.md) ·
[Analysis](../../../docs/PHYSICAL-SOURCE-CONTROL-ANALYSIS.md) ·
[Final evidence](../../../published-results/source-copy-physical-2026-12-02/README.md).
Original sources and compiler are unchanged. Results use finite tests and
accepted SDF clamping, not formal or full timing-model signoff.

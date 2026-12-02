# Named IIR source-copy control

`direct-fields.flx` preserves the preset interface and intended state/output
schedule while reading stable received command fields directly. It now passes
all 4,737 expected transactions at each routed corner and the full native/covered-
power qualification. The matched source change reduces routed FlaxC area 12.08%
and modeled power 12.22%.

[Protocol and evidence](../../../docs/SOURCE-COPY-CONTROLS.md) ·
[Analysis](../../../docs/PHYSICAL-SOURCE-CONTROL-ANALYSIS.md).
The original preset and compiler are unchanged. These are finite tests with
accepted SDF clamping, not formal or full timing-model signoff.

# Modeled response times for the eight focused circuits

**Saved routed Xcelium simulations; no new simulation or APR jobs.** These are observed transaction response times, not individual annotated gate delays or a qualified hardware speed ranking.

[CSV: all corners and response ranges](results.csv) · [Evidence and hashes](results.json) · [Exact selected-cohort snapshot](comparison-input.json) · [Physical comparison](../current-comparison-2026-12-02/README.md) · [How verification works](../../docs/HOW-VERIFICATION-WORKS.md)

Each table entry is the **median time in microseconds (µs), from the bench starting an input transaction to the circuit announcing output-valid**, over that circuit's complete functional fixture. First transactions are included. Synthetic fixture composition and state history affect these medians.

The interval includes supplier and protocol waits, including the declared 1,750 ns supplier delay, but ends before that transaction's 100,000 ns output-hold wait. Do not subtract a single fixed wait to claim pure gate/computation delay: ports, requests and multiple input beats can overlap or repeat. The JSON also records full start-to-handshake-completion times; those include output hold and are a different metric.

**Source selection:** These response times match the current area/power selection, including copy-free FlaxC IIR/accumulator. [Original preset timing results](../response-times-original-presets-2026-12-08/README.md) remain archived separately. No simulations were rerun.

## Typical corner: median start-to-output-valid time

| Circuit | Frames per flow | Balsa bundled µs | Balsa DR µs | FlaxC DR µs |
|---|---:|---:|---:|---:|
| threshold8 | 1664 | 20.733 | 20.651 | 34.454 |
| iir8 | 4737 | 11.570 | 14.301 | 39.042 |
| accumulator8 | 1153 | 16.213 | 19.999 | 53.486 |
| count10b | 1181 | 16.412 | 19.079 | 30.719 |
| pingpong | 288 | 18.199 | 17.630 | 36.899 |
| decision_tree8 | 1984 | 23.715 | 33.730 | 53.408 |
| quadratic | 256 | 659.342 | 780.855 | 25.709 |
| dot4_stream | 816 | 2,588.558 | 3,263.917 | 333.618 |

## Slow corner: median start-to-output-valid time

| Circuit | Balsa bundled µs | Balsa DR µs | FlaxC DR µs |
|---|---:|---:|---:|
| threshold8 | 48.242 | 51.665 | 90.560 |
| iir8 | 25.679 | 35.182 | 102.157 |
| accumulator8 | 37.167 | 49.059 | 139.684 |
| count10b | 38.056 | 47.717 | 79.737 |
| pingpong | 41.981 | 43.795 | 96.905 |
| decision_tree8 | 54.126 | 83.614 | 139.336 |
| quadratic | 1,481.094 | 2,013.086 | 69.114 |
| dot4_stream | 5,844.928 | 8,278.214 | 881.703 |

## Fast corner: median start-to-output-valid time

| Circuit | Balsa bundled µs | Balsa DR µs | FlaxC DR µs |
|---|---:|---:|---:|
| threshold8 | 15.280 | 7.240 | 10.289 |
| iir8 | 10.064 | 5.515 | 11.894 |
| accumulator8 | 13.951 | 7.019 | 16.275 |
| count10b | 11.063 | 7.422 | 9.066 |
| pingpong | 14.499 | 6.102 | 10.717 |
| decision_tree8 | 14.054 | 11.089 | 15.572 |
| quadratic | 505.975 | 234.330 | 8.320 |
| dot4_stream | 2,031.018 | 959.839 | 98.829 |

## IIR internal timing follow-up

The [saved-waveform IIR trace](../../docs/IIR-RESPONSE-TIME-TRACE.md) measures internal events in 64 matched activity operations per implementation. It confirms overlapping outer sequencing in Balsa versus full-handshake sequencing plus selector storage in FlaxC. Its balanced-workload phase means are separate from the full-fixture medians above. No new simulations were run.

## Scope and interpretation

- These are the original eight completed circuit families. GCD is excluded by request scope, though its newer physical comparison qualifies.
- Source/policy selection matches comparison-input.json. Selected FlaxC profiles: iir8=direct-fields, accumulator8=direct-fields. Dot uses iterative Balsa versus native FlaxC multiplication. Expanded dot implementations are not substituted.
- All selected raw logs contain the full checked expected-output sequence and PASS marker. Saved configuration, netlist, SDF and replay-input hashes are checked. Typical/slow use the runner's MAXIMUM annotation selection; fast uses MINIMUM.
- Negative SDF delay clamping is accepted. Native interface direction, startup, indication assumptions, arithmetic architecture, routing, sizing and environment waits all influence these numbers. They do not establish intrinsic compiler speed, bending tolerance, physical clock frequency or worst-case hardware delay.
- The prior pingpong example quoted its first transaction. This table uses the median across all frames; those values need not be identical.
- A future isolated circuit-response study should define input acceptance and output validity consistently, separate environment overhead, and qualify timing assumptions. The deferred threshold/GCD/quadratic investigations remain paused.

## Reproduce without EDA

Run flow/response_times.py against the packaged comparison-input.json, supplying --artifact-root once per checkout that contains the original raw runs, and a fresh --output directory. The repository stores curated results/hashes; the raw logs and SDFs remain local in ignored runs. No licensed tools or PDK reads are invoked by this extractor.

# Prompt-receiver power control

This study preserves the published comparison and reuses its **27 saved layouts
(nine circuits × three flows)**. It does not resynthesize or reroute them.
FlaxC IIR and accumulator retain the selected copy-free implementations.

## What changes

- **Original:** the preserved power traces hold a valid output for 100 µs before
  acknowledging it. Transactions are not paced at a common rate.
- **Prompt:** an independent receiver acknowledges 20 ns after output-valid.
  Input sending and output receiving run concurrently. The supplier still waits
  1,750 ns and provides 2 ns of data setup; these controls do not change.
- **Prompt, common rate:** the same receiver, with a fixed start-to-start period
  shared by the three implementations **of each circuit**. Different circuits
  have different periods. This is an offered workload, not a clock or a claim
  about maximum hardware throughput.

The prompt/unpaced control distinguishes removing the output hold from adding
common-rate pacing. Static power is state-dependent: changing how long signals
stay valid versus idle can change its reported average as well as dynamic power.

## Acceptance and rate selection

1. Replay the complete existing functional fixture at the nominal routed SDF
   corner using the new receiver. Check every expected output, output stability,
   handshake timeouts, SDF coverage and available timing checks. Preserve any
   failure; a simulator exit code alone is insufficient.
2. Replay each circuit's exact previous ordered power workload, including the
   same state-setting warmup and 64 measured operations. Keep a prompt/unpaced
   trace for the first control.
3. For each circuit, take the slowest ready-to-repeat interval in all three full
   fixture replays, add 25%, then round up to a whole microsecond. Readiness
   includes return of all input requests, not just observation of output-valid.
4. Replay the power workload at that period. Fail on any overrun; verify every
   consecutive transaction start and an activity window of exactly 64 periods.
   Include the last idle interval so the final operation is not treated
   differently in the power average.
5. Restore each saved Innovus layout and estimate power from each verified VCD.
   Require full effective activity coverage, the unchanged physical inventory,
   and known input states for dedicated load-cell leakage attribution.

The new 20 ns receiver delay is an explicit testbench setting, **not an inferred
minimum safe hardware delay**. Negative annotated delays remain clamped to zero,
as accepted for this comparison. Results remain finite-workload library-model
estimates, not analog timing qualification or measured silicon power.

## Files and repeatability

- Driver: [power_receiver_study.py](../flow/power_receiver_study.py).
- Bench controls: `verify.py --receiver-hold-ns 20`, optionally
  `--transaction-period-ns N`; omitting them preserves the legacy behavior.
- Tests: [test_receiver_power.py](../tests/test_receiver_power.py).
- Raw local study: `runs/studies/receiver-power-20261209-v2/` (ignored by Git).
  Its manifest binds the selected comparison, saved layouts, original power
  certificates, activity vectors, warmups and producer scripts. `periods.json`
  records the selected rates; `results.json`/CSV are checkpointed after each
  power estimate.
- Successful full-fixture and prompt/unpaced calibration remains under the
  `receiver-20261209-v1` verification labels. Common-rate verification and both
  new power controls use the `receiver-20261209-v2` study labels. Original
  verification and power directories are retained.

After sourcing the local tool configuration, run:

```bash
python3 flow/power_receiver_study.py \
  --comparison published-results/current-comparison-2026-12-02/results.json \
  --artifact-root . --artifact-root ../hls-verification-flow-control \
  --qualified-runner-root ../hls-verification-flow-control \
  --output runs/studies/receiver-power-20261209-v2 \
  --label receiver-20261209-v2 --calibration-label receiver-20261209-v1 \
  --phase all
```

The extra runner root points to the existing reconciliation-aware qualification
reader used by the historical layouts; it is not the teammate's `async-hls`
repository. Native jobs run serially at low priority on one logical CPU. The
driver acquires the existing pipeline lock and checks for an active native job.
Phases `calibrate`, `fixed`, and `power` can be resumed separately. Existing
failed directories are never overwritten; investigate failures before creating
a new versioned study.

## Status

Implementation and bench-control tests pass. All 27 full nominal routed
fixtures passed with the prompt receiver (37,344 checked transactions).
All 27 common-rate workload replays also passed. The power batch is **paused at
the user's request**, with 24/54 estimates collected (four complete circuit
triplets). See [remaining TODOs and resume command](TODO-PROMPT-RECEIVER-POWER.md).
No EDA jobs remain running. The
published comparison and presentation figures still contain the original power
results until this study is qualified and reviewed.

## Preserved scheduling-check failure

The first v1 paced replay matched every expected output, but its study checker
rejected the activity window: rounding relative delays at each transaction
accumulated 0.014 ns across the 64 measured periods. This is a testbench
scheduling issue, not a circuit failure. Version 2 anchors every deadline to an
absolute transaction epoch; its checker still requires all starts and the full
window to match the requested schedule within 0.002 ns of printed timestamps.
The v1 replay and manifest remain available. Successful unpaced calibration
does not use the changed deadline expression and is reused with its original
hash-bound evidence.

# TODO: finish prompt-receiver/common-rate power comparison

**Paused at the user’s request on 9 December 2026. No EDA jobs remain running.**

## Completed

- Reused the 27 layouts selected in the current comparison; no synthesis or APR was rerun.
- All 27 full nominal routed fixtures passed with the 20 ns concurrent receiver: **37,344 checked transactions**.
- All 27 original ordered power workloads passed with that receiver, both unpaced and at a common rate within each circuit triplet. Each workload retains its original warmup and 64 measured operations.
- **24 of 54 native power controls are complete and collected**: threshold, IIR, accumulator and counter, all three flows, prompt/unpaced and prompt/common-rate.
- Completed controls passed effective net-activity coverage, unchanged physical inventory and known load-input state checks. The already-running counter FlaxC fixed query was allowed to finish after the coordinator was stopped; only read-only attribution/collection followed.
- Original power results, VCDs, layouts and presentation figures are preserved. New main charts have not been substituted.

## Completed common-rate totals

Values are **original → prompt/common-rate modeled power in µW**. This is a partial control study, not the complete nine-circuit conclusion.

| Circuit | Shared period (µs) | Balsa bundled | Balsa DR | FlaxC DR |
|---|---:|---:|---:|---:|
| threshold8 | 51 | 72.654 → 75.512 | 165.560 → 164.457 | 118.019 → 119.186 |
| iir8 | 76 | 88.073 → 88.675 | 179.781 → 180.571 | 161.996 → 162.250 |
| accumulator8 | 90 | 128.505 → 129.200 | 216.453 → 217.915 | 224.324 → 224.683 |
| count10b | 81 | 51.721 → 52.423 | 95.508 → 95.666 | 117.852 → 117.845 |

## Remaining TODOs

- [ ] Resume the remaining **30 power queries**: pingpong, decision tree, quadratic, dot product and GCD, each in all three flows under both new workload controls.
- [ ] Require the existing native power and load-state checks for every new result. Preserve failures rather than overwriting their directories.
- [ ] Publish the completed before/after CSV, total/static/dynamic power, energy per operation, runtime breakdown and plots using `flow/publish_receiver_power.py`.
- [ ] Analyze ranking changes and receiver/pacing sensitivity. Keep partial observations separate from conclusions covering all nine circuits.
- [ ] Link the new report from the main results index. Retain the original comparison separately. Review presentation changes with the user before replacing slide data.

## Resume command

Run from the verification repository after checking server load and that the native-job lease is clear. The driver runs serially at low priority and revalidates cached results. Existing simulations and completed power queries are reused.

```bash
source scripts/_env.sh
python3 flow/power_receiver_study.py \
  --comparison published-results/current-comparison-2026-12-02/results.json \
  --artifact-root . --artifact-root ../hls-verification-flow-control \
  --qualified-runner-root ../hls-verification-flow-control \
  --output runs/studies/receiver-power-20261209-v2 \
  --label receiver-20261209-v2 --calibration-label receiver-20261209-v1 \
  --phase power
```

The raw checkpoint is `runs/studies/receiver-power-20261209-v2/`: `manifest.json`, `periods.json`, `results.json`, `results.csv`, and `PAUSED.json`. The pause marker is informational; remove/update it when work is explicitly resumed. Raw machine-specific artifacts remain ignored by Git.

After all 54 controls are collected, publish with a Python installation containing matplotlib/numpy:

```bash
python3 flow/publish_receiver_power.py \
  runs/studies/receiver-power-20261209-v2 \
  --output published-results/receiver-power-2026-12-09
```

## Presentation suggestions at this checkpoint

- **Static current dominates in this FlexIC library.** Resistive-load cells draw current in certain stable states even without switching. Completed controls remain strongly static-dominated; do not generalize their exact percentages to the five unfinished circuits.
- **Bundled data generally needs fewer data wires and less completion hardware**, which helps explain its lower modeled power in most original comparison cases.
- **Dual-rail power differences reflect operator/control structure and mapped cell types.** Cell count and area help explain the trend, while state-dependent currents prevent exact proportionality to area.
- Put the model description in a footnote: nominal Liberty plus routed RC, simulated activity, accepted negative-delay clamping; not measured silicon power.
- The original nine-circuit workload has FlaxC below Balsa DR in 7/9 cases and bundled data lowest in 8/9. Those are original-workload results until the new study is complete.

[Study design and scheduling correction](PROMPT-RECEIVER-POWER-STUDY.md) · [Preserved original comparison](../published-results/current-comparison-2026-12-02/README.md)

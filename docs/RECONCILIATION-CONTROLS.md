# Controlled final-load reconciliation

**6/6 controls independently qualified on 2 December.**
[Results, paired control audit and figures](../published-results/reconciliation-controls-2026-12-02/README.md).

- Pingpong all three flows: 288 full transactions at each routed corner.
- GCD all three flows: 369 full transactions at each routed corner.
- Every row passes native electrical/DRC/connectivity, graph/load proof, real
  cut-input SDF arc checks, covered nominal workload and known-load-state power.
- Both previous GCD DR shorts are absent. Exact final load requirements remain
  unchanged. Matched qualified parents have identical area/cell counts and
  less than 0.003% power changes. This is a robustness improvement, not PPA gain.
- No HLS compiler, source, density, library, delay margin or target-net ECO changed.
  Identical starting layout and sole causal native command remain unproved.
- Original checker failures and later AFS timeout remain preserved. A real
  bounded retry succeeded without an environment workaround; short standalone
  probes alone were insufficient to decide whether the actual workload could run.
- Default load policy and original 28/33 reference remain unchanged. ALU/cubic
  rejections are outside this six-case study.

The [approved nine-case source study](SOURCE-COPY-CONTROLS.md) is running next,
serially on two cores. [Current checkpoint](RECONCILIATION-WIP.md).

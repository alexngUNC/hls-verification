# HLS verification demos

**Current physical results (copy-free FlaxC IIR/accumulator):** [nine complete three-flow comparisons](published-results/current-comparison-2026-12-02/README.md),
including the newer qualified GCD runs, with area/power/cell counts and a
checkmarked investigation column. [Current area plot](published-results/current-comparison-2026-12-02/figures/01_active_area.png) ·
[Qualification and investigation table](published-results/current-comparison-2026-12-02/figures/03_qualification_status.png).
Extra source/multiplier variants and incomplete circuit triples are listed separately.
[IIR saved-waveform response trace](docs/IIR-RESPONSE-TIME-TRACE.md) identifies receive, branch-selection and handshake-reset intervals in the selected dual-rail implementations.
[Prompt-receiver power study — paused TODO and partial results](docs/TODO-PROMPT-RECEIVER-POWER.md) preserves the original power comparison and records how to finish the common-rate controls.
Investigation reports, figures and named sources are included with relative links
for local browsing; see [research snapshot/execution scope](docs/RESEARCH-REPORT-SNAPSHOT.md).

Run the same circuit contracts through **Balsa bundled-data**, **Balsa dual-rail**
and **FlaxC dual-rail**, with self-checking Cadence Xcelium simulation. An optional
FlexIC physical flow adds Genus synthesis, Innovus APR, three-corner routed
simulation, checked switching activity, and modeled area/power comparisons.

Start with **count10b** for a small arithmetic/state demo, or **pingpong** for two
communicating modules. Eleven presets are included. Compiler sources are pinned
Git submodules; installed tools, PDKs, local configuration and generated results
are excluded from Git.

New to the flow? [How verification works](docs/HOW-VERIFICATION-WORKS.md)
explains the golden results, testbench handshakes, Balsa/FlaxC differences,
structural versus routed testing, and the limits of a PASS.
The [eight-circuit response-time tables](published-results/response-times-2026-12-08/README.md)
summarize saved routed timing observations, with explicit environment/model limits.
Presenting the charts? [Two-minute explanation and detailed speaker notes](docs/PRESENTING-AREA-POWER-RESPONSE.md)
connect the encoding, compiler methods and arithmetic architectures to the results.

## Quick start

You need Linux, Python 3.11+, Git, licensed Xcelium, and either installed matching
compilers or the compiler build prerequisites. async-hls currently requires
upstream repository access and GitHub SSH authentication. A Cadence/PDK install
is not bundled and this is not a hosted, license-free simulator.

```bash
git clone --recurse-submodules git@github.com:alexngUNC/hls-verification.git
cd hls-verification
cp configs/example.env configs/local.env
# Edit configs/local.env or load your site's modules/tool paths in this shell.

./scripts/setup                         # local builds, one core/job, no sudo
./scripts/doctor --design count10b      # paths, pins, inputs and independent oracle
./scripts/demo count10b --flows all --through verify --waves
```

Setup needs CMake/C++17 for FlaxC and a C/C++ toolchain, make, patch, pkg-config,
GTK 2 development headers, GMP and Guile for Balsa. If matching compilers are
already installed, configure BALSAHOME/FLAXC and skip setup.
See [setup and site configuration](docs/SETUP.md), including example module names.
Tool discovery does not prove license availability; successful simulation does.

Terminal output uses green PASS, red FAIL and clearly labeled stages. Colors
are automatic for interactive terminals; redirected output and saved reports stay
plain. Use `--color always`, `--color never`, or set `NO_COLOR` to disable
automatic color.

The command prints its results directory. Open `SUMMARY.md` or `index.html` there.
The summary distinguishes structural PASS, physical checks, routed replays, and
modeled power; **NOT RUN is never a pass**. Raw logs and hash-bound certificates
remain alongside each run. Failures return nonzero and preserve their evidence.

```bash
./scripts/demo --list
./scripts/demo pingpong --flows all --through verify --waves
./scripts/demo count10b --flows flaxc --through verify
```

The terminal, SUMMARY.md, index.html and summary.json include wall-clock timing
for generation, structural simulation, synthesis, APR, each routed corner,
activity capture and power, as applicable. Flow totals and the total invocation
are measured separately, including orchestration overhead.

A reused stage is labeled **REUSED**: its current time is lookup/validation,
while an available earlier tool runtime is shown in a separate column. Earlier
times are not added to the current total. Unknown historical times stay blank.
Each resume creates an invocation record under `invocations/`; older timing
history is preserved. These are tool wall times, not CPU time or circuit delay.

[Waveform guide](docs/WAVEFORMS.md): actual first-transaction timestamps are
written into each summary. Output request/valid, acknowledgement and data are
available in the captured VCD. Transaction parity does not mean identical
rail-level waveforms or identical handshake direction across flows.

## Optional physical comparison

Configure licensed Genus/Innovus plus local G3SC_T5_v1.0.1 PDK and stream-map
paths. Then run:

```bash
./scripts/doctor --design count10b --through power
./scripts/demo count10b --flows all --through power --cpus 3
```

Jobs run **sequentially**, with low priority and one logical core by default;
`--cpus` is bounded to 1–4. A per-user lock prevents overlapping native jobs
across clones using this packaged runner. Respect other jobs on shared servers.
No large parallel compiler builds are launched.

Optional plots (requires the packages in requirements-plots.txt):

```bash
./scripts/plot runs/demos/YOUR-RUN-ID/reports
```

The default physical timing policy is **clamped**, matching our comparison:
known negative SDF delays may be clamped by Xcelium. This assumption is reported
and does not qualify the timing model, analog behavior, bending tolerance or
Calibre signoff. `--timing-model strict` retains negative-delay rejection.
Real connected loading, slew, capacitance, geometry and unknown classifications
are still checked. `--through apr` stops before routed simulation and power.
See [verification and metric meanings](docs/VALIDATION.md).

An opt-in synthesis candidate replaces automatic timing-loop buffers with
explicit analysis cuts at their surviving sink pins:

```bash
./scripts/demo pingpong --flows all --through power --cpus 2 \
  --feedback-policy explicit-cuts --run-id pingpong-explicit-cuts
```

The default `legacy` policy preserves the reference flow. Policies are recorded
in reports and frozen into the run configuration; changing policy requires a
fresh run. Explicit cuts do not remove functional feedback, and do not qualify
asynchronous timing assumptions. See the [candidate qualification record](docs/FEEDBACK-CUTS-QUALIFICATION.md)
for the tested circuits, limitations and comparison results.

## Presets and adding designs

`designs/<name>/` contains both language sources, deterministic expected vectors,
and a manifest with widths, ports, oracle and state/frame semantics.
[Adding a design](docs/ADDING-DESIGNS.md) explains the supported contract and how
to register an independent expected-result function. Arbitrary HDL is not
self-checking simply because it compiles.

Current presets: count10b, pingpong, alu8, gcd8, accumulator8, quadratic, cubic,
threshold8, iir8, decision_tree8 and dot4_stream.

See the [fresh-clone test record](docs/TESTED.md) for the exact checks performed.

## Reference results and reproducibility

The [November 27 reference study](published-results/README.md) records eleven
circuits / 33 implementations. Its tables/plots are a historical reference,
**not results from your new clone**. [Per-circuit analysis](docs/REFERENCE-ANALYSIS.md)
explains architecture, cells, loading, storage and flow overhead, plus potential
FlaxC improvements. Power/energy are model estimates. Multiplier architectures
differ in several presets; this is not an intrinsic language-efficiency ranking.
For a short overview, see [why the physical results differ](docs/PHYSICAL-DIFFERENCES-SUMMARY.md).
The [feedback-buffer investigation](docs/FEEDBACK-BUFFER-INVESTIGATION.md)
tracks the follow-up on synthesis overhead separately from the reference results.
The [December 1 controlled study](published-results/methodology-2026-12-01/README.md)
adds ten accepted cases separating flow artifacts, counter source profiles and
FlaxC DR/DIMS indication methods, with reproduction commands and plots.
The [investigation checkpoint](docs/INVESTIGATION-CHECKPOINT.md) records unresolved
assumptions and the next controlled experiments for a future agent.

Fresh runs live under ignored `runs/demos/<id>/`. Choose `--run-id my-demo` for
a memorable name; `--resume` reuses a compatible existing run with the same ID.
Changed inputs/configurations require a fresh run. Saved failed native attempts
are never overwritten; see the troubleshooting guide for separately named retries.

```bash
python3 -m unittest discover -s tests -v
python3 -m unittest discover -s flow/common/tests -v
```

These unit tests need no Cadence license or PDK. They are separate from actual
functional/physical verification. See [dependency provenance](THIRD_PARTY.md).

The [placement-guide control](published-results/placement-control-2026-12-01/README.md)
is a paired follow-up: all three pingpong flows pass without hierarchy guides,
with unchanged dual-rail area and less than 1% bundled area change.

The [final-loading control](published-results/loading-control-2026-12-01/README.md)
passes all three pingpong flows and traces a large modeled-power artifact to
staged dummy loads. It includes waveform-based leakage attribution and a
concrete equal-area, lower-leakage replacement example.

The [counter loading control](published-results/counter-loading-control-2026-12-01/README.md)
also passes all three flows. A separate [balanced counter workload](published-results/counter-balanced-workload-2026-12-01/README.md)
fixes the discovered load-only activity prefix and reuses the same layouts via
`scripts/power-workload`, without rerunning APR or overwriting earlier estimates.


The [full corrected-reference rollout](docs/REFERENCE-V2-ROLLOUT.md) runs all
11 presets across three flows sequentially, with explicit covered activity,
corrected feedback/loading and independent final collection. The approved plan
is `docs/reference-v2-plan.json`. The [frozen corrected-reference snapshot](published-results/reference-v2-2026-12-01/README.md)
contains its completed 28/33 selection, tables, plots and evidence. Use the
[consolidated current comparison](published-results/current-comparison-2026-12-02/README.md)
for later qualified GCD and other explicitly selected follow-ups. Live run details remain in ignored runs.


[Current investigation checkpoint](docs/INVESTIGATION-CHECKPOINT.md) records
the completed 28/33 corrected reference, five preserved physical rejections, and
the completed follow-up controls, rejected expanded-DR dot layout and next steps.

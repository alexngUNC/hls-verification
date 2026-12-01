# Local setup

## Clone and authenticate

The parent repository uses your normal GitHub access. async-hls is an
access-controlled upstream submodule: collaborators also need read access there.
Balsa uses its compatibility fork. Git records exact commits, not a moving main.

```bash
git submodule update --init --recursive
git submodule status
```

For an SSH push/clone, GitHub SSH authentication is sufficient. Creating a new
GitHub repository through `gh` additionally needs `gh auth login`; these are
separate authentication mechanisms.

## Tool configuration

Copy configs/example.env to configs/local.env and edit it. The local file is
ignored. It is sourced as trusted shell configuration, so it may load site
modules and export tool/PDK paths. Alternatively, configure the invoking shell.
No machine paths are embedded in the source repository.

Example module names from the original server are in
configs/server-modules.example.sh. They are examples, not assumptions about a
new host. Do not run Ubuntu package commands blindly on RHEL or install anything
with sudo through these scripts.

Structural verification requires xrun plus Balsa/FlaxC. Physical stages also need
genus, innovus, FLX_PDK and FLX_STREAM_MAP. The PDK layout currently expected is:

- std_cells/G3SC_T5_v1.0.1/{liberty,lef,verilog}/
- routing_kit/4lm_vhvh-w1p4_v1.0.1/{qrcTechFile,techlef}/

The flow checks three PVT library views and the same supplied RC kit. Another
technology requires a deliberate mapping/constraint/audit adaptation, not just
changing an environment variable.

## Build compilers locally

```bash
./scripts/setup --compiler all
# Or choose --compiler balsa / --compiler flaxc.
```

All build artifacts and installed Balsa tools go under build/. Each compiler
build uses one job on one logical core at low priority. Balsa is built from an
archive of the pinned submodule so configure/make do not dirty its checkout.
FlaxC uses an out-of-source CMake build. Logs/receipts are in build/.

Prerequisites must already be installed or supplied in a local dependency
prefix. CMake/C++17 are needed for FlaxC. Balsa needs a C/C++ compiler, make, patch,
pkg-config, GTK 2 development headers, GMP and Guile. Balsa's configure currently
requires GTK 2 even for CLI use. PKG_CONFIG_PATH may point at private GTK headers
and libraries. Compiler setup never installs system packages or invokes sudo.
Balsa uses GNU C17 flags by default to handle its older C source.

The Balsa build also applies the hash-pinned patch in patches/balsa-guile-while.patch.
It renames a private Scheme helper from while to balsa-while to avoid Guile's
syntax binding. This is the same compatibility fix used by the older tested
installation; it changes no circuit algorithm or handshake methodology. It is
applied to the ignored build copy, not the submodule, and recorded in its receipt.
If the source pin or patch set changes, setup rejects a stale build copy rather
than silently claiming a different compiler version.

Espresso is optional in the existing Balsa wrapper, which falls back to cat.
Its absence is recorded in generated run configuration; do not claim that this
configuration establishes fully optimized Balsa results.

To use an existing installation, set BALSAHOME (the installation prefix) and
FLAXC (the compiler executable). The checked-out source pins are checked, but an
arbitrary externally supplied binary is your configured dependency; a source pin
alone does not prove how that binary was built. Prefer the supplied setup recipe.

## Run and resume

```bash
./scripts/doctor --design count10b
./scripts/demo count10b --flows all --through verify --waves --run-id counter-demo
./scripts/demo count10b --flows all --through verify --waves --run-id counter-demo --resume
```

Resume is for matching, successful or interrupted stages with valid certificates.
A cached run without waveforms cannot gain them by replaying with --waves; use
a fresh run ID. A failed native log is immutable and intentionally blocks reuse.
Fix the root cause, prepare a separately named profile with flow/retry_routing.py
when applicable, and retain failure history. The simple demo runner does not
silently repair or replace failed targets.

## Shared-server resource policy

Default native/simulation affinity is one logical core, with nice +15. The public
runner permits at most four native cores, one physical job at a time. Compiler
builds always use one. Cross-clone lock/lease files default to a per-user temp
directory; HLS_LOCK_DIR can select a shared location. Do not remove a live lease
or bypass the lock. Independent native timeouts bound orphaned jobs.

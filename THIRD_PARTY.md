# Dependency provenance

Compiler sources are Git submodules pinned by the parent commit and mirrored in
toolchains.lock.json:

- Balsa: alexngUNC/balsa, compatibility commit 6474291. Upstream notices and
  COPYING remain in that repository. The explicit hash-pinned Guile helper-name
  compatibility patch in patches/ is applied only to the local build copy.
- async-hls/FlaxC: andrewaja/async-hls, commit 1cb63e5. Access to the upstream
  repository is required. Its compiler/CMake sources match the tested local
  55c6beb branch; that branch changed only physical-flow collateral.

The maintained flow/ scripts originated from the lab's Balsa/FlaxC integration
and async-hls physical-flow work, with shared reset/loading/audit/verification
fixes retained. Compiler repositories are not modified by this demo.

The preset sources and self-checking fixtures are those used in the comparison;
count10b derives from the Balsa tutorial example. Upstream source notices are
preserved where present. Dependency licensing is defined by the respective
upstream repositories.

Cadence executables, license configuration, FlexIC PDK libraries/models, GDS/LEF,
raw physical netlists and extracted collateral are not distributed. Configure
local installations separately. Published aggregate tables/plots are reference
results; raw machine-local certificates remain in the original workspace.

# Native power startup interruption — 2 December 2026

## What completed

- The schema-2 rerun completed native physical checks and all three full timed
  pingpong replays for **all three flows**, checking 288 transactions per corner.
- Bundled pingpong also completed its explicitly covered power workload.
- Balsa DR pingpong's covered-power invocation timed out after 601.18 seconds
  (600-second independent watchdog, exit 124). The previous first-attempt power
  invocation took about 51 seconds. No numerical power result is accepted for
  this failed invocation.
- FlaxC pingpong's new covered-power invocation and all new GCD runs had not
  started. The original first-attempt results remain separate and unchanged.

## Observed cause and limits

- The active Innovus process was waiting on its decompression launcher, whose
  platform-identification path called the system OS-identification script and
  `sed`. Innovus consumed CPU while that subprocess chain made slow progress.
- A one-core, bounded OS-only probe returned the distribution name in 0.222 s
  with system libraries, but timed out at five seconds with the inherited
  native library search path. Probe commands were time bounded; the later trace probes explicitly killed
  their process groups. No new EDA job was started by these diagnostics.
- A separate three-second loader trace showed long missing-file lookups under
  the Cadence installation's library/hardware-capability directories, including
  roughly 1.2-second gaps between operations. It stalled before loading `sed`.
- The installation resolves onto AFS (`findmnt`); a later module-initialization
  subprocess was also observed waiting in `afs_linux_sleep`. This establishes
  a tool-startup/filesystem-lookup delay for these probes.
  **It does not establish an incompatible library, a circuit bug, or a required
  change to Balsa/FlaxC synthesis.** No timing-model setting was changed.
- Concurrent system load rose above 180, with many other simulation processes.
  The host has 256 logical cores and ample available memory. Load alone does
  not prove CPU exhaustion; the observations do not prove which activity caused
  the slow lookups. No other user's job was modified.

## Safe handling

- Held only our study driver before another job could launch; let the existing
  one-core measurement reach its own watchdog timeout; then stopped our driver.
- Kept its failed execution receipt and logs. The study's last raw status can
  still say `RUNNING_WORKLOAD`: the driver was stopped before it could consume
  the child's failure. This is recorded state, not evidence of a live job.
  Consult host PID/start identity and the shared native lease.
- No timeout extension, installed-tool edit, target-net repair, warning waiver,
  power invention or failure-to-PASS relabeling was performed.
- The raw loader trace and helper diagnostic remain under the ignored study
  directory; proprietary installation files and machine paths stay out of Git.

## Resume without repeating completed APR

1. Check host native/study leases. Wait for tool-startup/filesystem responsiveness;
   do not repeat full EDA merely to probe a slow installation. A targeted OS-only
   check is sufficient; keep diagnostics bounded and avoid filesystem scans.
2. Use [the retry plan](reconciliation-controls-v2-retry-plan.json). It preserves
   the exact sources, cells, policies, densities, fixtures and warmups, reuses
   existing physical run IDs, and names a fresh power/activity output. This
   preserves the failed power directory instead of overwriting it. The ordinary
   cached checks must revalidate physical evidence before reuse.

   ```bash
   ./scripts/launch-reference-study docs/reconciliation-controls-v2-retry-plan.json \
     --output runs/reconciliation-controls-v2-retry-20261202
   ```

3. Do not simply resume the old named workload: its incomplete power directory
   is intentionally retained and cannot count as a successful cached result.
4. Require full native/three-corner/graph/load/SDF/activity/power qualification.
   Independently collect using the retry plan, then run the paired comparison.
5. If this lookup stall persists under normal server conditions, investigate a
   supported generic launch/environment remedy in isolation. Do not change
   circuit logic, timing models or physical constraints to solve a startup issue.

The existing authorization covers these same six controls: one low-priority
native EDA job at a time; pingpong two cores, GCD at most four. No larger sweep
is implied. Both compiler repositories remain unchanged.

## Subsequent real retry — recovered without a flow repair

On the user's next retry request, a ten-second standalone loader probe remained
slow. A real bounded workload was nevertheless attempted: module setup took
0.05 seconds, Xcelium passed 66/66 operations in about two seconds, and Innovus
power completed in about 54 seconds, with covered-load validation accepting
118.09686 µW. This shows the short isolated probe was too conservative as a
stop/go criterion. It does not erase the earlier native timeout or identify a
unique cause of the transient filesystem slowdown.

The original native library environment, timing model and 600-second timeout
were retained. An OS-only system-first decompressor probe returned the expected
fixture bytes, but that diagnostic environment was **not used** for qualification
or adopted as a flow change. No speculative helper-library workaround is needed
for the successful native retry. The six-case retry study is now active.

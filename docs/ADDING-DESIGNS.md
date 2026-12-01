# Add a circuit

Start by copying designs/count10b or designs/pingpong to a new directory.

1. Write matching Balsa and FlaxC sources and specify the unsigned/signed widths,
   reset/state semantics, overflow, input/output token counts and expected behavior.
2. Supply vectors.json with input fields and expected outputs. Implement a new
   independent oracle branch in flow/verify.py:fixtures and test boundary cases
   plus rejection of deliberately wrong expected values. Do not derive golden
   outputs from the circuit's own simulation.
3. Edit design.json. Paths are relative to the repository root. Set
   balsa_source_root to verification; name the Balsa raw generated top, wrapper
   top, FlaxC top and each native channel port. See existing examples for records,
   concurrent inputs and four-beat dot frames.
4. Set stateful:true when power sampling must retain input history. A stateful
   command cannot be sampled independently of the state that preceded it.
5. Run scripts/register, unit tests, then scripts/doctor --design NAME and
   scripts/demo NAME --flows all --through verify. Inspect the actual evidence.
6. Only after structural verification, run the physical stages and keep the same
   vectors/workload across flows. Document architecture differences and failed
   attempts. Compilation is not verification.

The current contract is a permanent transaction loop with one word per named
input per beat and one output per frame. Inputs within a beat are supplied
concurrently; beats_per_result defaults to one. Arbitrary output counts,
arbitration/metastability and new protocols need explicit adapter/checker work.

Changing a source or fixture requires a fresh run. The simple CLI's immutable
manifest rejects resuming with changed inputs/configuration. A new technology
or primitive needs supported simulation/mapping models and electrical audits;
do not add a per-instance exception to make one design pass.

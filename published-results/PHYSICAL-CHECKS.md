# Physical and routed checks

Native DRC/connectivity and connected load/slew/capacitance checks are distinct from routed functional replay. Power means checked-workload estimation, not a chip measurement. Negative-delay clamping is accepted; Calibre and analog/full timing signoff are not established for these new layouts.

| Circuit | Flow | Native DRC | Connectivity | Electrical | Typical replay | Slow replay | Fast replay | Power |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| cubic | balsa-bundled-data | PASS | PASS | PASS | PASS | PASS | PASS | ESTIMATED |
| cubic | balsa-dual-rail | PASS | PASS | PASS | PASS | PASS | PASS | ESTIMATED |
| cubic | flaxc | PASS | PASS | PASS | PASS | PASS | PASS | ESTIMATED |
| alu8 | balsa-bundled-data | PASS | PASS | PASS | PASS | PASS | PASS | ESTIMATED |
| alu8 | balsa-dual-rail | PASS | PASS | PASS | PASS | PASS | PASS | ESTIMATED |
| alu8 | flaxc | PASS | PASS | PASS | PASS | PASS | PASS | ESTIMATED |
| threshold8 | balsa-bundled-data | PASS | PASS | PASS | PASS | PASS | PASS | ESTIMATED |
| threshold8 | balsa-dual-rail | PASS | PASS | PASS | PASS | PASS | PASS | ESTIMATED |
| threshold8 | flaxc | PASS | PASS | PASS | PASS | PASS | PASS | ESTIMATED |
| iir8 | balsa-bundled-data | PASS | PASS | PASS | PASS | PASS | PASS | ESTIMATED |
| iir8 | balsa-dual-rail | PASS | PASS | PASS | PASS | PASS | PASS | ESTIMATED |
| iir8 | flaxc | PASS | PASS | PASS | PASS | PASS | PASS | ESTIMATED |
| decision_tree8 | balsa-bundled-data | PASS | PASS | PASS | PASS | PASS | PASS | ESTIMATED |
| decision_tree8 | balsa-dual-rail | PASS | PASS | PASS | PASS | PASS | PASS | ESTIMATED |
| decision_tree8 | flaxc | PASS | PASS | PASS | PASS | PASS | PASS | ESTIMATED |
| dot4_stream | balsa-bundled-data | PASS | PASS | PASS | PASS | PASS | PASS | ESTIMATED |
| dot4_stream | balsa-dual-rail | PASS | PASS | PASS | PASS | PASS | PASS | ESTIMATED |
| dot4_stream | flaxc | PASS | PASS | PASS | PASS | PASS | PASS | ESTIMATED |
| quadratic | balsa-bundled-data | PASS | PASS | PASS | PASS | PASS | PASS | ESTIMATED |
| quadratic | balsa-dual-rail | PASS | PASS | PASS | PASS | PASS | PASS | ESTIMATED |
| quadratic | flaxc | PASS | PASS | PASS | PASS | PASS | PASS | ESTIMATED |
| count10b | balsa-bundled-data | PASS | PASS | PASS | PASS | PASS | PASS | ESTIMATED |
| count10b | balsa-dual-rail | PASS | PASS | PASS | PASS | PASS | PASS | ESTIMATED |
| count10b | flaxc | PASS | PASS | PASS | PASS | PASS | PASS | ESTIMATED |
| gcd8 | balsa-bundled-data | PASS | PASS | PASS | PASS | PASS | PASS | ESTIMATED |
| gcd8 | balsa-dual-rail | PASS | PASS | PASS | PASS | PASS | PASS | ESTIMATED |
| gcd8 | flaxc | PASS | PASS | PASS | PASS | PASS | PASS | ESTIMATED |
| accumulator8 | balsa-bundled-data | PASS | PASS | PASS | PASS | PASS | PASS | ESTIMATED |
| accumulator8 | balsa-dual-rail | PASS | PASS | PASS | PASS | PASS | PASS | ESTIMATED |
| accumulator8 | flaxc | PASS | PASS | PASS | PASS | PASS | PASS | ESTIMATED |
| pingpong | balsa-bundled-data | PASS | PASS | PASS | PASS | PASS | PASS | ESTIMATED |
| pingpong | balsa-dual-rail | PASS | PASS | PASS | PASS | PASS | PASS | ESTIMATED |
| pingpong | flaxc | PASS | PASS | PASS | PASS | PASS | PASS | ESTIMATED |

Exact selected/latest candidate profile names are retained in physical-checks.json and CSV. Earlier failures remain in the batch history.

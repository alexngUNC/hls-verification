#!/usr/bin/env python3
"""Check the generated multiplier hierarchy, not merely the Balsa source text."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'flow'))
from and_gate_roles import hierarchy
from execution import sha


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('run', type=Path)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    if a.output.exists():
        p.error('Preserve previous audits')
    run = a.run.resolve()
    config = json.loads((run / 'configuration.json').read_text())
    if config['backend'] not in ['balsa-bundled-data', 'balsa-dual-rail']:
        p.error('Expected a Balsa run')
    netlist = run / 'input' / (config['top'] + '.v')
    index = hierarchy(netlist.read_text(), config['top'])
    roots = [path for path,node in index.items() if node['primitive'] == 'Balsa_Multiply']
    if len(roots) != 1:
        raise ValueError('Expected exactly one expanded Multiply instance')
    nodes = {path:node for path,node in index.items() if path.startswith(roots[0]+'/')}
    primitives = Counter(node['primitive'] for node in nodes.values())
    def count(prefix):
        return sum(n for name,n in primitives.items() if name.startswith(prefix))
    counts = {
        'add16': count('BrzBinaryFunc_16_16_16_s3_Add_'),
        'and8': count('BrzBinaryFunc_8_8_8_s3_And_'),
        'storage': count('BrzVariable_') + count('BrzInitVariable_'),
        'loop': count('BrzLoop') + count('BrzWhile'),
    }
    if counts != {'add16': 7, 'and8': 8, 'storage': 0, 'loop': 0}:
        raise ValueError('Unexpected multiplier architecture: '+str(counts))
    # Also retain the complete subtree inventory rather than silently discarding
    # components outside these specific categories.
    evidence = {
        'status': 'PASS',
        'scope': 'Generated expression-network structure only; not physical qualification or gate-equivalence proof',
        'backend': config['backend'], 'multiplier_instance': roots[0],
        'counts': counts, 'primitive_inventory': dict(primitives),
        'hashes': {'configuration': sha(run/'configuration.json'),
                   'generated_netlist': sha(netlist),
                   'source': config['source_sha256'], 'producer': sha(Path(__file__))},
    }
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(evidence, indent=2)+'\n')
    print(config['backend'], counts)


if __name__ == '__main__':
    main()

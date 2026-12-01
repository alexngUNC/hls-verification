#!/usr/bin/env python3
"""Reject physical synthesis unless full matching structural verification passed."""
import hashlib
import json
from pathlib import Path
import sys


def check(run):
    config = json.loads((run/'configuration.json').read_text())
    evidence = json.loads((run/'verification/abstract/evidence.json').read_text())
    vectors = json.loads((run/'vectors.json').read_text())
    expected_hash = hashlib.sha256((run/'input'/(config['top']+'.v')).read_bytes()).hexdigest()
    if evidence['status'] != 'PASS' or evidence['stage'] != 'abstract':
        raise ValueError('Full structural verification has not passed')
    if evidence['transactions'] != len(vectors) or evidence['actual'] != evidence['expected']:
        raise ValueError('Incomplete or mismatched verification')
    if evidence['physical_input_sha256'] != expected_hash:
        raise ValueError('Verified source does not match physical input')
    for name, digest in evidence['hashes'].items():
        if hashlib.sha256(Path(name).read_bytes()).hexdigest() != digest:
            raise ValueError('Changed verification evidence input: '+name)
    return 'HLS_STRUCTURAL_PREREQUISITE_PASS'


if __name__ == '__main__':
    print(check(Path(sys.argv[1]).resolve()))

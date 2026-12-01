#!/usr/bin/env python3
"""Check that synthesis SDF names/types match the frozen native handoff inventory."""
import csv
import hashlib
import json
from pathlib import Path
import re
import sys


def check(root, top):
    root = Path(root)
    inventory = root / 'feedback-handoff-instances.tsv'
    sdf_path = root / (top + '_syn.sdf')
    netlist = root / (top + '_syn.v')
    stages = root / 'feedback-handoff-stages.tsv'
    with inventory.open() as stream:
        cells = {r['instance']: r['cell'] for r in csv.DictReader(stream, delimiter='\t')}
    if not cells or any('cdn_loop_breaker' in name for name in cells):
        raise ValueError('Empty or unclean handoff inventory')
    text = sdf_path.read_text()
    divider = re.search(r'\(DIVIDER\s+([^\s)]+)\)', text)
    if not divider or divider[1] not in ('.', '/'):
        raise ValueError('Unsupported SDF hierarchy divider')
    entries = {}
    cell = None
    for line in text.splitlines():
        match = re.search(r'\(CELLTYPE\s+"([^"]+)"\)', line)
        if match:
            cell = match[1]
        match = re.search(r'\(INSTANCE\s*([^)]*)\)', line)
        if not match or not match[1].strip():
            continue
        name = match[1].strip()
        if divider[1] == '.':
            name = re.sub(r'(?<!\\)\.', '/', name)
        name = re.sub(r'(?<!\\)\\\.', '.', name)
        if name in entries or cells.get(name) != cell:
            raise ValueError('SDF instance absent, duplicated or wrong type: ' + name)
        entries[name] = cell
    missing = sorted(set(cells) - set(entries))
    if missing:
        raise ValueError('Native cells missing from SDF: ' + str(missing[:10]))
    # Inventory is captured immediately after write_hdl; boundary guards ensure
    # no automatic loop breakers appear in any subsequent export.
    observed = set()
    for line in stages.read_text().splitlines():
        phase, count, loops = line.split('\t')
        if phase in observed or int(count) != len(cells) or int(loops):
            raise ValueError('Native design changed across export: ' + phase)
        observed.add(phase)
    if observed != {'after_cleanup', 'after_reports', 'after_verilog', 'after_sdc', 'after_sdf'}:
        raise ValueError('Incomplete export boundary audit')
    result = {
        'status': 'PASS', 'scope': 'SYNTHESIS_HANDOFF_NAME_TYPE_AND_EXPORT_STABILITY_ONLY',
        'instances': len(cells), 'sdf_instances': len(entries),
        'hashes': {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                   for p in (inventory, sdf_path, netlist, stages, root / (top + '_syn.sdc'))},
    }
    (root / 'feedback-handoff.json').write_text(json.dumps(result, indent=2) + '\n')
    return result


if __name__ == '__main__':
    print(json.dumps(check(Path(sys.argv[1]), sys.argv[2])))

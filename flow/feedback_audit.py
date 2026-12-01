"""Ensure STA cuts do not erase physical gate arcs from routed simulation SDF."""
import csv
import json
from pathlib import Path
import re

from execution import sha


def check_routed_cut_arcs(run, sdf):
    run, sdf = Path(run), Path(sdf)
    config = json.loads((run / 'configuration.json').read_text())
    if config.get('feedback_policy', 'legacy') == 'legacy':
        return None
    cuts = run / 'out/feedback-cuts.tsv'
    with cuts.open() as stream:
        pins = sorted({r['sink_pin'] for r in csv.DictReader(stream, delimiter='\t')})
    text = sdf.read_text()
    divider = re.search(r'\(DIVIDER\s+([^\s)]+)\)', text)
    if not divider or divider[1] not in ('.', '/'):
        raise ValueError('Unsupported routed SDF divider')
    cells = {}
    for block in re.split(r'\(CELL(?=\s)', text)[1:]:
        match = re.search(r'\(INSTANCE\s+([^)]*)\)', block)
        if not match:
            continue
        name = match[1].strip()
        if divider[1] == '.':
            name = re.sub(r'(?<!\\)\.', '/', name)
        name = re.sub(r'(?<!\\)\\\.', '.', name)
        if name in cells:
            raise ValueError('Duplicate routed SDF instance: ' + name)
        cells[name] = block
    missing = []
    for name in pins:
        instance, pin = name.rsplit('/', 1)
        # The candidate cuts combinational input pins, whose SDF IOPATH source
        # is an unqualified input port. Unknown syntax fails visibly.
        if not re.search(r'\(IOPATH\s+' + re.escape(pin) + r'\s+', cells.get(instance, '')):
            missing.append(name)
    if missing:
        raise ValueError('STA-cut physical input arcs missing from routed SDF: ' + str(missing[:10]))
    return {'status': 'PASS', 'cut_input_pins': len(pins), 'present_input_arcs': len(pins),
            'sdf_sha256': sha(sdf), 'cut_table_sha256': sha(cuts)}

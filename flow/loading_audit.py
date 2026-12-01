#!/usr/bin/env python3
"""Read-only loading-policy screen; predictions are not verified physical savings."""
import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path
import re

from common.scripts.minimum_load import libraries, plan
from execution import sha


def rows(path):
    with path.open() as stream:
        return list(csv.DictReader(stream, delimiter='\t'))


def ground_caps(spef, physical, ports):
    text = spef.read_text()
    if not re.search(r'\*C_UNIT\s+1\s+PF', text) or '"PIN_CAP NONE"' not in text:
        raise ValueError('Require pF SPEF with no included pin capacitance')
    names = dict(re.findall(r'^(\*\d+)[ \t]+(\S+)[ \t]*$', text, re.M))
    pin_nets = {r['instance']+'/'+r['pin']: r['net'] for r in physical if r['net']}
    port_nets = {r['port']: r['net'] for r in ports}
    def decode(name):
        return re.sub(r'\\([./\[\]:\\])', r'\1', name)
    result = {}
    for block in text.split('*D_NET ')[1:]:
        aliases = set()
        for ref, pin in re.findall(r'^\*I\s+(\*\d+):([^\s]+)\s', block, re.M):
            net = pin_nets.get(decode(names[ref])+'/'+decode(pin))
            if net:
                aliases.add(net)
        for ref in re.findall(r'^\*P\s+(\*\d+)\s', block, re.M):
            net = port_nets.get(decode(names[ref]))
            if net:
                aliases.add(net)
        if len(aliases) > 1:
            raise ValueError('Ambiguous physical/SPEF net join: '+str(aliases))
        if not aliases:
            continue
        cap = 0.0
        if '*CAP\n' in block:
            for line in block.split('*CAP\n', 1)[1].split('*RES', 1)[0].splitlines():
                fields = line.split()
                # Ground capacitance only. Coupling can cancel depending on
                # neighboring activity and is not a reliable minimum-load floor.
                if len(fields) == 3 and fields[0].isdigit():
                    cap += float(fields[-1])
        result[aliases.pop()] = cap
    return result


def audit(run, lib_paths):
    config = json.loads((run/'configuration.json').read_text())
    corners = libraries(lib_paths)
    pins, areas = corners[0]
    stage = run/'out/load-policy/postroute'
    graph = rows(stage/'physical-pins.tsv')
    ports = rows(stage/'primary-ports.tsv')
    functional = [r for r in graph if not r['instance'].startswith('FLX_MINLOAD_')]
    actual = [r for r in graph if r['instance'].startswith('FLX_MINLOAD_')
              and pins[r['cell'], r['pin']]['direction'] == 'input'] + rows(stage/'load-plan.tsv')
    fresh = plan(corners, functional, ports, 'BUF_X2RL_T5', .02)
    nets = defaultdict(lambda: {'drivers': [], 'receivers': [], 'external': 0.0})
    for row in functional:
        if row['net']:
            key = row['cell'], row['pin']
            nets[row['net']]['receivers' if pins[key]['direction']=='input' else 'drivers'].append(key)
    for row in ports:
        if row['is_input'] == '1':
            nets[row['net']]['drivers'].append(('BUF_X2RL_T5', 'Y'))
        if row['is_output'] == '1':
            nets[row['net']]['external'] += .02
    spef = run/'out'/(config['top']+'_gen3.spef')
    wire = ground_caps(spef, graph, ports)
    loaded = {r['net'] for r in actual}
    candidates = []
    for name in sorted(loaded & wire.keys()):
        net = nets[name]
        if len(net['drivers']) != 1:
            raise ValueError('Ambiguous driver on '+name)
        minimum = pins[net['drivers'][0]]['min']
        floor = sum(pins[k]['floor'] for k in net['receivers'])+net['external']
        if floor < minimum <= floor + wire[name]:
            candidates.append({'net': name, 'minimum_pf': minimum,
                               'receiver_floor_pf': floor, 'wire_ground_pf': wire[name]})
    return {
        'scope': 'COUNTERFACTUAL_LOADING_PLAN_ONLY_NOT_ROUTED_VERIFIED_SAVINGS',
        'design': config['circuit'], 'backend': config['backend'],
        'existing_load_cells': len(actual),
        'existing_load_area_mm2': sum(areas[r['cell']] for r in actual)/1e6,
        'fresh_final_pin_plan_cells': len(fresh['loads']),
        'fresh_final_pin_plan_area_mm2': sum(r['area_um2'] for r in fresh['loads'])/1e6,
        'loaded_nets': len(loaded), 'spef_mapped_loaded_nets': len(loaded & wire.keys()),
        'nominal_wire_screen_candidate_nets': len(candidates),
        'nominal_wire_candidates': candidates,
        'limits': 'Fresh plan uses all supplied pin-bound corners and zero wire. Wire screen uses only first library and nominal SPEF ground C, excludes coupling, and assumes unchanged routing. No load has been removed; all-corner native checks and functional replay are still required.',
        'hashes': {'libraries': [sha(p) for p in lib_paths], 'spef': sha(spef),
                   'physical_graph': sha(stage/'physical-pins.tsv'),
                   'ports': sha(stage/'primary-ports.tsv'), 'audit_script': sha(Path(__file__))},
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    parser.add_argument('--library', type=Path, action='append', required=True,
                        help='First library must match nominal SPEF; also supply other pin-bound corners')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Preserve existing audit output; choose a new filename')
    result = audit(args.run, args.library)
    args.output.write_text(json.dumps(result, indent=2)+'\n')
    print(result['backend'], 'load cells existing/fresh plan', result['existing_load_cells'],
          result['fresh_final_pin_plan_cells'], 'nominal wire candidates',
          result['nominal_wire_screen_candidate_nets'])

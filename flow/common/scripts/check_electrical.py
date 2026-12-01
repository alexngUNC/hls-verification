#!/usr/bin/env python3
"""Check recorded three-corner reports; never declare functional/LVS signoff."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re


def native_instance_name(sdf_name):
    # Innovus SDF quotes literal periods in flattened generate-block names:
    # g_init0\.l_out refers to the DB instance g_init0.l_out. Dequote only
    # this observed punctuation; unsupported escapes still fail closed.
    return re.sub(r'(?<!\\)\\\.', '.', sdf_name)


def check(report_root, purpose='strict', require_geometry=False):
    hashes = {}
    def read(path):
        data = path.read_bytes()
        hashes[str(path.resolve())] = hashlib.sha256(data).hexdigest()
        return data.decode()
    outputs = {(r['instance'], r['pin']): r for r in csv.DictReader(
        read(report_root / 'output-connectivity.tsv').splitlines(), delimiter='\t')}
    corners = []
    for name in ('typical', 'slow', 'fast'):
        root = report_root / 'corners'
        sdf = read(root / (name + '.sdf'))
        slot = 0 if name == 'fast' else -1
        negative, wires, instance, cell = [], [], '', ''
        for line in sdf.splitlines():
            m = re.search(r'\(CELLTYPE\s+"([^"]+)"\)', line)
            if m:
                cell = m[1]
            m = re.search(r'\(INSTANCE\s+(.*?)\)', line)
            if m:
                instance = m[1]
            m = re.search(r'\(IOPATH\s+(?:\([^)]*\)|\S+)\s+(\S+)\s+\(([^()]*)\)\s+\(([^()]*)\)', line)
            if m and any(float(v.split(':')[slot]) < 0 for v in m.groups()[1:]):
                native = native_instance_name(instance)
                output = outputs.get((native, m[1]))
                connection = (output['connection'] if output and (not cell or output['cell'] == cell)
                              else 'UNKNOWN')
                negative.append({'instance': instance, 'cell': cell, 'output': m[1],
                                 'native_instance': native, 'connection': connection, 'arc': line.strip()})
            m = re.search(r'\(INTERCONNECT\s+(\S+)\s+(\S+)\s+\(([^()]*)\)\s+\(([^()]*)\)', line)
            if m and any(float(v.split(':')[slot]) < 0 for v in m.groups()[2:]):
                wires.append(line.strip())
        minimum = read(root / (name + '-mincap.rpt'))
        loads = list(csv.DictReader(read(root / (name + '-mincap-connections.tsv')).splitlines(), delimiter='\t'))
        # Never accept a parser that silently failed to recognize real rows.
        expected_rows = re.findall(r'^\s*\|\s*\S+\s*\|\s*[\d.]+\s*\|\s*[\d.]+\s*\|\s*-[\d.]+\s*\|', minimum, re.M)
        if len(expected_rows) != len(loads) or (not loads and 'No Violations found' not in minimum):
            raise ValueError('Unrecognized minimum-capacitance report at ' + name)
        maximum = read(root / (name + '-max-drv.rpt'))
        limits = {}
        for kind in ('max_transition', 'max_capacitance'):
            section = maximum.split('Check type : ' + kind)[1].split('Check type :')[0]
            rows = re.findall(r'^\s*\|\s*\S+\s*\|\s*[\d.]+\s*\|\s*[\d.]+\s*\|\s*-[\d.]+\s*\|', section, re.M)
            if not rows and 'No Violations found' not in section:
                raise ValueError('Unrecognized ' + kind + ' report at ' + name)
            limits[kind] = len(rows)
        load_faults = [r for r in loads if r['connection'] not in ('UNLOADED', 'PRIMARY_UNUSED')]
        negative_faults = [r for r in negative if r['connection'] != 'UNLOADED']
        unresolved = [r for r in negative if r['connection'] not in ('UNLOADED', 'CONNECTED')]
        electrical_passed = not load_faults and not any(limits.values())
        model_passed = not negative_faults and not wires
        passed = electrical_passed and (model_passed if purpose == 'strict' else not unresolved)
        corners.append({'corner': name, 'selection': 'MINIMUM' if slot == 0 else 'MAXIMUM',
                        'passed': passed, 'electrical_limits_passed': electrical_passed,
                        'timing_model_passed': model_passed,
                        'negative_arcs': negative, 'negative_interconnects': wires,
                        'minimum_load_violations': loads, 'max_drv_counts': limits,
                        'negative_categories': dict(Counter(r['connection'] for r in negative))})
    geometry = None
    if require_geometry:
        drc = read(report_root / 'reports/drc_gen3.rpt')
        conn = read(report_root / 'reports/conn_gen3.rpt')
        geometry = {'drc_passed': 'No DRC violations were found' in drc,
                    'connectivity_passed': 'Found no problems or warnings' in conn}
    accepted = all(c['passed'] for c in corners) and (geometry is None or all(geometry.values()))
    status = ('METRICS_READY_TIMING_AND_FULL_CORRECTNESS_NOT_QUALIFIED' if purpose == 'metrics'
              else 'ELECTRICAL_PASS_FUNCTIONAL_AND_PHYSICAL_SIGNOFF_NOT_ESTABLISHED') if accepted else 'PRECHECK_FAIL'
    return {'status': status, 'purpose': purpose, 'accepted_for_requested_purpose': accepted,
            'negative_delay_requirement_deferred': purpose == 'metrics',
            'geometry': geometry, 'corners': corners, 'hashes': hashes}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('report_root', type=Path)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--purpose', choices=['strict','metrics'], default='strict')
    p.add_argument('--require-geometry', action='store_true')
    a = p.parse_args()
    result = check(a.report_root.resolve(), a.purpose, a.require_geometry)
    result['hashes'][str(Path(__file__).resolve())] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    a.output.write_text(json.dumps(result, indent=2) + '\n')
    print(result['status'])
    for row in result['corners']:
        print(row['corner'], row['negative_categories'], 'negative wires', len(row['negative_interconnects']),
              'mincap', len(row['minimum_load_violations']), row['max_drv_counts'])
    return 0 if result['accepted_for_requested_purpose'] else 1


if __name__ == '__main__':
    raise SystemExit(main())

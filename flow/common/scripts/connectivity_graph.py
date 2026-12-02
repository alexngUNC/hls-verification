"""Typed pin/port connectivity, independent of cosmetic native net labels.

Instance and pin identities remain fixed. Distinct nets are never equated merely
because their labels have a common suffix. This module itself modifies no data.
"""
from collections import defaultdict


def groups(pins,ports,excluded=()):
    excluded=set(excluded);nets=defaultdict(list);singletons=[];seen=set();cells={}
    for r in pins:
        if r['instance'] in excluded:continue
        identity=(r['instance'],r['pin'])
        if identity in seen:raise ValueError('Duplicate physical pin')
        seen.add(identity)
        if r['instance'] in cells and cells[r['instance']]!=r['cell']:raise ValueError('Inconsistent cell type')
        cells[r['instance']]=r['cell']
        endpoint=('pin',r['instance'],r['cell'],r['pin'])
        if r['net']:nets[r['net']].append(endpoint)
        else:singletons.append((endpoint,))
    port_ids=set()
    for r in ports:
        if r['port'] in port_ids:raise ValueError('Duplicate primary port')
        port_ids.add(r['port']);endpoint=('port',r['port'],r['is_input'],r['is_output'])
        if r['net']:nets[r['net']].append(endpoint)
        else:singletons.append((endpoint,))
    anchors={net:tuple(sorted(points)) for net,points in nets.items()}
    return tuple(sorted([*anchors.values(),*singletons])),anchors


def compare_load_graphs(before,ports_before,after,ports_after,old_owned,desired):
    old_names={r['instance'] for r in old_owned};new_names={r['instance'] for r in desired}
    if len(old_names)!=len(old_owned) or len(new_names)!=len(desired):raise ValueError('Duplicate load identity')
    identity=lambda ps:sorted((p['port'],p['is_input'],p['is_output']) for p in ps)
    if identity(ports_before)!=identity(ports_after):raise ValueError('Primary port graph changed')
    old_core,old_anchors=groups(before,ports_before,old_names)
    new_core,new_anchors=groups(after,ports_after,new_names)
    if old_core!=new_core:raise ValueError('Non-load connectivity or cell types changed after reconciliation')
    actual={}
    for r in after:
        key=r['instance'],r['pin']
        if key in actual:raise ValueError('Duplicate final pin')
        actual[key]=r
    renamed=0
    for r in desired:
        pin=actual.get((r['instance'],r['pin']))
        if pin is None or pin['cell']!=r['cell']:raise ValueError('Desired load input/type missing')
        expected=old_anchors.get(r['net']);connected=new_anchors.get(pin['net'])
        if not expected or connected!=expected:raise ValueError('Load input is attached to a different functional net')
        renamed+=r['net']!=pin['net']
    return {'nonload_graph_unchanged':True,'desired_load_attachments_match':True,
            'load_input_labels_renamed':renamed,'comparison':'Exact typed endpoint partitions; net labels ignored, no suffix matching'}

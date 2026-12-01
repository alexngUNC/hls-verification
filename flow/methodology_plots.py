#!/usr/bin/env python3
"""Plot curated controlled results without Cadence, native databases or a PDK."""
import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('results',type=Path)
    args=parser.parse_args()
    data=json.loads((args.results/'results.json').read_text())['cases']
    out=args.results/'figures'
    out.mkdir(exist_ok=False)
    backends=['balsa-bundled-data','balsa-dual-rail','flaxc']
    labels=['Balsa bundled','Balsa DR','FlaxC DR']
    plt.rcParams.update({'font.size':11,'axes.spines.top':False,'axes.spines.right':False})
    def save(fig,name,caption):
        fig.text(.5,.015,caption,ha='center',va='bottom',fontsize=9)
        bottom=.11+.055*max(0,caption.count('\n')-1)
        fig.tight_layout(rect=(0,bottom,1,.92))
        for suffix in ['png','svg','pdf']:
            fig.savefig(out/(name+'.'+suffix),dpi=200)
        plt.close(fig)
    def pairs(ax,left,right,ylabel):
        x=np.arange(len(left));width=.36
        for shift,values,color in [(-width/2,left,'#536878'),(width/2,right,'#188977')]:
            bars=ax.bar(x+shift,values,width,color=color)
            ax.bar_label(bars,fmt='%.3f' if ylabel.startswith('Area') else '%.1f',padding=3,fontsize=9)
        ax.set_xticks(x,labels);ax.set_ylabel(ylabel);ax.set_ylim(0,max(left+right)*1.2)
        ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
    if data and len({r['group'] for r in data})==1 and data[0]['group'] in ('placement-control','loading-control'):
        if len({r['design'] for r in data})!=1:raise ValueError('Plot each circuit control separately')
        circuit=data[0]['design']
        name='Counter' if circuit=='count10b' else circuit.capitalize()
        loading=data[0]['group']=='loading-control'
        field='load_policy' if loading else 'placement_policy'
        policies=('incremental','rebuild-final') if loading else ('hierarchy-guides','ungrouped')
        selected={(r['backend'],r[field]):r for r in data}
        fig,axes=plt.subplots(1,2,figsize=(11,4.8))
        for ax,field,title in zip(axes,['area_mm2','total_power_uw'],['Area (mm²)','Modeled power (µW)']):
            pairs(ax,[selected[b,policies[0]][field] for b in backends],
                  [selected[b,policies[1]][field] for b in backends],title)
        fig.suptitle(name+': '+('rebuilding dummy loads after sizing' if loading else 'testing the inherited placement guides'),fontsize=15)
        fig.legend(['Incremental loads','Rebuilt final loads'] if loading else ['Hierarchy guides','Ungrouped'],loc='upper center',bbox_to_anchor=(.5,.91),ncol=2,frameon=False)
        caption=('Paired final-sized graphs match; only flow-owned dummy loads are rebuilt, then all native/replay/power gates rerun.' if loading else 'Paired synthesis netlists, SDC, floorplans, source and workload match; only placement-guide policy changes.')
        if circuit=='count10b':caption+='\nCounter power uses the original load-only prefix; full functional suites include counting.'
        save(fig,('06_counter_loading_control' if circuit=='count10b' else '05_loading_control') if loading else '04_placement_control',caption+'\nAll declared checks pass. Power is modeled; negative-delay clamping accepted.')
        return
    counter={(r['backend'],r['profile']):r for r in data if r['group']=='counter-source'}
    fig,axes=plt.subplots(1,2,figsize=(11,4.8))
    for ax,field,title in zip(axes,['area_mm2','total_power_uw'],['Area (mm²)','Modeled power (µW)']):
        pairs(ax,[counter[b,'sequential-self-update'][field] for b in backends],
              [counter[b,'scratch-parallel'][field] for b in backends],title)
    fig.suptitle('Counter: source architecture changes physical cost',fontsize=15)
    fig.legend(['Sequential self-update','Scratch + parallel output/update'],loc='upper center',bbox_to_anchor=(.5,.91),ncol=2,frameon=False)
    save(fig,'02_counter_source_controls','All six pass structural + three-corner routed checks. Same 45% utilization, explicit initialization and workload.\nPower is modeled; negative-delay clamping accepted. These bars compare combined source profiles.')

    current={r['backend']:r for r in data if r['group']=='pingpong-corrected'}
    reference=Path(__file__).resolve().parents[1]/'published-results/comparison.csv'
    with reference.open() as stream:
        old={r['backend']:r for r in csv.DictReader(stream) if r['design']=='pingpong'}
    fig,axes=plt.subplots(1,2,figsize=(11,4.8))
    for ax,field,title in zip(axes,['area_mm2','total_power_uw'],['Area (mm²)','Modeled power (µW)']):
        pairs(ax,[float(old[b][field]) for b in backends],[current[b][field] for b in backends],title)
    fig.suptitle('Pingpong: a shared flow artifact changed the ranking',fontsize=15)
    fig.legend(['Historical flow','Explicit feedback cuts'],loc='upper center',bbox_to_anchor=(.5,.91),ncol=2,frameon=False)
    save(fig,'01_feedback_flow_control','Same source circuit, 50% utilization and mapping. New candidates pass all declared checks.\nHistorical values are the published baseline; power is modeled, clamping accepted.')

    dr=next(r for r in data if r['id']=='pingpong-flaxc')
    dims=next(r for r in data if r['id']=='pingpong-flaxc-dims')
    assert dr['hashes']['source']==dims['hashes']['source']
    fig,axes=plt.subplots(1,3,figsize=(11,4.8))
    for ax,field,title,fmt in zip(axes,['initial_mapped_cells','area_mm2','total_power_uw'],
                                 ['Mapped cells before optimization','Routed area (mm²)','Modeled power (µW)'],['%d','%.3f','%.1f']):
        values=[dr[field],dims[field]]
        bars=ax.bar(['DR','DIMS'],values,color=['#188977','#c18127'],width=.6)
        ax.bar_label(bars,fmt=fmt,padding=4);ax.set_title(title,fontsize=11)
        ax.set_ylim(0,max(values)*1.2);ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
    fig.suptitle('FlaxC: indication method has a measurable hardware cost',fontsize=15)
    save(fig,'03_indication_method','Same pingpong source, 24 register bits, 50% utilization and corrected physical flow; both pass.\nDR uses a documented settling assumption; DIMS uses minterm C-elements. Not a bending/timing proof.')
    print('Saved figures:',out)


if __name__=='__main__':main()

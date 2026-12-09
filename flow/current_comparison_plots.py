#!/usr/bin/env python3
"""Figures for the explicit current complete-cohort selection; no EDA."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator,FuncFormatter,NullFormatter
import numpy as np

from current_comparison import GOOD,BACKENDS,LABELS


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('results',type=Path)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    data=json.loads(a.results.read_text());rows=data['rows'];circuits=data['circuits']
    by={(r['design'],r['backend']):r for r in rows};names=[c['design'] for c in circuits]
    if len(rows)!=3*len(names) or any(r['status']!=GOOD for r in rows):raise ValueError('Not a complete qualified cohort')
    a.output.mkdir(parents=True,exist_ok=False)
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    source_note=('FlaxC IIR/accumulator use copy-free sources' if any(r['profile']=='direct-fields' for r in rows) else 'original preset sources')
    footer=('Qualified triples; '+source_note+'; explicit mixed load-policy cohorts. Clamped SDF accepted.\n'
            'Power is nominal library/RC modeled on synthetic activity. Architectures/indication differ; not signoff or an intrinsic ranking.')
    def save(fig,name):
        for ext in ['png','svg','pdf']:
            target=a.output/(name+'.'+ext);fig.savefig(target,dpi=180)
            if ext=='svg':target.write_text('\n'.join(line.rstrip() for line in target.read_text().splitlines())+'\n')
        plt.close(fig)
    ticks=[c['design']+('\n[reconciled]' if c['load_policy']=='reconcile-final' else '') for c in circuits]
    for key,title,unit,name in [('area_mm2','Current completed comparisons: active cell area','mm² (log scale)','01_active_area'),
                              ('power_uw','Current completed comparisons: modeled workload power','µW (log scale)','02_modeled_power')]:
        fig,ax=plt.subplots(figsize=(14,6.2));x=np.arange(len(names));w=.25
        for j,(backend,label,color) in enumerate(zip(BACKENDS,LABELS,['#4477aa','#228833','#cc6677'])):
            ax.bar(x+(j-1)*w,[by[n,backend][key] for n in names],w,label=label,color=color)
        ax.set_yscale('log');ax.set_ylabel(unit);ax.set_xticks(x,ticks,rotation=25,ha='right')
        ax.yaxis.set_major_locator(FixedLocator([.1,.2,.5,1,2,5] if key=='area_mm2' else [50,100,200,500,1000,2000]))
        ax.yaxis.set_major_formatter(FuncFormatter(lambda value,pos:f'{value:g}'))
        ax.yaxis.set_minor_formatter(NullFormatter())
        ax.set_title(title);ax.legend(frameon=False,ncol=3);ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
        fig.text(.5,.02,footer+'\n[reconciled] = reconcile-final; remaining rows rebuild-final. Original copied-field results are archived separately.',ha='center',fontsize=9)
        fig.tight_layout(rect=(0,.15,1,1));save(fig,name)
    fig,ax=plt.subplots(figsize=(14,7));ax.axis('off')
    values=[];colors=[]
    for c in circuits:
        investigated=c['investigation']=='investigated'
        values.append([c['design'],'PASS','PASS','PASS','✓ Investigated' if investigated else 'Partial',c['load_policy']])
        colors.append(['white',*['#d6f0da']*3,'#dceaf7' if investigated else '#fff1cc','white'])
    table=ax.table(cellText=values,cellColours=colors,colLabels=['Circuit',*LABELS,'Difference investigation','Load policy'],loc='center',cellLoc='center',colWidths=[.17,.12,.12,.12,.24,.23])
    table.auto_set_font_size(False);table.set_fontsize(10);table.scale(1,1.8)
    ax.set_title('Nine complete physical comparisons, including updated GCD',pad=20)
    fig.text(.5,.055,'PASS = native DRC/connectivity/electrical + all three routed expected-output/protocol replays + covered modeled power.\n'
             '✓ = traced component costs or controlled physical experiments; partial = initial observations / incomplete method attribution.\n'
             'Clamped SDF accepted; finite checks, not full timing-model/physical signoff.\n'
             'No checkmark claims a complete causal explanation. Expanded dot DR, ALU DR and cubic failures remain separate.',ha='center',fontsize=9)
    fig.tight_layout(rect=(0,.15,1,.98));save(fig,'03_qualification_status')


if __name__=='__main__':main()

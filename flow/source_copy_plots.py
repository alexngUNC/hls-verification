#!/usr/bin/env python3
"""Static scientific figures from independently collected source-control data."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from source_copy_publish import GOOD,index_rows

LABELS={'balsa-bundled-data':'Balsa bundled','balsa-dual-rail':'Balsa DR','flaxc':'FlaxC DR'}
PROFILE={'preset':'preset','direct-fields':'direct fields','no-unused-b':'no unused b'}
COLORS={'balsa-bundled-data':'#4477aa','balsa-dual-rail':'#228833','flaxc':'#cc6677'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('results',type=Path);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--costs',type=Path,help='Optional disjoint cost accounting from the same qualified rows');a=p.parse_args()
    rows=json.loads(a.results.read_text())['rows'];index_rows(rows)
    a.output.mkdir(parents=True,exist_ok=False)
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    footer='Only independently qualified rows are plotted; missing bars are not zero. One implementation per profile.\nClamped SDF accepted; synthetic workload, nominal library/RC power model. Not an intrinsic language ranking or signoff.'
    def save(fig,name):
        for ext in ['png','svg','pdf']:
            path=a.output/(name+'.'+ext);fig.savefig(path,dpi=180)
            if ext=='svg':path.write_text('\n'.join(s.rstrip() for s in path.read_text().splitlines())+'\n')
        plt.close(fig)
    all_names=list(dict.fromkeys(r['design'] for r in rows))
    names=[n for n in all_names if any(r['design']==n and r['status']==GOOD for r in rows)] or all_names
    fig,axes=plt.subplots(len(names),2,figsize=(13,4*len(names)),squeeze=False)
    for j,name in enumerate(names):
        selected=[r for r in rows if r['design']==name]
        labels=[LABELS[r['backend']]+'\n'+PROFILE[r['profile']] for r in selected]
        colors=[COLORS[r['backend']] if r['profile']=='preset' else '#ee7733' if r['profile']=='direct-fields' else '#aa4499' for r in selected]
        for ax,field,title,unit in zip(axes[j],['area_mm2','power_uw'],['Routed active area','Covered-workload modeled power'],['mm²','µW']):
            values=[r[field] if r['status']==GOOD else np.nan for r in selected]
            ax.bar(np.arange(len(selected)),values,color=colors)
            if not any(r['status']==GOOD for r in selected):
                ax.text(.5,.5,'Pending qualification',transform=ax.transAxes,ha='center')
                ax.set_ylim(0,1);ax.set_yticks([])
            ax.set_xticks(np.arange(len(selected)),labels,rotation=15,ha='right')
            ax.set_title(name+': '+title);ax.set_ylabel(unit);ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
    fig.text(.5,.015,footer,ha='center',fontsize=9);fig.tight_layout(rect=(0,.1,1,1));save(fig,'01_area_power')
    fig,ax=plt.subplots(figsize=(15,6.5));x=np.arange(len(rows));width=.36
    mapped=[r['mapped_before_constraints_area_mm2'] if r['status']==GOOD else np.nan for r in rows]
    load=[r['load_area_mm2'] if r['status']==GOOD else np.nan for r in rows]
    other=[r['area_mm2']-r['load_area_mm2'] if r['status']==GOOD else np.nan for r in rows]
    ax.bar(x-width/2,mapped,width,label='Mapped, before constraints',color='#8298ab')
    ax.bar(x+width/2,other,width,label='Routed, other active cells',color='#4477aa')
    ax.bar(x+width/2,load,width,bottom=other,label='Routed, dedicated loads',color='#ee7733')
    labels=[r['design']+'\n'+LABELS[r['backend']]+'\n'+PROFILE[r['profile']] for r in rows]
    ax.set_xticks(x,labels,rotation=20,ha='right');ax.set_ylabel('Active cell area (mm²)')
    ax.set_title('Generated hardware before timing constraints versus final physical implementation')
    ax.legend(frameon=False,ncol=3);ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
    fig.text(.5,.015,footer+'\nStage differences include resizing and loading; they are not an additive causal decomposition.',ha='center',fontsize=9)
    fig.tight_layout(rect=(0,.15,1,1));save(fig,'02_before_after_physical')
    fig,ax=plt.subplots(figsize=(10,2+len(rows)*.43));ax.axis('off')
    text=[];colors=[]
    for r in rows:
        text.append([r['design'],LABELS[r['backend']],PROFILE[r['profile']],'PASS' if r['status']==GOOD else r['status']])
        status_color='#d6f0da' if r['status']==GOOD else '#f8d7da' if 'FAILED' in r['status'] else '#e5e7eb'
        colors.append(['white','white','white',status_color])
    table=ax.table(cellText=text,colLabels=['Circuit','Flow','Source profile','Complete qualification'],cellColours=colors,loc='center',cellLoc='center')
    table.auto_set_font_size(False);table.set_fontsize(9);table.scale(1,1.5)
    ax.set_title('Matched source-copy controls: independent qualification',pad=20)
    fig.text(.5,.02,'PASS = full three-corner expected outputs + native physical/electrical + graph/load/SDF checks\n+ covered nominal power and known load-input states. Finite tests with clamping; not full signoff.',ha='center',fontsize=9)
    fig.tight_layout(rect=(0,.12,1,1));save(fig,'03_qualification')
    if a.costs:
        costs=json.loads(a.costs.read_text())
        if costs['rows_sha256']!=hashlib.sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest():raise ValueError('Cost accounting uses a different dataset')
        budget=costs['area_differences'];designs=list(dict.fromkeys(r['design'] for r in budget))
        if not designs:raise ValueError('No qualified area-difference pairs')
        fig,ax=plt.subplots(figsize=(11,6));x=np.arange(len(designs));positive=np.zeros(len(x));negative=np.zeros(len(x))
        for key,label,color in [('write_completion_ANDs','Stored-data completion ANDs','#4477aa'),('completion_joins','Completion joins','#228833'),('dedicated_loads','Dedicated loads','#ee7733'),('other_active_cells','Other active cells','#999999')]:
            values=np.array([next(r['difference_mm2'] for r in budget if r['design']==d and r['component']==key) for d in designs])
            bottom=np.where(values>=0,positive,negative);ax.bar(x,values,.5,bottom=bottom,label=label,color=color)
            positive+=np.maximum(values,0);negative+=np.minimum(values,0)
        ax.scatter(x,positive+negative,marker='D',color='black',s=45,label='Net difference',zorder=4)
        ax.axhline(0,color='black',lw=.8);ax.set_xticks(x,designs);ax.set_ylabel('FlaxC direct − Balsa DR active area (mm²)')
        ax.set_title('Where the remaining area difference sits');ax.legend(frameon=False,ncol=2,fontsize=9)
        ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
        fig.text(.5,.025,'Disjoint native inventory groups in qualified designs; current costs, not predicted optimization savings.\nPositive = FlaxC direct has more area. Interface, indication and mapping choices differ.',ha='center',fontsize=9)
        fig.tight_layout(rect=(0,.1,1,1));save(fig,'04_residual_area_components')


if __name__=='__main__':main()

#!/usr/bin/env python3
"""Presentation figures from independently collected corrected-reference data."""
import argparse
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

BACKENDS=['balsa-bundled-data','balsa-dual-rail','flaxc']
LABELS=['Balsa bundled','Balsa DR','FlaxC DR']
COLORS=['#4477aa','#228833','#cc6677']
GOOD='VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION'


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('results',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    data=json.loads(a.results.read_text());rows=data['rows'];names=list(dict.fromkeys(r['design'] for r in rows))
    by={(r['design'],r['backend']):r for r in rows};a.output.mkdir(parents=True,exist_ok=False)
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    def save(fig,name):
        for ext in ['png','svg','pdf']:
            path=a.output/(name+'.'+ext);fig.savefig(path,dpi=200)
            if ext=='svg':path.write_text('\n'.join(line.rstrip() for line in path.read_text().splitlines())+'\n')
        plt.close(fig)
    for field,title,label,filename in [
        ('area_mm2','Corrected reference: active cell area','Active area (mm²; logarithmic scale)','01_active_area'),
        ('power_uw','Corrected reference: explicit-workload power','Modeled power (µW; logarithmic scale)','02_modeled_power')]:
        fig,ax=plt.subplots(figsize=(13,5.7));x=np.arange(len(names));width=.25
        for j,(backend,color) in enumerate(zip(BACKENDS,COLORS)):
            values=[by[n,backend].get(field,np.nan) if by[n,backend]['status']==GOOD else np.nan for n in names]
            ax.bar(x+(j-1)*width,values,width,color=color,label=LABELS[j])
        ax.set_yscale('log');ax.set_ylabel(label);ax.set_xticks(x,names,rotation=28,ha='right');ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
        ax.set_title(title);ax.legend(frameon=False,ncol=3)
        fig.text(.5,.025,'Only fully qualified rows are plotted; missing bars are not zero. Clamped SDF accepted; power is library/RC modeled.\nPreset architectures differ. Policies, placement, density and workloads changed from the historical reference; not isolated compiler rankings.',ha='center',fontsize=9)
        fig.tight_layout(rect=(0,.13,1,1));save(fig,filename)
    fig,ax=plt.subplots(figsize=(10,1.4+len(names)*.44));ax.axis('off')
    texts=[];fills=[]
    for n in names:
        line=[];colors=[]
        for b in BACKENDS:
            status=by[n,b]['status']
            text='PASS' if status==GOOD else 'POWER REJECTED' if status=='POWER_WORKLOAD_FAILED' else 'FAILED' if status=='PHYSICAL_FAILED' else status
            line.append(text);colors.append('#d6f0da' if status==GOOD else '#ffe6af' if status=='POWER_WORKLOAD_FAILED' else '#f8d7da' if status=='PHYSICAL_FAILED' else '#e5e7eb')
        texts.append(line);fills.append(colors)
    table=ax.table(cellText=texts,rowLabels=names,colLabels=LABELS,cellColours=fills,loc='center',cellLoc='center')
    table.auto_set_font_size(False);table.set_fontsize(10);table.scale(1,1.55)
    ax.set_title('Corrected reference qualification',pad=20)
    fig.text(.5,.02,'PASS = full functional/native/three-corner checks + checked explicit nominal activity/power + known dummy-load inputs.\nFinite tests, clamping accepted; not analog, bending, full timing-model or physical signoff.',ha='center',fontsize=9)
    fig.tight_layout(rect=(.15,.1,1,.98));save(fig,'03_qualification')
    if all('delay_area_mm2' in r for r in rows if r['status']==GOOD):
        fig,axes=plt.subplots(3,1,figsize=(13,8),sharex=True,sharey=True)
        x=np.arange(len(names))
        for ax,backend,label in zip(axes,BACKENDS,LABELS):
            values=[]
            for n in names:
                r=by[n,backend]
                if r['status']!=GOOD:values.append((np.nan,np.nan,np.nan));continue
                load=r['load_area_mm2']/r['area_mm2']*100
                delay=r['delay_area_mm2']/r['area_mm2']*100
                values.append((100-load-delay,load,delay))
            bottom=np.zeros(len(names))
            for j,(part,color) in enumerate(zip(['Other active cells','Dedicated loads','Protected delay cells'],['#8298ab','#41b6a6','#e3b44a'])):
                heights=np.array([v[j] for v in values]);ax.bar(x,heights,bottom=bottom,color=color,label=part);bottom+=heights
            ax.set_ylabel(label+'\nArea share (%)');ax.set_ylim(0,100);ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
        axes[0].set_title('Corrected reference: physical area composition')
        axes[0].legend(frameon=False,ncol=3,loc='lower center',bbox_to_anchor=(.5,1.15))
        axes[-1].set_xticks(x,names,rotation=28)
        axes[-1].set_xlim(-.8,len(names)-.2)
        for tick in axes[-1].get_xticklabels():tick.set_ha('right')
        fig.text(.5,.025,'Missing bars are not zero: only qualified rows are shown. Loads satisfy library limits; delays are the bundled target margin.\nOther cells include computational/completion logic, storage, ordinary buffers and ties. Shares are not removable-area estimates.',ha='center',fontsize=9)
        fig.tight_layout(rect=(0,.10,1,.98));save(fig,'04_area_composition')


if __name__=='__main__':main()

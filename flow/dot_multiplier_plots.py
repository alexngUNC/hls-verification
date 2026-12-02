#!/usr/bin/env python3
"""Presentation figures for qualified dot-product architecture controls."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from source_copy_publish import GOOD


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('results', type=Path)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    rows = json.loads(a.results.read_text())['rows']
    a.output.mkdir(parents=True, exist_ok=False)
    labels = {'balsa-bundled-data':'Balsa bundled', 'balsa-dual-rail':'Balsa DR', 'flaxc':'FlaxC DR'}
    profiles = {'iterative':'iterative', 'native-multiply':'native multiply', 'unrolled-multiply':'expanded multiply'}
    rows = sorted(rows, key=lambda r: (list(labels).index(r['backend']), r['profile']!='iterative'))
    colors = {'balsa-bundled-data':'#4477aa', 'balsa-dual-rail':'#228833', 'flaxc':'#cc6677'}
    names = [labels[r['backend']]+'\n'+profiles[r['profile']] for r in rows]
    plt.rcParams.update({'font.size':10, 'axes.spines.top':False, 'axes.spines.right':False})
    footer = ('Whole-circuit cell area and nominal library/RC modeled power; 64 measured dot products after 3 warmups.\n'
              'Finite routed tests with negative-delay clamping; indication/interfaces differ. Not timing/bending signoff.')
    def save(fig, name):
        for ext in ['png','svg','pdf']:
            file = a.output/(name+'.'+ext)
            fig.savefig(file,dpi=180)
            if ext=='svg':
                file.write_text('\n'.join(line.rstrip() for line in file.read_text().splitlines())+'\n')
        plt.close(fig)
    fig, axes = plt.subplots(1,2,figsize=(14,6))
    for ax,field,title,unit in zip(axes,['area_mm2','power_uw'],['Routed active cell area','Covered-workload modeled power'],['mm²','µW']):
        values=[r[field] if r['status']==GOOD else np.nan for r in rows]
        bars=ax.bar(np.arange(len(rows)),values,color=[colors[r['backend']] for r in rows],edgecolor='white')
        for bar,r,value in zip(bars,rows,values):
            if r['profile']=='iterative':bar.set_hatch('///')
            if r['status']==GOOD:ax.annotate(f'{value:.3f}',(bar.get_x()+bar.get_width()/2,value),ha='center',va='bottom',fontsize=9)
        for i,r in enumerate(rows):
            if r['status']!=GOOD:ax.text(i,.05,'DRC\nrejected',transform=ax.get_xaxis_transform(),ha='center',color='#aa2222',fontsize=10)
        ax.set_xticks(np.arange(len(rows)),names,rotation=18,ha='right');ax.set_title(title);ax.set_ylabel(unit)
        ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True);ax.margins(y=.15)
    fig.suptitle('Dot product: changing the supplied Balsa multiplier architecture')
    fig.text(.5,.02,footer+'\nHatching = iterative. Missing bars are unqualified, not zero.',ha='center',fontsize=9)
    fig.tight_layout(rect=(0,.16,1,.94));save(fig,'01_area_power')
    categories = list(dict.fromkeys(k for r in rows for k in r.get('area_partition',{}).get('groups',{})))
    fig,ax=plt.subplots(figsize=(13,7));bottom=np.zeros(len(rows))
    palette=plt.get_cmap('tab10')
    for i,category in enumerate(categories):
        values=np.array([r.get('area_partition',{}).get('groups',{}).get(category,{}).get('area_mm2',0) if r['status']==GOOD else np.nan for r in rows])
        ax.bar(np.arange(len(rows)),values,bottom=bottom,label=category,color=palette(i))
        bottom+=np.nan_to_num(values)
    ax.set_xticks(np.arange(len(rows)),names,rotation=15,ha='right');ax.set_ylabel('Active cell area (mm²)')
    ax.set_title('Disjoint native area inventory: where the implementation costs sit')
    for i,r in enumerate(rows):
        if r['status']!=GOOD:ax.text(i,.05,'DRC\nrejected',transform=ax.get_xaxis_transform(),ha='center',color='#aa2222',fontsize=10)
    ax.legend(frameon=False,fontsize=8,loc='upper left',bbox_to_anchor=(1.01,1))
    ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
    fig.text(.5,.025,'Categories partition each native inventory; backend categories have different protocol boundaries.\nCurrent component costs are not predicted optimization savings. '+footer.split('\n')[1],ha='center',fontsize=9)
    fig.tight_layout(rect=(0,.14,1,1));save(fig,'02_area_partition')


if __name__=='__main__':
    main()

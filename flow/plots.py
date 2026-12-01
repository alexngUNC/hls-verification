#!/usr/bin/env python3
"""Static plots from validated published measurements; never launches EDA."""
import argparse
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

BACKENDS=['balsa-bundled-data','balsa-dual-rail','flaxc']
LABELS=['Balsa\nbundled data','Balsa\ndual rail','FlaxC']
COLORS=['#277da1','#f8961e','#43aa8b']


def circuit_axes(count):
    # Keep a growing study readable rather than producing an eleven-panel strip.
    columns=min(count,3)
    rows=(count+columns-1)//columns
    fig,axes=plt.subplots(rows,columns,figsize=(5*columns,4.7*rows),squeeze=False)
    flat=list(axes.flat)
    for ax in flat[count:]:ax.set_visible(False)
    return fig,flat[:count]


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('results',type=Path);a=p.parse_args()
    d=json.loads((a.results/'comparison.json').read_text());rows=d['rows'];designs=sorted(set(r['design'] for r in rows if r.get('area_mm2') is not None))
    if not designs:raise SystemExit('No qualified measurements to plot')
    out=a.results/'plots';out.mkdir(exist_ok=True)
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    for name,field,title,unit in [('01_active_area','area_mm2','Routed active-cell area','mm²'),('02_average_power','total_power_uw','Estimated workload-average power','µW'),('04_modeled_energy','modeled_energy_nj_per_operation','Modeled energy per operation','nJ/op')]:
        fig,axes=circuit_axes(len(designs))
        for ax,design in zip(axes,designs):
            for i,backend in enumerate(BACKENDS):
                row=next(r for r in rows if r['design']==design and r['backend']==backend);value=row.get(field)
                if value is None:ax.text(i,0.02,'Not ready',ha='center',rotation=90,transform=ax.get_xaxis_transform())
                else:
                    ax.bar(i,value,color=COLORS[i],width=.62)
                    ax.annotate(format(value,'.4g'),(i,value),xytext=(0,5),textcoords='offset points',ha='center')
            ax.set_xticks(range(3),LABELS);ax.set_title(design);ax.set_ylabel(unit);ax.set_ylim(bottom=0);ax.margins(y=.2);ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
        fig.suptitle(title)
        fig.text(.5,.025,'Clamped SDF assumed acceptable · Same nominal PDK/corner · Quadratic/cubic/dot architectures differ',ha='center',fontsize=9)
        fig.tight_layout(rect=(0,.07,1,.93))
        for ext in ('png','svg','pdf'):fig.savefig(out/(name+'.'+ext),dpi=180)
        plt.close(fig)
    fig,axes=circuit_axes(len(designs))
    for ax,design in zip(axes,designs):
        for i,backend in enumerate(BACKENDS):
            row=next(r for r in rows if r['design']==design and r['backend']==backend)
            if row.get('active_cells') is None:continue
            pad=row['dedicated_load_cells'];delay=row['preserved_delay_cells'];tie=row['tie_cells'];rest=row['active_cells']-pad-delay-tie
            bottom=0
            for value,label,color in [(rest,'Logic, buffers, reset','#277da1'),(pad,'Dedicated loads','#f8961e'),(delay,'Protected delays','#90be6d'),(tie,'Ties','#777777')]:
                ax.bar(i,value,bottom=bottom,color=color,label=label if i==0 else None);bottom+=value
            ax.annotate(str(row['active_cells']),(i,bottom),xytext=(0,4),textcoords='offset points',ha='center')
        ax.set_xticks(range(3),LABELS);ax.set_title(design);ax.set_ylabel('Active cells');ax.set_ylim(bottom=0);ax.margins(y=.2);ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
    axes[0].legend(fontsize=8)
    fig.suptitle('Cell-count breakdown (physical fillers excluded)')
    fig.tight_layout(rect=(0,0,1,.94))
    for ext in ('png','svg','pdf'):fig.savefig(out/('03_cell_counts.'+ext),dpi=180)
    plt.close(fig)


    diagnostic=a.results/'path-diagnostics'
    files=[diagnostic/(b+'.json') for b in BACKENDS if (diagnostic/(b+'.json')).exists()]
    if files:
        fig,ax=plt.subplots(figsize=(10,5));width=.75/len(files)
        for j,path in enumerate(files):
            data=json.loads(path.read_text());backend=path.stem;rows=data['rows'];index=BACKENDS.index(backend)
            xs=[r['leaf']-.375+width*(j+.5) for r in rows]
            med=[r['median_ns']/1000 for r in rows]
            errors=[[r['median_ns']/1000-r['min_ns']/1000 for r in rows],[r['max_ns']/1000-r['median_ns']/1000 for r in rows]]
            ax.bar(xs,med,width=width,color=COLORS[index],label=LABELS[index].replace('\n',' '),yerr=errors,capsize=2)
        ax.set_xticks(range(1,9),['1\n1 compare','2\n3 compares','3\n4 compares','4\n4 compares','5\n3 compares','6\n4 compares','7\n5 compares','8\n5 compares'])
        ax.set_ylabel('Clamped-model request-to-valid time (µs)')
        ax.set_title('Decision-tree path diversity — diagnostic, not qualified chip delay')
        ax.set_ylim(bottom=0);ax.legend();ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
        fig.text(.5,.025,'Median and min–max over verified cases · Includes supplier response · No bending model or synchronous baseline',ha='center',fontsize=8)
        fig.tight_layout(rect=(0,.05,1,1))
        for ext in ('png','svg','pdf'):fig.savefig(out/('05_path_model_DIAGNOSTIC.'+ext),dpi=180)
        plt.close(fig)


    checks=a.results/'physical-checks.json'
    if checks.exists():
        from matplotlib.colors import ListedColormap
        rows=json.loads(checks.read_text())['rows']
        fields=['native_drc','connectivity','electrical','routed_typical','routed_slow','routed_fast','power']
        codes={'PENDING':0,'FAIL':1,'PASS':2,'ESTIMATED':3}
        matrix=[[codes[r[k]] for k in fields] for r in rows]
        fig,ax=plt.subplots(figsize=(12,max(5,len(rows)*.35+1.5)))
        ax.imshow(matrix,cmap=ListedColormap(['#d5d9de','#d97a7a','#95caa6','#8bb9d6']),vmin=0,vmax=3,aspect='auto')
        short={'balsa-bundled-data':'Balsa BD','balsa-dual-rail':'Balsa DR','flaxc':'FlaxC'}
        ax.set_yticks(range(len(rows)),[r['design']+' / '+short[r['backend']] for r in rows])
        ax.set_xticks(range(len(fields)),['Native DRC','Connectivity','Loads / slew / cap','Typical replay','Slow replay','Fast replay','Workload power'])
        ax.tick_params(axis='both',length=0,labelsize=8)
        for i,row in enumerate(rows):
            for j,key in enumerate(fields):ax.text(j,i,'MODEL' if row[key]=='ESTIMATED' else row[key],ha='center',va='center',fontsize=8)
        ax.set_title('Native physical checks and three-corner functional replay',pad=12)
        fig.text(.5,.02,'Clamping assumed acceptable · Power is estimated · Calibre/analog signoff not established for these new layouts',ha='center',fontsize=9)
        fig.tight_layout(rect=(0,.05,1,1))
        for ext in ('png','svg','pdf'):fig.savefig(out/('06_physical_checks.'+ext),dpi=180)
        plt.close(fig)

    causal=a.results/'flow-differences-evidence.json'
    if causal.exists():
        evidence=json.loads(causal.read_text())
        from execution import sha
        if evidence['comparison_sha256']!=sha(a.results/'comparison.json'):
            raise ValueError('Run explain.py again: area-driver evidence belongs to another comparison')
        categories=[('C-element mapped gates','#845ec2'),('Storage mapped gates','#00a6a6'),
                    ('Other logic/buffers','#277da1'),('Dedicated loads','#f8961e'),
                    ('Protected delays','#90be6d'),('Genus loop-named buffers','#d65d71'),('Ties','#777777')]
        fig,axes=circuit_axes(len(designs))
        for ax,design in zip(axes,designs):
            for i,backend in enumerate(BACKENDS):
                groups=evidence['implementations'][design+'/'+backend].get('groups')
                if not groups:continue
                bottom=0
                for name,color in categories:
                    value=groups.get(name,{}).get('area_mm2',0)
                    ax.bar(i,value,bottom=bottom,color=color,label=name if i==0 else None)
                    bottom+=value
            ax.set_xticks(range(3),LABELS);ax.set_title(design);ax.set_ylabel('Active-cell area (mm²)')
            ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True);ax.set_ylim(bottom=0)
        handles,labels=axes[0].get_legend_handles_labels()
        fig.legend(handles,labels,loc='lower center',ncol=3,fontsize=8)
        fig.suptitle('Measured area drivers: logic, state, C-elements and physical-flow overhead')
        fig.tight_layout(rect=(0,.06,1,.96))
        for ext in ('png','svg','pdf'):fig.savefig(out/('07_area_drivers.'+ext),dpi=180)
        plt.close(fig)


if __name__=='__main__':main()

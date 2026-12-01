#!/usr/bin/env python3
"""Small public interface to the maintained, evidence-gated HLS flow."""
import argparse
import datetime
import html
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import uuid

ROOT = Path(__file__).resolve().parents[1]
FLOW = ROOT/'flow'
sys.path.insert(0,str(FLOW))
from execution import sha
from verify import fixtures
from timing import StageTimings, requested_stages, duration, invocation_id, utc_now
sys.path.insert(0,str(Path(__file__).resolve().parent))
from terminal_ui import Terminal, LABELS

BACKENDS = ('balsa-bundled-data','balsa-dual-rail','flaxc')


def registry():
    data={}
    for file in sorted((ROOT/'designs').glob('*/design.json')):
        data[file.parent.name]=json.loads(file.read_text())
    return data


def flows(values):
    if 'all' in values:
        if values!=['all']:raise ValueError('Use all alone, or name individual flows')
        return list(BACKENDS)
    return list(dict.fromkeys(values))


def git_pin(path):
    return subprocess.check_output(['git','-C',str(path),'rev-parse','HEAD'],text=True,stderr=subprocess.DEVNULL).strip()


def requirements(backends,through,design=None):
    checks=[]
    def check(name,ok,detail):checks.append({'name':name,'ok':bool(ok),'detail':str(detail)})
    check('Python >=3.11',sys.version_info>=(3,11),sys.version.split()[0])
    check('Linux resource controls',sys.platform.startswith('linux') and hasattr(os,'sched_setaffinity'),sys.platform)
    pins=json.loads((ROOT/'toolchains.lock.json').read_text())
    for name in ('balsa','async-hls'):
        needed=(name=='balsa' and any(b!='flaxc' for b in backends)) or (name=='async-hls' and 'flaxc' in backends)
        if not needed:continue
        try:actual=git_pin(ROOT/'third_party'/name)
        except subprocess.CalledProcessError:actual='missing; run git submodule update --init --recursive'
        check(name+' source pin',actual==pins[name]['commit'],actual)
        for item in pins[name].get('patches',[]):
            file=ROOT/item['path']
            check(name+' build patch',file.is_file() and sha(file)==item['sha256'],item['path'])
    tools=['xrun']
    if any(b!='flaxc' for b in backends):tools+=['balsa-c','balsa-netlist','balsa-config']
    for tool in tools:
        found=shutil.which(tool);check(tool,found is not None,found or 'not in PATH; load modules/configure local tools')
    if 'flaxc' in backends:
        compiler=Path(os.environ.get('FLAXC',ROOT/'build/flaxc/flaxc'))
        check('flaxc',compiler.is_file() and os.access(compiler,os.X_OK),compiler)
    if through!='verify':
        for tool in ('genus','innovus'):
            found=shutil.which(tool);check(tool,found is not None,found or 'not in PATH')
        pdk=Path(os.environ.get('FLX_PDK','/missing-pdk'))
        for rel in ['std_cells/G3SC_T5_v1.0.1/verilog/G3SC_T5.v',
                    'routing_kit/4lm_vhvh-w1p4_v1.0.1/qrcTechFile/qrcTechFile']:
            check('PDK '+rel,(pdk/rel).is_file(),pdk/rel)
        for corner in ['typ_nom_1p50v_25c','slo_max_1p35v_-10c','fas_min_1p65v_55c']:
            # Library filenames vary slightly; the common flow checks exact views.
            libdir=pdk/'std_cells/G3SC_T5_v1.0.1/liberty'
            check('Liberty '+corner,any(libdir.glob('*'+corner+'*')),libdir)
        stream=Path(os.environ.get('FLX_STREAM_MAP','/missing-stream-map'))
        check('stream map',stream.is_file(),stream)
    data=registry()
    for name,d in data.items():
        if design and name!=design:continue
        try:
            rows=json.loads((ROOT/d['vectors']).read_text());fixtures(d,rows)
            for key in ('balsa_source','flaxc_source'):
                if not (ROOT/d[key]).is_file():raise ValueError('Missing '+d[key])
            check(name+' oracle/fixtures',True,str(len(rows))+' expected results independently recomputed')
        except (OSError,ValueError,AssertionError,KeyError) as exc:check(name+' oracle/fixtures',False,exc)
    return checks


def show_checks(checks, terminal=None, verbose=True):
    terminal=terminal or Terminal()
    passed=all(c['ok'] for c in checks)
    terminal.heading('Prerequisites')
    if verbose or not passed:
        terminal.table(['Check','Status','Details'],[
            [c['name'],'READY' if c['ok'] else 'FAIL',c['detail']]
            for c in checks if verbose or not c['ok']
        ])
    terminal.line(terminal.status('READY' if passed else 'FAIL')+f"  {sum(c['ok'] for c in checks)}/{len(checks)} checks satisfied")
    terminal.line(terminal.paint('Tool availability checked; licenses are confirmed by actual execution.', '2'))
    return passed


def read_json(file):
    return json.loads(file.read_text()) if file.exists() else None


def summarize(run,backend,code):
    config=read_json(run/'configuration.json') or {}
    structural=read_json(run/'verification/abstract/evidence.json')
    audit=read_json(run/'out/electrical.json')
    corners={c:read_json(run/'verification'/('route-'+c)/'evidence.json') for c in ('typical','slow','fast')}
    activity=read_json(run/'verification/route-typical-activity/evidence.json')
    power=read_json(run/'power/evidence.json')
    log=run/'verification/abstract/console.log'
    events=re.findall(r'^EVENT (\d+) ([\d.]+) ([\d.]+) ([\d.]+)$',log.read_text(),re.M)[:3] if log.exists() else []
    return {'backend':backend,'exit_code':code,'source_generated':(run/'configuration.json').exists(),
            'source_variant':Path(config['source_override']).name if config.get('source_override') else 'preset',
            'source_sha256':config.get('source_sha256'),'initial_utilization':config.get('initial_utilization'),
            'flaxc_eval_style':config.get('flaxc_eval_style','dr') if backend=='flaxc' else None,
            'structural':'PASS' if structural and structural['status']=='PASS' else 'FAIL' if structural else 'NOT RUN',
            'transactions':structural['transactions'] if structural else None,
            'native_physical':'PASS' if audit and audit['accepted_for_requested_purpose'] else 'FAIL' if audit else 'NOT RUN',
            'routed':{c:x['status'] if x else 'NOT RUN' for c,x in corners.items()},
            'activity':activity['status'] if activity else 'NOT RUN',
            'power':'ESTIMATED' if power else 'NOT RUN',
            'power_uw':power['values']['total_w']*1e6 if power else None,
            'first_events_ns':[{'transaction':int(i),'start':float(start),'valid':float(valid),'complete':float(end)} for i,start,valid,end in events],
            'first_expected':structural['expected'][:3] if structural and 'expected' in structural else [],
            'waveforms':[str(p.relative_to(run.parent.parent)) for p in [run/'verification/abstract/waveforms.vcd',run/'verification/route-typical-activity/activity.vcd'] if p.exists()],
            'run':str(run)}


def write_summary(batch,summary):
    (batch/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if summary.get('timing'):
        history=batch/'invocations';history.mkdir(exist_ok=True)
        (history/(summary['timing']['invocation_id']+'.json')).write_text(json.dumps(summary,indent=2)+'\n')
    lines=['# Demo result','',summary['status'],'',
           'Design: '+summary['design']+'; requested stage: '+summary['through']+'.',
           'Timing policy: '+summary['timing_model']+'. Power is modeled; this is not analog/timing/bending signoff.',
           'Feedback handoff policy: '+summary.get('feedback_policy','legacy')+'. Placement: '+summary.get('placement_policy','hierarchy-guides')+'. Loading: '+summary.get('load_policy','incremental')+'.','',
           '| Flow | Structural | Native physical | Typical /slow /fast routed | Power |',
           '| --- | --- | --- | --- | --- |']
    for r in summary['results']:
        lines.append('| '+' | '.join([r['backend'],r['structural'],r['native_physical'],' / '.join(r['routed'].values()),r['power']+(f" ({r['power_uw']:.3f} µW)" if r['power_uw'] is not None else '')])+' |')
    lines+=['','Sources and initial utilization: '+', '.join(r['backend']+' = '+r.get('source_variant','preset')+' / '+str(r.get('initial_utilization','unknown'))+(' / eval '+r['flaxc_eval_style'] if r.get('flaxc_eval_style') else '') for r in summary['results'])+'.',
            '', 'Structural PASS means exact expected values/count/order plus protocol, stability, illegal/unknown rail and timeout checks. Routed PASS additionally requires complete SDF/available timing-check annotation and no detected timing violations. Finite tests are not formal proof.','',
            'NOT RUN is not a pass. Compile/netlist generation alone is not a functional result.']
    if summary.get('timing'):
        t=summary['timing']
        lines+=['','## Wall-clock runtime','',
                'This invocation: **'+duration(t['elapsed_wall_seconds'])+'**. Preflight/run setup: '+duration(t['setup_wall_seconds'])+'. Report checks: '+duration(t['report_checks_wall_seconds'])+'.',
                'Invocation ID: `'+t['invocation_id']+'`. Native core limit: '+str(t['cpu_limit'])+'.',
                '', '| Flow | Stage | Execution | This invocation | Earlier tool run |',
                '| --- | --- | --- | ---: | ---: |']
        for r in summary['results']:
            ft=r.get('timing')
            if not ft:continue
            for s in ft['stages']:
                lines.append('| '+' | '.join([r['backend'],s['label'],s['status'],duration(s['elapsed_wall_seconds']),duration(s.get('prior_tool_wall_seconds'))])+' |')
            lines.append('| '+r['backend']+' | **Flow total** | | **'+duration(ft['elapsed_wall_seconds'])+'** | |')
        lines+=['','REUSED means the stage did not rerun its tool; this invocation measures its lookup/validation overhead. Earlier tool times come from saved execution records and are not added to this invocation. A dash means unavailable or not run, not zero. Older source-generation timings may be unavailable.',
                'Stage elapsed includes wrapper startup/checking; flow and invocation totals include additional orchestration overhead. Total is measured from demo entry, after shell/site configuration, through final report assembly. The current core limit applies to this invocation; earlier tool runs may have used other limits, recorded in their execution sidecars. Wall time includes I/O, license waits and shared-server contention; it is neither CPU time nor simulated circuit delay. Each invocation is preserved under invocations/.']
    lines+=['','## Waveforms','']
    for r in summary['results']:
        for wave in r['waveforms']:lines.append('- `simvision "'+wave+'"` (run this from this demo directory).')
        if r.get('first_events_ns'):
            lines.append('- '+r['backend']+' first transactions, ns: '+', '.join(str(e['transaction'])+': valid '+str(e['valid'])+', complete '+str(e['complete']) for e in r['first_events_ns'])+'. Expected outputs: '+str(r.get('first_expected',[]))+'.')
    lines+=['','See the repository docs/WAVEFORMS.md for signals and handshake interpretation. Individual pipeline logs/evidence are in each flow directory.']
    (batch/'SUMMARY.md').write_text('\n'.join(lines)+'\n')
    (batch/'index.html').write_text('<!doctype html><meta charset="utf-8"><title>HLS demo result</title><style>body{max-width:1000px;margin:2rem auto;font:16px system-ui}pre{white-space:pre-wrap}</style><h1>HLS demo result</h1><pre>'+html.escape('\n'.join(lines))+'</pre>')


def demo(a):
    start=time.perf_counter();started_at=utc_now();timing_id=invocation_id()
    terminal=Terminal(a.color)
    backends=flows(a.flows);data=registry()
    if a.flaxc_source and 'flaxc' not in backends:raise ValueError('--flaxc-source requires the flaxc flow')
    if a.balsa_source and not any(b!='flaxc' for b in backends):raise ValueError('--balsa-source requires a Balsa flow')
    if a.flaxc_eval_style!='dr' and 'flaxc' not in backends:raise ValueError('--flaxc-eval-style requires the flaxc flow')
    if a.design not in data:raise ValueError('Unknown preset; run scripts/demo --list')
    terminal.heading('HLS verification demo')
    terminal.line(f"  Design  {a.design}    Stage  {a.through}    Flows  {len(backends)}    Core limit  {a.cpus}")
    terminal.line('  Feedback handoff policy  '+a.feedback_policy)
    terminal.line('  Placement policy         '+a.placement_policy)
    terminal.line('  Load policy              '+a.load_policy)
    if 'flaxc' in backends:terminal.line('  FlaxC evaluation style   '+a.flaxc_eval_style)
    if not show_checks(requirements(backends,a.through,a.design),terminal,verbose=False):return 2
    run_id=a.run_id or datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:6]
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*',run_id):raise ValueError('Invalid run ID')
    batch=ROOT/'runs/demos'/run_id
    if batch.exists() and not a.resume:raise ValueError('Run exists; choose a new ID or --resume')
    if a.resume and not batch.exists():raise ValueError('Cannot resume a nonexistent run')
    d=data[a.design]
    contract={'design':a.design,'backends':backends,'timing_model':a.timing_model,'utilization':a.utilization,
              'design_sha256':sha(ROOT/'designs'/a.design/'design.json'),
              'source_hashes':{d[k]:sha(ROOT/d[k]) for k in ('balsa_source','flaxc_source','vectors')},
              'compiler_pins':json.loads((ROOT/'toolchains.lock.json').read_text())}
    if a.feedback_policy != 'legacy':contract['feedback_policy']=a.feedback_policy
    if a.flaxc_eval_style!='dr':contract['flaxc_eval_style']=a.flaxc_eval_style
    if a.placement_policy!='hierarchy-guides':contract['placement_policy']=a.placement_policy
    if a.load_policy!='incremental':contract['load_policy']=a.load_policy
    if a.flaxc_source:
        override=a.flaxc_source.resolve()
        contract['flaxc_source_override']={'path':str(override),'sha256':sha(override)}
    if a.balsa_source:
        override=a.balsa_source.resolve()
        contract['balsa_source_override']={'path':str(override),'sha256':sha(override)}
    if a.resume and read_json(batch/'manifest.json')!=contract:raise ValueError('Inputs/configuration changed; choose a fresh run')
    batch.mkdir(parents=True,exist_ok=True)
    (batch/'manifest.json').write_text(json.dumps(contract,indent=2)+'\n')
    (batch/'batch-designs.json').write_text(json.dumps({'designs':[a.design]})+'\n')
    # Keep the registry next to low-level tools for their existing CLI contract.
    # Manifests under designs/ are authoritative; check rather than silently rewrite.
    if json.loads((FLOW/'designs.json').read_text())!=data:raise ValueError('Registry index is stale; run scripts/register')
    results=[];env=dict(os.environ,HLS_VERIFY_ROOT=str(ROOT))
    setup_seconds=time.perf_counter()-start
    report_seconds=None
    def timed_summary(status):
        return {'design':a.design,'through':a.through,'timing_model':a.timing_model,'feedback_policy':a.feedback_policy,'placement_policy':a.placement_policy,'load_policy':a.load_policy,'status':status,'results':results,
                'timing':{'invocation_id':timing_id,'started_at':started_at,
                          'finished_at':utc_now() if status!='IN PROGRESS' else None,
                          'elapsed_wall_seconds':time.perf_counter()-start,'setup_wall_seconds':setup_seconds,
                          'report_checks_wall_seconds':report_seconds,'cpu_limit':a.cpus}}
    stage={'verify':'verify','apr':'apr','power':'measure'}[a.through]
    terminal.heading('Running flows')
    for index,backend in enumerate(backends,1):
        flow_start=time.perf_counter()
        run=batch/a.design/backend;code=0
        generation=StageTimings(batch/'timing'/timing_id/(backend+'-generation.json'))
        label=LABELS.get(backend,backend)
        terminal.line(terminal.paint(f'[{index}/{len(backends)}] {label}', '1;36'))
        terminal.line(terminal.paint('      Logs: '+str(run), '2'))
        reused=run.exists()
        with generation.stage('generation',reused=reused,execution_record=run/'prepare.execution.json') as record:
            if not reused:
                args=['--flaxc',os.environ.get('FLAXC',str(ROOT/'build/flaxc/flaxc'))] if backend=='flaxc' else ['--balsa-repo',str(ROOT/'third_party/balsa')]
                if backend=='flaxc' and a.flaxc_source:args+=['--flaxc-source',str(a.flaxc_source.resolve())]
                if backend=='flaxc':args+=['--flaxc-eval-style',a.flaxc_eval_style]
                if backend!='flaxc' and a.balsa_source:args+=['--balsa-source',str(a.balsa_source.resolve())]
                cmd=[sys.executable,str(FLOW/'prepare.py'),a.design,backend,'--run',str(run),'--purpose','metrics' if a.timing_model=='clamped' else 'strict','--utilization',str(a.utilization),'--feedback-policy',a.feedback_policy,'--placement-policy',a.placement_policy,'--load-policy',a.load_policy]+args
                run.parent.mkdir(parents=True,exist_ok=True)
                # The preparer owns creation of its run directory; place its console
                # log alongside it so partial compile failures remain reviewable.
                with (run.parent/(backend+'-prepare.log')).open('w') as log:
                    code=subprocess.run(cmd,env=env,stdout=log,stderr=subprocess.STDOUT).returncode
            if code or not (run/'configuration.json').exists():record['status']='FAILED'
        if not reused and run.exists():
            (run/'prepare.execution.json').write_text(json.dumps({'elapsed_wall_seconds':generation.stages[0]['elapsed_wall_seconds'],'exit_code':code})+'\n')
        if code==0:
            cmd=[sys.executable,str(FLOW/'pipeline.py'),str(run),'--through',stage,'--cpus',str(a.cpus),'--timing-id',timing_id]
            if a.waves:cmd+=['--waves']
            with (run/'pipeline.log').open('a') as log:
                code=subprocess.run(cmd,env=env,stdout=log,stderr=subprocess.STDOUT).returncode
        result=summarize(run,backend,code)
        pipeline_time=read_json(run/'timing'/(timing_id+'.json'))
        recorded={s['stage']:s for s in generation.stages+(pipeline_time['stages'] if pipeline_time else [])}
        stages=[]
        for key,label in requested_stages(a.through):
            s=dict(recorded.get(key,{'stage':key,'status':'NOT RUN','elapsed_wall_seconds':None,'prior_tool_wall_seconds':None}))
            s['label']=label;stages.append(s)
        result['timing']={'elapsed_wall_seconds':time.perf_counter()-flow_start,'stages':stages}
        results.append(result)
        detail=f"{result['transactions']:,} transactions checked" if result['structural']=='PASS' else 'verification did not complete'
        terminal.line('      '+terminal.status('DONE' if code==0 else 'FAIL')+'  '+detail+'  |  '+duration(result['timing']['elapsed_wall_seconds']))
        current=timed_summary('IN PROGRESS')
        write_summary(batch,current)
    passed=all(r['exit_code']==0 and r['structural']=='PASS' for r in results)
    if a.through!='verify':passed=passed and all(r['native_physical']=='PASS' for r in results)
    if a.through=='power':passed=passed and all(all(v=='PASS' for v in r['routed'].values()) and r['activity']=='PASS' and r['power']=='ESTIMATED' for r in results)
    if a.through=='power':
        reporting_start=time.perf_counter()
        for script in ('report.py','physical_status.py'):
            cmd=[sys.executable,str(FLOW/script),str(batch),'--output',str(batch/'reports')]
            if script=='report.py':cmd+=['--design',a.design]
            with (batch/(script+'.log')).open('w') as log:
                if subprocess.run(cmd,env=env,stdout=log,stderr=subprocess.STDOUT).returncode:passed=False
        published=read_json(batch/'reports/comparison.json')
        if not published or any(r['status']!='VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION' for r in published['rows'] if r['backend'] in backends):passed=False
        report_seconds=time.perf_counter()-reporting_start
    status={'verify':'PASS: STRUCTURAL VERIFICATION','apr':'PASS: APR CHECKS ONLY; ROUTED/POWER NOT RUN','power':'PASS: ROUTED VERIFICATION; POWER ESTIMATED'}[a.through] if passed else 'FAIL: inspect retained logs/evidence'
    current=timed_summary(status);write_summary(batch,current)
    terminal.results(current,batch)
    return 0 if passed else 1


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    for name in ('doctor','demo'):
        p=sub.add_parser(name)
        p.add_argument('--flows',nargs='+',choices=['all',*BACKENDS],default=['all'])
        p.add_argument('--through',choices=['verify','apr','power'],default='verify')
        p.add_argument('--color',choices=['auto','always','never'],default='auto',help='ANSI colors (auto: terminals only; honors NO_COLOR)')
        if name=='doctor':p.add_argument('--design',choices=sorted(registry()))
        else:
            p.add_argument('design',nargs='?');p.add_argument('--list',action='store_true')
            p.add_argument('--cpus',type=int,choices=[1,2,3,4],default=1)
            p.add_argument('--utilization',type=float,default=.50)
            p.add_argument('--timing-model',choices=['clamped','strict'],default='clamped')
            p.add_argument('--feedback-policy',choices=['legacy','explicit-cuts'],default='legacy',help='Opt-in explicit timing cuts replacing automatic feedback buffers')
            p.add_argument('--flaxc-source',type=Path,help='Explicit source variant; retains the preset contract and oracle')
            p.add_argument('--balsa-source',type=Path,help='Explicit Balsa source variant; retains the preset contract and oracle')
            p.add_argument('--flaxc-eval-style',choices=['dr','dims'],default='dr',help='FlaxC datapath indication style; independent of physical feedback policy')
            p.add_argument('--placement-policy',choices=['hierarchy-guides','ungrouped'],default='hierarchy-guides',help='Keep historical visual hierarchy columns or remove placement-guide constraints')
            p.add_argument('--load-policy',choices=['incremental','rebuild-final','reconcile-final'],default='incremental',help='Keep early dummy loads or reconstruct only flow-owned unused-output loads after final sizing')
            p.add_argument('--waves',action='store_true');p.add_argument('--run-id');p.add_argument('--resume',action='store_true')
    a=parser.parse_args()
    try:
        if a.command=='doctor':return 0 if show_checks(requirements(flows(a.flows),a.through,a.design),Terminal(a.color)) else 2
        if a.list:
            for name,d in registry().items():print(name+': '+d['description'])
            return 0
        if not a.design:parser.error('Choose a design, or use --list')
        if not .1<=a.utilization<=.85:parser.error('Utilization must be 0.10 through 0.85')
        return demo(a)
    except (OSError,ValueError,subprocess.CalledProcessError) as exc:
        terminal=Terminal(a.color,sys.stderr)
        terminal.line(terminal.status('ERROR')+': '+str(exc));return 2


if __name__=='__main__':raise SystemExit(main())

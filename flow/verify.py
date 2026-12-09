#!/usr/bin/env python3
"""Self-check registered channel circuits before synthesis and after routing."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import random
import re
import subprocess
import tempfile
from execution import execute, sha
from feedback_audit import check_routed_cut_arcs

HERE = Path(__file__).resolve().parent
VERIFY = HERE.parent
PDK_MODELS = 'std_cells/G3SC_T5_v1.0.1/verilog/G3SC_T5.v'



def fixtures(design, rows):
    state = None
    result = []
    for row in rows:
        values = [row[p['fixture_key']] for p in design['inputs']]
        if design['oracle'] == 'dot':
            a,b=values
            if len(a)!=4 or len(b)!=4 or design.get('beats_per_result')!=4:raise ValueError('Dot requires four operand pairs per result')
            expected=sum(x*y for x,y in zip(a,b))
        elif design['oracle'] == 'cubic':
            x, a, b, c, d = values
            expected = a*x**3 + b*x**2 + c*x + d
        elif design['oracle'] == 'alu':
            command, = values
            a, b, op = command & 255, (command >> 8) & 255, command >> 16
            expected = (a+b, abs(a-b), a^b, min(a,b))[op]
        elif design['oracle'] == 'threshold':
            x,t=values
            expected=x+256 if x>t else 0
        elif design['oracle'] == 'iir':
            command,=values
            sample,mode=command&255,command>>8
            if state is None:state=0
            if mode==0:state=0
            elif mode==1:state=sample
            elif mode==2:state=(state+sample)//2
            expected=state
        elif design['oracle'] == 'tree':
            a,b,c=values
            # Independent disjoint leaf regions, rather than replaying source branches.
            regions=[a<64,a>=64 and b<128 and c<32,
                     64<=a<192 and b<128 and c>=32,a>=192 and b<128 and c>=32,
                     a>=64 and b>=128 and c>=224,a>=224 and b>=128 and c<224,
                     64<=a<224 and b>=224 and c<224,64<=a<224 and 128<=b<224 and c<224]
            if sum(regions)!=1:raise ValueError('Tree oracle regions do not partition the input')
            expected=regions.index(True)+1
        elif design['oracle'] == 'quadratic':
            x, = values
            expected = x*x + 3*x + 7
        elif design['oracle'] == 'gcd':
            command, = values
            expected = math.gcd(command & 255, (command >> 8) & 255)
        elif design['oracle'] == 'accumulator':
            command, = values
            sample, mode = command & 255, command >> 16
            if state is None: state = 0
            if mode == 0: state = 0
            elif mode == 1: state = sample
            elif mode == 2: state = (state + sample) % 256
            elif mode != 3: raise ValueError('Unknown accumulator operation')
            expected = state
        elif design['oracle'] == 'pingpong':
            command, = values
            expected = (command + 1) % 256
        elif design['oracle'] == 'counter':
            command, = values
            if not command & 16:
                state = command & 15
            else:
                if state is None:
                    raise ValueError('Counter fixture must load before count')
                state = (0 if state == 9 else (state+1)&15) if command & 32 else (9 if state == 0 else state-1)
            expected = state
        else:
            raise ValueError('Register an independent oracle before adding a design')
        if expected != row['expected']:
            raise ValueError('Fixture disagrees with independently recomputed oracle')
        assert 0 <= expected < 1 << design['output']['width']
        packed = 0
        offset = 0
        beats=design.get('beats_per_result',1)
        streams=values if beats>1 else [[v] for v in values]
        if any(len(stream)!=beats for stream in streams):raise ValueError('Input frame length mismatch')
        for beat in range(beats):
            for port,stream in zip(design['inputs'],streams):
                value=stream[beat]
                assert 0 <= value < 1 << port['width']
                packed |= value << offset
                offset += port['width']
        result.append((packed, expected))
    return result


def adapter(design, backend, top):
    ports = design['inputs']; iw = sum(p['width'] for p in ports); ow = design['output']['width']; n = len(ports)
    dual = backend != 'balsa-bundled-data'
    text = ['`timescale 1ns/1ps', f'module DUT(input rst,start,output [{n-1}:0] ir,input [{n-1}:0] ia,input [{iw-1}:0] id,output '+('reg ' if dual else '')+f'orq'+('=0' if dual else '')+f',input oa,output '+('reg ' if dual else '')+f'[{ow-1}:0] od'+('=0' if dual else '')+');']
    connections = ['.rst(rst)']
    if backend != 'flaxc':
        connections += ['.activate_0r(start)', '.activate_0a()']
    offset = 0
    for index, port in enumerate(ports):
        width = port['width']; native = port['flaxc' if backend == 'flaxc' else 'balsa']
        value = f'id[{offset} +: {width}]'; offset += width
        if dual:
            text += [f'wire [{width-1}:0] in{index}_0=ia[{index}]?~{value}:0, in{index}_1=ia[{index}]?{value}:0;']
            if backend == 'flaxc':
                text += [f'wire ack{index}; assign ir[{index}]=start && !ack{index};']
                connections += [f'.{native}_t(in{index}_1)',f'.{native}_f(in{index}_0)',f'.{native}_a(ack{index})']
            else:
                connections += [f'.{native}_0r(ir[{index}])', f'.{native}_0a0d(in{index}_0)', f'.{native}_0a1d(in{index}_1)']
        else:
            connections += [f'.{native}_0r(ir[{index}])',f'.{native}_0a(ia[{index}])',f'.{native}_0d({value})']
    native = design['output']['flaxc' if backend == 'flaxc' else 'balsa']
    if dual:
        text += [f'wire [{ow-1}:0] r0,r1;',f'reg [{ow-1}:0] saved0,saved1;']
        connections += ([f'.{native}_t(r1)',f'.{native}_f(r0)',f'.{native}_a(oa)'] if backend == 'flaxc' else [f'.{native}_0r0d(r0)',f'.{native}_0r1d(r1)',f'.{native}_0a(oa)'])
    else:
        connections += [f'.{native}_0r(orq)',f'.{native}_0a(oa)',f'.{native}_0d(od)']
    text += [top + ' raw(' + ','.join(connections) + ');']
    if dual:
        text += ['always @(r0 or r1) begin',
                 ' if(start) begin',
                 '  if($isunknown({r0,r1}) || (r0&r1)!==0) $fatal(1,"FAIL: illegal output dual rails");',
                 '  if(orq && !oa && (r0!==saved0 || r1!==saved1)) $fatal(1,"FAIL: output rails changed before acknowledgement");',
                 ' end', ' if((r0|r1)===0) orq=0;',
                 " else if((&(r0^r1))===1 && !orq) begin od=r1; saved0=r0; saved1=r1; orq=1; end", 'end']
    return '\n'.join(text + ['endmodule']) + '\n'


def bench(design, count, stage, sdf, selection, vcd, activity, input_setup_ns=2, activity_warmup=2,
          receiver_hold_ns=None, transaction_period_ns=0):
    ports = design['inputs']; iw = sum(p['width'] for p in ports); ow = design['output']['width']; n = len(ports)
    beats=design.get('beats_per_result',1)
    supplier, receiver = (1750, 100000) if stage == 'route' else (10, 20)
    prompt = receiver_hold_ns is not None
    if prompt: receiver = receiver_hold_ns
    lines = ['`timescale 1ns/1ps', 'module tb;', f'reg rst=1,start=0; reg [{n-1}:0] ia=0; reg oa=0;',
             f'reg [{iw-1}:0] id=0; wire [{n-1}:0] ir; wire orq; wire [{ow-1}:0] od;',
             f'reg [{iw*beats+ow-1}:0] vectors[0:{count-1}]; integer i; integer outputs=0;',
             f'reg [{ow-1}:0] held,accepted_word; reg holding=0;',
             'realtime operation_start, valid_time, activity_start;',
             'DUT dut(rst,start,ir,ia,id,orq,oa,od);']
    if transaction_period_ns:lines += ['realtime transaction_epoch;']
    if beats>1:lines += ['integer beat;']
    if sdf:
        lines += ['initial $sdf_annotate('+json.dumps(str(sdf))+',dut.raw,"","annotation.log","'+selection+'");']
    lines += ['task automatic req(input integer channel,input bit level);', 'fork',
              f' begin if(channel=={n}) wait(orq===level); else wait(ir[channel]===level); end',
              ' begin #1000000000ns; $fatal(1,"FAIL: stalled handshake at transaction %0d channel %0d",i+1,channel); end',
              'join_any', 'disable fork;', 'endtask']
    offset = 0
    for index, port in enumerate(ports):
        width = port['width']
        lines += [f'task automatic send{index}(input [{width-1}:0] value);',
                  f' req({index},1); #{supplier}ns; id[{offset} +: {width}]=value; #{input_setup_ns}ns; ia[{index}]=1;',
                  f' req({index},0); #2ns; ia[{index}]=0; #1ns;', 'endtask']
        offset += width
    lines += ['always @(posedge orq) if(start) begin',
              ' outputs++; valid_time=$realtime; #1ps;',
              ' if(orq===1) begin if($isunknown(od)) $fatal(1,"FAIL: unknown output at valid"); held=od; holding=1; end',
              'end', 'always @(negedge orq) holding=0;',
              'always @(od) begin #1ps; if(holding && orq===1 && od!==held) $fatal(1,"FAIL: output changed while valid"); end',
              'initial begin', f' $readmemh("vectors.hex",vectors,0,{count-1});',
              ' #200000ns; rst=0; #50000ns; start=1; activity_start=$realtime;']
    if transaction_period_ns:lines += [' transaction_epoch=$realtime;']
    lines += [f' for(i=0;i<{count};i++) begin']
    if vcd:
        lines += [f'  if(i=={activity_warmup}) begin activity_start=$realtime; $dumpfile({json.dumps(str(vcd))}); $dumpvars(0,dut.raw); end']
    lines += ['  operation_start=$realtime;']
    if prompt: lines += ['  fork', '   begin']
    if beats>1:lines += [f'  for(beat=0;beat<{beats};beat++) begin']
    lines += ['  fork']
    offset = ow
    for index, port in enumerate(ports):
        position=str(offset) if beats==1 else f'{offset}+beat*{iw}'
        lines += [f'   send{index}(vectors[i][{position} +: {port["width"]}]);']; offset += port['width']
    lines += ['  join']
    if beats>1:lines += ['  end']
    if prompt: lines += ['   end', '   begin']
    lines += [f'  req({n},1); #{receiver}ns;',
              f'  if(od!==vectors[i][{ow-1}:0]) $fatal(1,"FAIL: output mismatch transaction %0d actual=%0d expected=%0d",i+1,od,vectors[i][{ow-1}:0]);',
              f'  accepted_word=od; oa=1; req({n},0); #2ns; oa=0; #1ns;',
              *(['   end', '  join'] if prompt else []),
              '  $display("CHECK %0d %0d",i+1,accepted_word);',
              '  $display("EVENT %0d %.3f %.3f %.3f",i+1,operation_start,valid_time,$realtime);']
    if prompt:
        lines += ['  '+ ' '.join('req('+str(j)+',1);' for j in range(n))]
        lines += ['  $display("READY %0d %.3f",i+1,$realtime);']
    if transaction_period_ns:
        lines += [f'  if($realtime-operation_start>{transaction_period_ns}) $fatal(1,"FAIL: transaction period overrun at %0d",i+1);',
                  f'  #(transaction_epoch+(i+1)*{transaction_period_ns}-$realtime);']
    lines += [' end', f' if(outputs!={count}) $fatal(1,"FAIL: extra/missing output count");',
              ' '+ ' '.join('req('+str(j)+',1);' for j in range(n)),
              ' $display("ACTIVITY_WINDOW_NS %.3f %.3f",activity_start,$realtime);',
              f' $display("PASS: shared verification checked {count} transactions");', ' #100ns; $finish;', 'end',
              f'initial begin #{max(10**10, count*5*10**9)}ns; $fatal(1,"FAIL: overall watchdog"); end', 'endmodule']
    return '\n'.join(lines) + '\n'


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('run', type=Path); p.add_argument('--stage', choices=['abstract','route'], required=True)
    p.add_argument('--corner', choices=['typical','slow','fast'], default='typical')
    p.add_argument('--cpu', type=int, default=1); p.add_argument('--activity', action='store_true')
    p.add_argument('--waves', action='store_true', help='Capture functional signals without changing stimuli or acceptance')
    p.add_argument('--wall-timeout', type=int, default=600)
    p.add_argument('--activity-count', type=int, default=64)
    p.add_argument('--label', default='')
    p.add_argument('--activity-vectors',type=Path,help='Explicit ordered, independently checked activity rows; requires a fresh label')
    p.add_argument('--activity-warmup',type=int,default=2)
    p.add_argument('--receiver-hold-ns',type=int,help='Concurrent receiver; acknowledge this many ns after output valid (default preserves legacy bench)')
    p.add_argument('--transaction-period-ns',type=int,default=0,help='Fixed start-to-start period including final idle interval; fail on overrun')
    p.add_argument('--trace', action='store_true', help='Diagnostic waveform; cannot qualify measurements')
    p.add_argument('--no-sdf', action='store_true', help='Diagnostic routed-netlist replay only; never measurement qualification')
    p.add_argument('--input-setup-ns', type=int, default=2, help='Diagnostic data-before-ack lead probe')
    a = p.parse_args()
    diagnostic = a.trace or a.no_sdf or a.input_setup_ns != 2
    if diagnostic and (a.stage != 'route' or not a.label or a.activity):p.error('Diagnostic probes require route, an explicit label and no activity')
    if a.input_setup_ns < 1:p.error('Input setup must be positive')
    if a.receiver_hold_ns is not None and (a.receiver_hold_ns<1 or not a.label):p.error('Receiver workload requires a positive hold and fresh label')
    if a.transaction_period_ns<0 or (a.transaction_period_ns and a.receiver_hold_ns is None):p.error('Fixed period requires the concurrent receiver workload')
    if a.label and not re.fullmatch(r'[A-Za-z0-9_-]+',a.label):p.error('Invalid label')
    if not 4 <= a.activity_count <= 256:p.error('Activity count must be 4 through 256')
    if (a.activity_vectors or a.activity_warmup!=2) and (not a.activity or not a.label):p.error('Custom activity requires --activity and a fresh --label')
    if not 0 <= a.activity_warmup < a.activity_count:p.error('Warmup must be less than activity count')
    run = a.run.resolve(); config = json.loads((run/'configuration.json').read_text())
    design = json.loads((run/'design.json').read_text()); rows = json.loads((run/'vectors.json').read_text())
    if a.activity_vectors:rows=json.loads(a.activity_vectors.read_text())
    pairs = fixtures(design, rows)
    if a.activity:
        if a.activity_vectors or design.get('stateful', design['oracle']=='counter'):
            pairs = pairs[:a.activity_count]  # preserve state history; never sample stateful vectors independently
        else:
            indices = sorted(random.Random(573).sample(range(len(pairs)),min(a.activity_count,len(pairs))))
            pairs = [pairs[i] for i in indices]
    if a.activity and len(pairs)<=a.activity_warmup:p.error('No measured operations after warmup')
    label = a.stage + ('-'+a.corner if a.stage=='route' else '') + ('-activity' if a.activity else '')
    if a.label:label+='-'+a.label
    work = run/'verification'/label
    work.mkdir(parents=True, exist_ok=False)
    if a.activity_vectors:(work/'activity-source.json').write_text(json.dumps(rows,indent=2)+'\n')
    ow=design['output']['width']; (work/'vectors.hex').write_text(''.join(format((cmd<<ow)|exp,'x')+'\n' for cmd,exp in pairs))
    backend=config['backend']; top=config['top']; files=[]; sdf=None
    if a.stage=='abstract':
        files = [run/'input/al_cells.v',run/'input'/(top+'.v')] if backend=='flaxc' else [run/'input/abstract-cells.v',run/'input/abstract.v']
    else:
        netlist=run/'out'/(top+'_gen3_pnr.v'); sdf=run/'out/corners'/(a.corner+'.sdf')
        files=[Path(os.environ['FLX_PDK'])/PDK_MODELS, netlist]
        if a.no_sdf:sdf=None
    cut_arc_audit=check_routed_cut_arcs(run,sdf) if sdf else None
    (work/'adapter.sv').write_text(adapter(design,backend,top))
    vcd=work/'activity.vcd' if a.activity else None
    selection='MINIMUM' if a.corner=='fast' else 'MAXIMUM'
    bench_text=bench(design,len(pairs),a.stage,sdf,selection,vcd,a.activity,a.input_setup_ns,a.activity_warmup,
                     a.receiver_hold_ns,a.transaction_period_ns)
    if a.waves:
        bench_text=bench_text.replace('module tb;', 'module tb;\ninitial begin $dumpfile("waveforms.vcd"); $dumpvars(0,tb); end')
    if a.trace:bench_text=bench_text.replace('module tb;', 'module tb;\ninitial begin $dumpfile("diagnostic.vcd"); $dumpvars(0,dut.raw); end')
    (work/'bench.sv').write_text(bench_text)
    command=['xrun','-64bit','-sv','-top','tb','-access','+r','-xmlibdirname',tempfile.mkdtemp(prefix='hls-verify-')]
    if a.stage=='abstract' and backend!='flaxc':command+=['+define+balsa_simulate','+define+balsa_init_time=20']
    command += [str(f) for f in files+[work/'adapter.sv',work/'bench.sv']]+['+flx_seed=19','+flx_dmin=1','+flx_dmax=5']
    execution=execute(command,work,work/'console.log',[a.cpu],a.wall_timeout)
    code=execution['exit_code']
    log=(work/'console.log').read_text()
    actual=[int(x) for x in re.findall(r'^CHECK \d+ (\d+)$',log,re.M)]
    expected=[exp for cmd,exp in pairs]
    percentages=re.findall(r'(?i)([\d.]+)%\s+(?:of\s+)?(?:pathdelays|path delays)',log)
    annotation=(work/'annotation.log').read_text() if (work/'annotation.log').exists() else ''
    path_match=re.search(r'(?i)No\. of Pathdelays[^\n]*Annotated\s*=\s*([\d.]+)%',log+'\n'+annotation)
    tcheck_match=re.search(r'(?i)No\. of Tchecks\s*=\s*(\d+)[^\n]*Annotated\s*=\s*([\d.]+)%',log+'\n'+annotation)
    tcheck_count=int(tcheck_match[1]) if tcheck_match else None
    tcheck_coverage=float(tcheck_match[2]) if tcheck_match and tcheck_count else None
    violations=len(re.findall(r'(?i)timing violation|Timing violation',log))
    passed=code==0 and actual==expected and f'PASS: shared verification checked {len(pairs)} transactions' in log and not re.search(r'FAIL:|\*[EF],',log) and violations==0
    if a.stage=='route' and sdf:
        # Xcelium's annotation summary is parsed below; missing coverage is a failure.
        m=re.search(r'(?i)pathdelays\s+(\d+)\s+(\d+)\s+([\d.]+)',log+'\n'+annotation)
        if path_match: coverage=float(path_match[1])
        elif m: coverage=float(m[3])
        else: coverage=None
        passed=passed and coverage==100.0 and tcheck_count is not None and (tcheck_count==0 or tcheck_coverage==100.0)
    else:coverage=None
    window=re.search(r'ACTIVITY_WINDOW_NS ([\d.]+) ([\d.]+)',log)
    evidence={'status':'PASS' if passed else 'FAIL','scope':'FUNCTIONAL_REPLAY_WITH_CLAMPING_ASSUMED_ACCEPTABLE_NOT_TIMING_MODEL_QUALIFICATION',
              'diagnostic_only':diagnostic,'input_setup_ns':a.input_setup_ns,'sdf_enabled':sdf is not None,
              'receiver_hold_ns':a.receiver_hold_ns if a.receiver_hold_ns is not None else (100000 if a.stage=='route' else 20),
              'concurrent_receiver':a.receiver_hold_ns is not None,'transaction_period_ns':a.transaction_period_ns,
              'stage':a.stage,'corner':a.corner if a.stage=='route' else None,'transactions':len(pairs),'actual':actual,'expected':expected,
              'exit_code':code,'path_annotation_percent':coverage,'available_timing_checks':tcheck_count,
              'timing_check_annotation_percent':tcheck_coverage,'timing_violations':violations,
              'activity_transactions':len(pairs)-a.activity_warmup if a.activity else None,
              'activity_warmup_transactions':a.activity_warmup if a.activity else None,
              'clamp_warning_messages':len(re.findall(r'\*W,SDFNDP',log)),
              'verifier_sha256':sha(Path(__file__)),
              'clamping_accepted_for_this_comparison':True,'command':command,
              'activity_window_ns':list(map(float,window.groups())) if window else None,
              'physical_input_sha256':sha(run/'input'/(top+'.v')),
              'hashes':{str(f):sha(f) for f in files+[work/'adapter.sv',work/'bench.sv',work/'vectors.hex',run/'design.json',run/'vectors.json']}}
    if a.activity_vectors:evidence['hashes'][str(work/'activity-source.json')]=sha(work/'activity-source.json')
    if sdf:evidence['hashes'][str(sdf)]=sha(sdf)
    if cut_arc_audit:
        evidence['feedback_cut_arc_audit']=cut_arc_audit
        evidence['hashes'][str(run/'out/feedback-cuts.tsv')]=sha(run/'out/feedback-cuts.tsv')
    if vcd and vcd.exists():evidence['activity_sha256']=sha(vcd);evidence['activity_bytes']=vcd.stat().st_size
    (work/'evidence.json').write_text(json.dumps(evidence,indent=2)+'\n')
    print(config['circuit'],backend,label,evidence['status'],len(actual),'/',len(expected),flush=True)
    if not passed:print(log[-4000:])
    raise SystemExit(0 if passed else 1)


if __name__=='__main__':main()

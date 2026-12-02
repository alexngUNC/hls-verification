"""Bounded tool execution and streaming provenance hashing."""
import hashlib
import json
import os
from pathlib import Path
import resource
import re
import signal
import subprocess
import time
import tempfile


def lock_directory():
    """Serialize native jobs across fresh clones owned by this Unix account."""
    path=Path(os.environ.get('HLS_LOCK_DIR',Path(tempfile.gettempdir())/('hls-verification-'+str(os.getuid()))))
    path.mkdir(parents=True,exist_ok=True)
    return path


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(1024*1024), b''):
            h.update(block)
    return h.hexdigest()


def verified_feedback_handoff(run):
    """Require the candidate's export certificate, including on cached resumes."""
    run = Path(run)
    config = json.loads((run / 'configuration.json').read_text())
    if config.get('feedback_policy', 'legacy') == 'legacy':
        return
    if config['feedback_policy'] != 'explicit-cuts':
        raise ValueError('Unknown feedback handoff policy')
    receipt = json.loads((run / 'out/feedback-handoff.json').read_text())
    if receipt['status'] != 'PASS' or receipt['scope'] != 'SYNTHESIS_HANDOFF_NAME_TYPE_AND_EXPORT_STABILITY_ONLY':
        raise ValueError('Feedback export consistency was not established')
    top = config['top']
    required = {'feedback-handoff-instances.tsv', 'feedback-handoff-stages.tsv',
                top + '_syn.v', top + '_syn.sdf', top + '_syn.sdc'}
    if set(receipt['hashes']) != required:
        raise ValueError('Incomplete feedback handoff certificate')
    for name, digest in receipt['hashes'].items():
        if sha(run / 'out' / name) != digest:
            raise ValueError('Feedback handoff artifact changed: ' + name)


def process_identity(pid):
    try:
        fields=Path('/proc/'+str(pid)+'/stat').read_text().rsplit(')',1)[1].split()
        return None if fields[0]=='Z' else fields[19]  # Linux starttime, PID reuse guard
    except (FileNotFoundError,ProcessLookupError):return None


def assert_no_native_job(lease):
    lease=Path(lease)
    if lease.exists():
        data=json.loads(lease.read_text())
        identity=process_identity(data['pid'])
        if identity is not None and identity==data['process_start_ticks']:
            raise ValueError('Native physical tool still alive, including after wrapper exit: '+str(data))


def execute(command, cwd, log, cpus, timeout, max_file_bytes=512*1024*1024, physical_lease=None):
    if not 1 <= len(cpus) <= 4 or not set(cpus) <= os.sched_getaffinity(0):
        raise ValueError('Use one through four allowed logical CPUs')
    def bounded():
        os.sched_setaffinity(0, set(cpus))
        os.nice(15)
        if max_file_bytes:
            resource.setrlimit(resource.RLIMIT_FSIZE, (max_file_bytes,max_file_bytes))
    if physical_lease:
        Path(physical_lease).parent.mkdir(parents=True,exist_ok=True)
        assert_no_native_job(physical_lease)
    launch=(['timeout','--signal=TERM','--kill-after=10s',str(timeout)+'s']+list(command)) if physical_lease else command
    start=time.monotonic()
    with Path(log).open('w') as stream:
        proc=subprocess.Popen(launch,cwd=cwd,stdout=stream,stderr=subprocess.STDOUT,
                              preexec_fn=bounded,start_new_session=True)
        if physical_lease:
            Path(physical_lease).write_text(json.dumps({'pid':proc.pid,'process_start_ticks':process_identity(proc.pid),
                'cwd':str(Path(cwd).resolve()),'log':str(Path(log).resolve()),'command':list(map(str,command))},indent=2)+'\n')
        try:
            code=proc.wait(timeout=timeout)
        except (subprocess.TimeoutExpired, KeyboardInterrupt) as exc:
            os.killpg(proc.pid,signal.SIGTERM)
            try:proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid,signal.SIGKILL);proc.wait()
            code=124 if isinstance(exc,subprocess.TimeoutExpired) else 130
    if physical_lease and Path(physical_lease).exists():
        data=json.loads(Path(physical_lease).read_text())
        if data['pid']==proc.pid:Path(physical_lease).unlink()
    result={'command':list(map(str,command)),'launch_with_independent_watchdog':list(map(str,launch)),'exit_code':code,'elapsed_wall_seconds':time.monotonic()-start,
            'cpus':list(cpus),'nice_increment':15,'timeout_seconds':timeout,'max_file_bytes':max_file_bytes}
    Path(str(log)+'.execution.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


def checked_tool_log(path):
    text=Path(path).read_text()
    errors=re.findall(r'\*\*ERROR:\s*\(([^)]+)\):([^\n]*)',text)
    unknown=[]
    for code,message in errors:
        known=(code=='TCLCMD-917' and "'clocks'" in message) or (code=='IMPVPA-22' and 'no process antenna information' in message)
        if not known:unknown.append((code,message))
    if unknown:
        raise ValueError('Unresolved tool errors in '+str(path)+': '+repr(unknown))
    failed=re.search(r'^HLS_STAGE_FAILED:\s*([^\n]*)',text,re.M)
    if failed:
        trace=re.findall(r'^([A-Za-z_][\w.]*(?:Error|Exception):[^\n]+)',text,re.M)
        detail=trace[-1] if trace else failed[1]
        raise ValueError('Native stage failed in '+str(path)+': '+detail)
    if not re.search(r'^HLS_STAGE_COMPLETED(?:_FOR_REQUESTED_PURPOSE)?\s*$',text,re.M):
        raise ValueError('Missing actual completion marker in '+str(path))
    return errors


def verified_utilization(run):
    run=Path(run);config=json.loads((run/'configuration.json').read_text())
    verified_load_rebuild(run, config)
    requested=config.get('initial_utilization',.70)
    log=(run/'innovus.log').read_text()
    matches=re.findall(r'^<CMD>\s+floorPlan[^\n]*?\s-r\s+[^\s]+\s+([0-9.]+)',log,re.M)
    if not matches:raise ValueError('Missing executed floorPlan command')
    actual=float(matches[-1])
    if abs(actual-requested)>1e-9:raise ValueError('Requested utilization '+str(requested)+' but Innovus used '+str(actual))
    return actual


def verified_load_rebuild(run, config=None):
    """Require native completion and immutable ownership proof for reconstruction."""
    run=Path(run)
    if config is None:config=json.loads((run/'configuration.json').read_text())
    policy=config.get('load_policy','incremental')
    if policy=='incremental':return None
    if policy=='reconcile-final':
        from common.scripts.reconcile_loads import check_receipt
        return check_receipt(run)
    if policy!='rebuild-final':raise ValueError('Unknown loading policy')
    root=run/'out/load-policy/rebuild'
    receipt=json.loads((root/'removal.json').read_text())
    post=json.loads((run/'out/load-policy/postroute/load-plan.json').read_text())
    if receipt['status']!='VALIDATED_REMOVAL_PLAN_NOT_PHYSICAL_PASS':
        raise ValueError('Missing validated load ownership proof')
    library_hashes={name:digest for name,digest in post['hashes'].items() if name.endswith('.lib')}
    required={str(p.resolve()) for p in [run/'out/load-policy/import/load-plan.tsv',
        root/'physical-pins.tsv',root/'primary-ports.tsv',root/'removal.tsv',
        run/'flow/scripts/rebuild_loads.py']} | set(library_hashes)
    if len(library_hashes)!=3 or set(receipt['hashes'])!=required:
        raise ValueError('Incomplete load ownership input hashes')
    for records in (receipt['hashes'],post['hashes']):
        for name,digest in records.items():
            if sha(Path(name))!=digest:raise ValueError('Load reconstruction input changed: '+name)
    expected='HLS_LOAD_REBUILD_REMOVED '+str(receipt['count'])
    if (root/'completed.txt').read_text().strip()!=expected:
        raise ValueError('Native load deletion did not finish')
    text=(run/'innovus-console.log').read_text()
    if 'HLS_LOAD_POLICY rebuild-final' not in text or expected not in text:
        raise ValueError('Native reconstruction policy/completion missing')
    import csv
    with (run/'out/load-policy/postroute/physical-pins.tsv').open() as stream:
        if any(r['instance'].startswith('FLX_MINLOAD_') for r in csv.DictReader(stream,delimiter='\t')):
            raise ValueError('Owned import loads survived into reconstruction')
    if not (run/'power/physical-inventory.tsv').exists():return receipt
    with (run/'power/physical-inventory.tsv').open() as stream:
        actual={r['instance']:r['cell'] for r in csv.DictReader(stream,delimiter='\t')
                if r['instance'].rsplit('/',1)[-1].startswith('FLX_MINLOAD_')}
    wanted={r['instance']:r['cell'] for r in post['loads']}
    if actual!=wanted:raise ValueError('Final physical loads differ from reconstructed plan')
    return receipt

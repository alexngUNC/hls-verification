"""Wall-clock stage accounting, separate from circuit time and PASS evidence."""
from contextlib import contextmanager
import datetime
import json
import math
from pathlib import Path
import time
import uuid

STAGES = [
    ('generation', 'Source / netlist generation'),
    ('structural', 'Structural verification'),
    ('synthesis', 'Synthesis (Genus)'),
    ('apr', 'APR / native checks'),
    ('route-typical', 'Routed verification: typical'),
    ('route-slow', 'Routed verification: slow'),
    ('route-fast', 'Routed verification: fast'),
    ('activity', 'Activity capture'),
    ('power', 'Power estimation'),
]


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def invocation_id():
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:12]


def prior_seconds(file):
    if file is None:
        return None
    try:
        value=json.loads(Path(file).read_text()).get('elapsed_wall_seconds')
        if isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value) and value>=0:
            return value
    except (OSError,ValueError,AttributeError,OverflowError):
        pass
    return None


class StageTimings:
    def __init__(self,file):
        self.file=Path(file)
        if self.file.exists():
            raise FileExistsError('Choose a new timing invocation; history is preserved: '+str(file))
        self.stages=[]

    def save(self):
        self.file.parent.mkdir(parents=True,exist_ok=True)
        tmp=self.file.with_suffix('.tmp')
        tmp.write_text(json.dumps({'clock':'wall-clock seconds, not CPU or simulated circuit time',
                                   'stages':self.stages},indent=2)+'\n')
        tmp.replace(self.file)

    @contextmanager
    def stage(self,key,reused=False,execution_record=None):
        row={'stage':key,'status':'RUNNING','reused':reused,'started_at':utc_now(),
             'elapsed_wall_seconds':None,
             'prior_tool_wall_seconds':prior_seconds(execution_record) if reused else None}
        self.stages.append(row)
        start=time.perf_counter()
        self.save()
        try:
            yield row
        except BaseException:
            row['status']='FAILED'
            raise
        else:
            if row['status']=='RUNNING':row['status']='REUSED' if reused else 'EXECUTED'
        finally:
            row['elapsed_wall_seconds']=time.perf_counter()-start
            row['finished_at']=utc_now()
            self.save()


def requested_stages(through):
    return STAGES[:{'verify':2,'apr':4,'power':9}[through]]


def duration(seconds):
    if seconds is None:return '-'
    if seconds<.001:return '<1 ms'
    if seconds<1:return f'{seconds*1000:.0f} ms'
    if seconds<60:return f'{seconds:.2f} s'
    minutes,remainder=divmod(seconds,60)
    if minutes<60:return f'{int(minutes)}m {remainder:.1f}s'
    hours,minutes=divmod(int(minutes),60)
    return f'{hours}h {minutes:02}m {remainder:.1f}s'

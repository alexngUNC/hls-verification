import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'flow'))
from verify import bench, fixtures


class ActivityWorkloadTests(unittest.TestCase):
    def test_counter_workload_has_history_warmup_and_all_measured_operations(self):
        design=json.loads((ROOT/'designs/count10b/design.json').read_text())
        rows=json.loads((ROOT/'designs/count10b/activity-balanced.json').read_text())
        pairs=fixtures(design,rows)
        self.assertEqual([out for cmd,out in pairs[:4]],[5,4,5,0])
        commands=[cmd for cmd,out in pairs[4:]]
        self.assertEqual(len(commands),64)
        self.assertEqual(sum(not (cmd&16) for cmd in commands),16)
        self.assertEqual(sum((cmd&48)==16 for cmd in commands),24)
        self.assertEqual(sum((cmd&48)==48 for cmd in commands),24)
        self.assertTrue(any(pairs[i-1][1]==9 and cmd==48 and result==0 for i,(cmd,result) in enumerate(pairs) if i))
        self.assertTrue(any(pairs[i-1][1]==0 and cmd==16 and result==9 for i,(cmd,result) in enumerate(pairs) if i))

    def test_dump_starts_after_explicit_warmup(self):
        design=json.loads((ROOT/'designs/count10b/design.json').read_text())
        text=bench(design,68,'route',None,'MAXIMUM',Path('activity.vcd'),True,activity_warmup=4)
        self.assertIn('if(i==4) begin activity_start',text)
        self.assertNotIn('if(i==2)',text)

    def test_empty_measured_window_rejected_before_tool_or_run_reads(self):
        result=subprocess.run([sys.executable,str(ROOT/'flow/verify.py'),'nonexistent',
            '--stage','route','--activity','--label','bad','--activity-count','4','--activity-warmup','4'],
            capture_output=True,text=True)
        self.assertEqual(result.returncode,2)
        self.assertIn('Warmup must be less',result.stderr)


if __name__=='__main__':unittest.main()

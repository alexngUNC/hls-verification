import json
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'flow'))
from verify import bench
from power_receiver_study import check_rate,period_ns


class ReceiverPowerTests(unittest.TestCase):
    def test_legacy_receiver_is_preserved(self):
        d=json.loads((ROOT/'designs/count10b/design.json').read_text())
        text=bench(d,68,'route',None,'MAXIMUM',None,False)
        self.assertIn('#100000ns;',text)
        self.assertNotIn('READY ',text)

    def test_prompt_receiver_runs_concurrently_with_all_dot_beats(self):
        d=json.loads((ROOT/'designs/dot4_stream/design.json').read_text())
        text=bench(d,67,'route',None,'MAXIMUM',Path('activity.vcd'),True,
                   activity_warmup=3,receiver_hold_ns=20,transaction_period_ns=5000000)
        self.assertIn('fork\n   begin\n  for(beat=0;beat<4;beat++)',text)
        self.assertIn('end\n   end\n   begin\n  req(2,1); #20ns;',text)
        self.assertIn('transaction period overrun',text)
        deadline='#(transaction_epoch+(i+1)*5000000-$realtime)'
        self.assertLess(text.index('READY '),text.index(deadline))
        self.assertLess(text.index(deadline),text.index('ACTIVITY_WINDOW_NS'))

    def test_common_period_uses_slowest_case_and_margin(self):
        self.assertEqual(period_ns([1000,2100,1900]),3000)

    def test_rate_checks_final_idle_interval_and_every_start(self):
        e={'activity_window_ns':[100,2100],'activity_transactions':2}
        check_rate(e,[(1,100,110,120),(2,1100,1110,1120)],1000)
        with self.assertRaises(ValueError):
            check_rate(e,[(1,100,110,120),(2,1101,1110,1120)],1000)
        with self.assertRaises(ValueError):
            check_rate(dict(e,activity_window_ns=[100,1120]),[(1,100,110,120)],1000)


if __name__=='__main__':unittest.main()

import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'flow'))
from execution import checked_tool_log
class NativeFailureTests(unittest.TestCase):
    def test_traceback_reason_is_reported_and_failure_overrides_completion(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'native.log';p.write_text('HLS_STAGE_COMPLETED_FOR_REQUESTED_PURPOSE\nHLS_STAGE_FAILED: Traceback (most recent call last):\nValueError: Connectivity proof changed\n')
            with self.assertRaisesRegex(ValueError,'Connectivity proof changed'):checked_tool_log(p)
    def test_unknown_cadence_error_is_still_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'native.log';p.write_text('**ERROR: (TEST-1): native error\nHLS_STAGE_COMPLETED_FOR_REQUESTED_PURPOSE\n')
            with self.assertRaisesRegex(ValueError,'TEST-1'):checked_tool_log(p)

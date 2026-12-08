from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'flow'))
from response_times import events,summary


class ResponseTimeTests(unittest.TestCase):
    def parse(self,text):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'console.log';path.write_text(text)
            return events(path,[7])

    def test_response_and_completion_are_distinct(self):
        rows=self.parse('CHECK 1 7\nEVENT 1 10.000 15.000 100020.000\nPASS: shared verification checked 1 transactions\n')
        _,start,valid,end=rows[0]
        self.assertEqual(valid-start,5)
        self.assertEqual(end-start,100010)

    def test_incomplete_or_wrong_results_rejected(self):
        for text in ['EVENT 1 10 15 20\n','CHECK 1 8\nEVENT 1 10 15 20\nPASS: shared verification checked 1 transactions\n']:
            with self.assertRaises(ValueError):self.parse(text)

    def test_bad_order_or_negative_interval_rejected(self):
        for line in ['EVENT 2 10 15 20','EVENT 1 10 9 20','EVENT 1 10 nan 20']:
            with self.assertRaises(ValueError):self.parse(line+'\n')

    def test_median_does_not_mean_maximum(self):
        result=summary([1,2,3,100])
        self.assertEqual(result['median_ns'],2.5)
        self.assertEqual(result['max_ns'],100)


if __name__=='__main__':unittest.main()

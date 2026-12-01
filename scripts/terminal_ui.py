"""Small dependency-free terminal presentation; persisted reports stay plain."""
import os
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'flow'))
from timing import duration


LABELS = {
    'balsa-bundled-data': 'Balsa bundled-data',
    'balsa-dual-rail': 'Balsa dual-rail',
    'flaxc': 'FlaxC dual-rail',
}


class Terminal:
    def __init__(self, color='auto', stream=None):
        self.stream = stream if stream is not None else sys.stdout
        self.color = color == 'always' or (
            color == 'auto' and self.stream.isatty()
            and 'NO_COLOR' not in os.environ and os.environ.get('TERM') != 'dumb'
        )

    def paint(self, text, code):
        text = str(text)
        return f'\033[{code}m{text}\033[0m' if self.color else text

    def line(self, text=''):
        print(text, file=self.stream, flush=True)

    def status(self, text):
        if ' / ' in text:
            return ' / '.join(self.status(part) for part in text.split(' / '))
        if text.startswith('PASS'):
            return self.paint(text, '1;32')
        if text.startswith(('FAIL', 'ERROR')):
            return self.paint(text, '1;31')
        if text == 'FAILED':
            return self.paint(text, '1;31')
        if text == 'REUSED':
            return self.paint(text, '33')
        if text == 'EXECUTED':
            return self.paint(text, '36')
        if text.startswith(('ESTIMATED', 'DONE', 'READY')):
            return self.paint(text, '36')
        if text in ('NOT RUN', '-'):
            return self.paint(text, '2')
        return text

    def heading(self, text):
        self.line()
        self.line(self.paint(text, '1;36'))
        self.line(self.paint('-' * len(text), '2'))

    def table(self, headers, rows):
        widths = [max(len(str(r[i])) for r in [headers, *rows]) for i in range(len(headers))]
        def row(values, header=False):
            cells = []
            for width, value in zip(widths, values):
                text = str(value)
                cells.append((self.paint(text, '1') if header else self.status(text)) + ' ' * (width - len(text)))
            self.line('  ' + '  '.join(cells).rstrip())
        row(headers, True)
        self.line(self.paint('  ' + '  '.join('-' * w for w in widths), '2'))
        for values in rows:
            row(values)

    def results(self, summary, batch):
        self.heading('Results')
        rows = []
        for r in summary['results']:
            power = r['power']
            if r['power_uw'] is not None:
                power += f" {r['power_uw']:.3f} µW"
            rows.append([
                LABELS.get(r['backend'], r['backend']),
                f"{r['transactions']:,}" if r['transactions'] is not None else '-',
                r['structural'], r['native_physical'],
                ' / '.join(r['routed'].values()), power,
            ])
        headers=['Flow', 'Cases', 'Structural', 'Physical', 'Routed (typ / slow / fast)', 'Power']
        columns={'verify':3,'apr':4,'power':6}[summary['through']]
        self.table(headers[:columns], [row[:columns] for row in rows])
        self.line()
        self.line(self.status(summary['status']))
        if summary['through'] == 'verify':
            self.line(self.paint('Physical implementation, routed replay and power were not requested.', '2'))
        elif summary['through'] == 'apr':
            self.line(self.paint('Routed replay and power were not requested.', '2'))
        if summary.get('timing'):
            self.heading('Wall-clock runtime')
            rows=[]
            for r in summary['results']:
                ft=r.get('timing')
                if not ft:continue
                for index,s in enumerate(ft['stages']):
                    rows.append([LABELS.get(r['backend'],r['backend']) if index==0 else '',s['label'],s['status'],
                                 duration(s['elapsed_wall_seconds']),duration(s.get('prior_tool_wall_seconds'))])
                rows.append(['','Flow total','',duration(ft['elapsed_wall_seconds']),''])
            self.table(['Flow','Stage','Execution','This invocation','Earlier tool run'],rows)
            timing=summary['timing']
            self.line()
            self.line(self.paint('  Total elapsed  '+duration(timing['elapsed_wall_seconds']),'1'))
            self.line('  Preflight/run setup  '+duration(timing['setup_wall_seconds'])+'    Report checks  '+duration(timing['report_checks_wall_seconds']))
            self.line(self.paint('  REUSED: no tool rerun; current time is lookup/checking. Earlier times are not added to totals.','2'))
            self.line(self.paint('  Wall time includes startup, I/O and license waits; this is not simulated circuit time.','2'))
        self.line()
        self.line('  Report     ' + str(batch/'SUMMARY.md'))
        self.line('  Browser    ' + str(batch/'index.html'))
        if any(r['waveforms'] for r in summary['results']):
            self.line('  Waveforms  See report for viewer commands and transaction timestamps.')
        if summary['status'].startswith('FAIL'):
            for r in summary['results']:
                if r['exit_code']:
                    self.line('  Logs       ' + r['run'])

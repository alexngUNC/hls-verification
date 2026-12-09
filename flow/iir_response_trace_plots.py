#!/usr/bin/env python3
"""Plot the already-extracted IIR trace; no raw waveform or EDA access."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

from iir_response_trace import MODES, PHASES

COLORS = ['#4477aa', '#ee9933', '#228833', '#aa4499']
PHASE_LABELS = ['Start → command stored', 'Command stored → branch start',
                'Branch start → final write ack', 'Final write ack → output valid']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('results', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    data = json.loads(args.results.read_text())
    args.output.mkdir(parents=True, exist_ok=False)
    plt.rcParams.update({'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False})

    def save(fig, name):
        for extension in ['png', 'svg', 'pdf']:
            fig.savefig(args.output / (name + '.' + extension), dpi=180)
        plt.close(fig)

    fig, axes = plt.subplots(4, 1, figsize=(11, 9), sharex=True)
    for ax, mode in zip(axes, MODES):
        for backend, y in [('balsa-dual-rail', 1), ('flaxc', 0)]:
            row = next(r for r in data['summary'] if r['backend'] == backend and r['mode'] == mode)
            left = 0
            for phase, color in zip(PHASES, COLORS):
                value = row[phase + '_mean_us']
                ax.barh(y, value, left=left, height=.6, color=color)
                if value > 2:
                    ax.text(left + value / 2, y, f'{value:.2f}', ha='center', va='center', color='white', fontsize=9)
                left += value
            ax.text(left + .4, y, f'{left:.2f}', va='center', fontsize=9)
        ax.set_yticks([1, 0], ['Balsa DR', 'FlaxC DR'])
        ax.set_title(mode.capitalize(), loc='left', fontsize=11)
        ax.set_xlim(0, 61)
        ax.grid(axis='x', alpha=.15)
        ax.set_axisbelow(True)
    axes[-1].set_xlabel('Mean response time (µs); 16 saved operations per command, after warmup')
    fig.suptitle('IIR: where time is spent before output-valid', y=.985)
    fig.legend(handles=[Patch(color=c, label=l) for c, l in zip(COLORS, PHASE_LABELS)],
               loc='lower center', bbox_to_anchor=(.5, .025), ncol=2, frameon=False, fontsize=9)
    fig.text(.5, .012, 'Measured phase intervals, not isolated compiler-change savings. Typical routed SDF; clamping accepted.',
             ha='center', fontsize=8)
    fig.tight_layout(rect=(0, .12, 1, .96))
    save(fig, '01_phase_budget')

    labels = {'receive_active': 'Receive request/activation', 'command_ack': 'Command stored: ack',
              'condition_start': 'Condition read / selector write', 'selector_ack': 'Selector stored: ack',
              'branch_start': 'Clear branch request', 'last_write_ack': 'Clear write: ack',
              'branch_merge_ack': 'Case merged: ack', 'send_start': 'Output send activation',
              'input_valid': 'Input word valid', 'output_valid': 'Output word valid'}
    examples = [r for r in data['rows'] if r['transaction'] == 5]
    fig, axes = plt.subplots(2, 1, figsize=(12, 9), sharex=True)
    for ax, row in zip(axes, examples):
        traces = row['waveform']['traces']
        for i, trace in enumerate(traces):
            y = len(traces) - i - 1
            samples = trace['samples'] + [[row['waveform']['end_us'], trace['samples'][-1][1]]]
            color = '#ee7733' if 'ack' in trace['label'] else '#228833' if 'valid' in trace['label'] else '#4477aa'
            ax.step([s[0] for s in samples], [y + s[1] * .65 for s in samples], where='post', color=color, linewidth=1.5)
        ax.set_yticks([len(traces) - i - .68 for i in range(len(traces))], [labels[t['label']] for t in traces], fontsize=8)
        ax.axvline(row['response_us'], color='#228833', linestyle='--', alpha=.8)
        ax.set_title(('Balsa dual rail' if row['backend'] != 'flaxc' else 'FlaxC dual rail, copy-free')
                     + f" — output valid at {row['response_us']:.3f} µs", loc='left', fontsize=11)
        ax.grid(axis='x', alpha=.15)
        ax.set_xlim(0, 40)
    axes[-1].set_xlabel('µs relative to this transaction’s bench start; each run has its own absolute origin')
    fig.suptitle('Actual saved IIR clear handshakes: frame 5, state 128 → 0', y=.985)
    fig.text(.5, .015, 'Control traces are extracted from qualified activity VCDs. The output remains held beyond the shown window.',
             ha='center', fontsize=9)
    fig.tight_layout(rect=(0, .04, 1, .96))
    save(fig, '02_clear_handshakes')


if __name__ == '__main__':
    main()

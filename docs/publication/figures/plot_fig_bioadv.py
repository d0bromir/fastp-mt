#!/usr/bin/env python3
"""
plot_fig_bioadv.py -- Figures 1 and 2 of the Bioinformatics Advances
Application Note, drawn at their printed size so that the fonts stay
legible (BIOADV R2, Reviewer 2).

Figure 1: the fastp-mt CPU pipeline (one column wide). Labels follow the
paper text, src/fastqreader.cpp and src/writerthread.cpp. The optional GPU
box was removed in BIOADV R3 (Reviewer 3).

Figure 2: thread scaling, six datasets, two tools (printed at
0.98\\textwidth). Data: fig_bioadv_scaling.csv. It is the CSV the
paper's numbers were taken from (fig5_thread_scaling.csv before commit
20c57e5) minus one upstream cell (WGS_PE_40G, T=16, 1098.289 s). That
value was imported from the April OpenGene v1.1.0 file, not measured
with v1.3.3; the live v1.3.3 runs of that cell did not finish. The GPU rows
(d0bromir_gpu) stay in the CSV but are not plotted since BIOADV R3.

Saves fig_bioadv_arch.{pdf,png} and fig_bioadv_scaling.{pdf,png}.
Run from the repo root:
    python3 docs/publication/figures/plot_fig_bioadv.py
"""

import csv
import os
from collections import defaultdict

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

HERE = os.path.dirname(os.path.abspath(__file__))

plt.rcParams.update({
    'font.family': 'sans-serif', 'font.size': 8,
    'axes.titlesize': 8.5, 'axes.labelsize': 8,
    'xtick.labelsize': 7.5, 'ytick.labelsize': 7.5, 'legend.fontsize': 7.5,
    'savefig.dpi': 300,
})


def save(fig, stem):
    for ext in ('pdf', 'png'):
        path = os.path.join(HERE, f'{stem}.{ext}')
        fig.savefig(path, bbox_inches='tight', pad_inches=0.02,
                    facecolor='white')
        print('Saved:', path)
    plt.close(fig)


# ---------------------------------------------------------------- Figure 1
def fig_arch():
    C_IO, C_CPU = '#D8E8F8', '#EEF4E4'
    C_EDGE, C_AR = '#555555', '#335511'

    # Drawn left to right at the printed column width (3.7 in).
    fig, ax = plt.subplots(figsize=(3.7, 1.5))
    ax.set_xlim(0, 3.7)
    ax.set_ylim(0, 1.5)
    ax.axis('off')

    def box(cx, cy, w, h, lines, fc):
        ax.add_patch(FancyBboxPatch((cx - w / 2, cy - h / 2), w, h,
                     boxstyle='round,pad=0.02', facecolor=fc,
                     edgecolor=C_EDGE, linewidth=0.7))
        n = len(lines)
        for i, line in enumerate(lines):
            ty = cy + (n - 1) * 0.07 - i * 0.14
            ax.text(cx, ty, line, ha='center', va='center', fontsize=7,
                    fontweight='bold' if i == 0 else 'normal')

    def arrow(x1, y1, x2, y2):
        ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle='->', color=C_AR, lw=0.9))

    top, bot = 1.12, 0.36
    x1, x2, x3 = 0.43, 1.75, 3.17
    w1, w2, w3 = 0.78, 1.20, 1.00
    box(x1, top, w1, 0.50, ['Input', 'FASTQ.gz'], C_IO)
    box(x2, top, w2, 0.50, ['Decompression', 'background thread,', 'two buffers'], C_CPU)
    box(x3, top, w3, 0.50, ['Reader', 'parses records'], C_CPU)
    box(x3, bot, w3, 0.50, ['Workers (\u00d7w)', 'trim, filter,', 'statistics'], C_CPU)
    box(x2, bot, w2, 0.50, ['Compressor pool', 'libdeflate', 'threads'], C_CPU)
    box(x1, bot, w1, 0.50, ['Writer', 'in order, to', 'FASTQ.gz'], C_CPU)
    g = 0.04
    arrow(x1 + w1 / 2 + g, top, x2 - w2 / 2 - g, top)
    arrow(x2 + w2 / 2 + g, top, x3 - w3 / 2 - g, top)
    arrow(x3, top - 0.25 - g, x3, bot + 0.25 + g)
    arrow(x3 - w3 / 2 - g, bot, x2 + w2 / 2 + g, bot)
    arrow(x2 - w2 / 2 - g, bot, x1 + w1 / 2 + g, bot)
    save(fig, 'fig_bioadv_arch')


# ---------------------------------------------------------------- Figure 2
DS_ORDER = [
    ('Panel_SE_148M', 'Panel SE (148 MB)'),
    ('Panel_PE_304M', 'Panel PE (304 MB)'),
    ('WGS_SE_6.3G', 'WGS SE (6.3 GiB)'),
    ('WGS_PE_12.8G', 'WGS PE (12.7 GiB)'),
    ('WGS_PE_18.2G', 'WGS PE (18.1 GiB)'),
    ('WGS_PE_40G', 'WGS PE (38.5 GiB)'),
]
TOOLS = [
    ('opengene', 'fastp v1.3.3', '#4e79a7', 'o', '-', 1.4),
    ('d0bromir_cpu', 'fastp-mt', '#59a14f', '^', '--', 1.6),
]


def fig_scaling():
    bench = {}
    with open(os.path.join(HERE, 'fig_bioadv_scaling.csv')) as f:
        for row in csv.DictReader(f):
            bench[(row['dataset'], row['tool'], int(row['threads']))] = \
                float(row['walltime_s'])
    threads = sorted({t for (_, _, t) in bench})

    fig, axes = plt.subplots(2, 3, figsize=(7.1, 4.0))
    for ax, (ds, label) in zip(axes.flat, DS_ORDER):
        for key, tlabel, color, marker, ls, lw in TOOLS:
            pts = [(t, bench[(ds, key, t)]) for t in threads
                   if (ds, key, t) in bench]
            ax.plot([p[0] for p in pts], [p[1] for p in pts], marker=marker,
                    linestyle=ls, color=color, label=tlabel, markersize=3.5,
                    linewidth=lw)
        ax.set_xscale('log', base=2)
        ax.set_xticks(threads)
        ax.set_xticklabels([str(t) for t in threads])
        ax.set_title(label)
        ax.set_ylim(bottom=0)
        ax.grid(True, alpha=0.3)
    for ax in axes[1]:
        ax.set_xlabel('Threads (-w)')
    for ax in axes[:, 0]:
        ax.set_ylabel('Wall time (s)')
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc='upper center', ncol=2, frameon=False,
               bbox_to_anchor=(0.5, 1.02))
    fig.tight_layout(rect=[0, 0, 1, 0.95], h_pad=0.6, w_pad=0.6)
    save(fig, 'fig_bioadv_scaling')


if __name__ == '__main__':
    fig_arch()
    fig_scaling()

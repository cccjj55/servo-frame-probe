"""Generate the repository's synthetic link audit from the codec and CSV."""
from dataclasses import asdict
import json
from pathlib import Path

from .frame import encode, iter_frames
from .jitter_report import load, percentile
from .sequence import audit


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    stream = b''.join(encode(s, 0x7F) for s in (65534, 65535, 0, 1, 1, 4, 3, 5))
    rows = list(audit(iter_frames(stream)))
    groups = load('sample_jitter.csv')
    tails = {k: percentile([abs(p - 1000) for p in vals['period']], 99)
             for k, vals in groups.items()}
    report = dict(synthetic=True, stream_hex=stream.hex(), events=[asdict(e) for e in rows],
                  target_us=1000, p99_abs_jitter_us=tails)
    Path("docs/link_audit.json").write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')

    ink, slate, green, orange = '#152d42', '#536e82', '#087873', '#c24626'
    fig = plt.figure(figsize=(12.6, 5.4), facecolor='#f6f9fb')
    fig.text(.045, .87, 'All eight frames pass CRC. Check the order.', fontsize=23, color=ink, weight='bold')
    fig.text(.045, .79, 'SYNTHETIC REPLAY     /     16-bit sequence numbers in arrival order', fontsize=12, color=slate)
    ax = fig.add_axes([.045, .49, .91, .25])
    ax.axis('off')
    ax.set(xlim=(-.55, len(rows)-.45), ylim=(0, 1))
    ax.plot([0, len(rows)-1], [.63, .63], color='#acbfcc', linewidth=2)
    for i, e in enumerate(rows):
        color = orange if e.status in ('duplicate', 'gap', 'late') else green
        ax.text(i, .63, str(e.seq), ha='center', va='center', weight='bold', fontsize=16,
                bbox=dict(boxstyle='round,pad=.42', facecolor=color, edgecolor='none'), color='white')
        label = f"gap +{e.skipped}" if e.skipped else e.status
        ax.text(i, .18, label, ha='center', va='center', color=color, fontsize=13, weight='bold')

    fig.text(.045, .374, 'Independent timing sample', fontsize=16, color=ink, weight='bold')
    fig.text(.045, .298, 'P99 absolute jitter at a 1 ms target', fontsize=12, color=slate)
    fig.text(.045, .235, '5,000 synthetic periods per label', fontsize=12, color=slate)
    fig.text(.045, .115, 'No scheduler or MCU measurements', fontsize=11, color=slate)
    ax = fig.add_axes([.47, .08, .49, .35])
    ax.set(xlim=(-75, 575), ylim=(-.5, 2.5))
    ax.axis('off')
    for i, (label, value) in enumerate(tails.items()):
        y = 2-i
        ax.text(-13, y, label, ha='right', va='center', color=slate, fontsize=13)
        ax.barh(y, value, height=.42, color='#3376a0')
        ax.text(value+10, y, f'{value:.1f} µs', va='center', fontsize=13, color=ink, weight='bold')
    fig.savefig('docs/link_audit.png', dpi=125)
    plt.close(fig)


if __name__ == '__main__':
    main()

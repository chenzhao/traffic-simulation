"""Render the incident study's bilingual SVGs from the adjacent CSVs. Set CJK_FONT to a TTF if needed."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import numpy as np

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent))
from plot_common import chinese, load, save
from matplotlib import pyplot as plt, font_manager as fm, colors


# Line charts and heatmaps have different denominators. See README.md.
ARMS = {
    'V1': ('SPECIALIST', '#5b6070', 's', '--', 6.1),
    'V4': ('SPECIALIST-Dynamic', '#084664', 'o', '-', 6.2),
}
METRICS = {
    'recovery': ('recovery_time_saved_s', '平均提前散堵时间（秒）', 'Mean reduction in recovery time (s)',
                 [0, 20, 40, 60, 80, 100], [-60, 0, 60, 120, 180, 240], 0),
    'delay': ('delay_saved_vehicle_h', '平均节省总延误（车·小时）', 'Mean total delay saved (vehicle-hours)',
              [.7, .8, .9, 1., 1.1, 1.2, 1.3], [-.4, 0, .8, 1.6, 2.4, 3.2], 2),
    'joint': ('joint_rate', '双指标改善率（%）', 'Cases improving both outcomes (%)',
              [60, 65, 70, 75, 80, 85, 90], [0, 20, 40, 60, 80, 100], 0),
}


def profile(name, font, en):
    field, zh, english, yticks, _, _ = METRICS[name]
    relative = name in ('recovery', 'delay')
    if relative:
        field = name + '_saved_pct'
        zh, english, yticks = {
            'recovery': ('散堵用时缩短比例', 'Reduction in recovery time', range(0, 26, 5)),
            'delay': ('总延误减少比例', 'Reduction in total delay', np.arange(0, 1.81, .3)),
        }[name]
    data = load(root, name + '_profile')
    scale = 100 if name == 'joint' else 1
    times = sorted({int(r['request_s']) for r in data})
    points = {(r['strategy_id'], r['request_s']): r[field] * scale for r in data}
    fig = plt.figure(figsize=(6.5, 4.55) if relative else (6.5, 5.0))
    ax = fig.add_axes([.25, .421, .718, .474] if relative else [.25, .453, .718, .396])
    for arm, (label, color, marker, line, size) in ARMS.items():
        values = [points[arm, t] for t in times]
        ax.plot(times, values, marker=marker, ls=line, lw=1.2, ms=size, mew=1,
                color=color, mfc='white', label=label)
    ax.set(xticks=times, xlim=(745, 1865), yticks=yticks, ylim=(yticks[0], yticks[-1] + .04 * (yticks[-1] - yticks[0])))
    if relative:
        ax.set_yticklabels([f'{v:.1f}%' if name == 'delay' else f'{v}%' for v in yticks])
    ax.grid(axis='y', lw=.45, color='#d5dadd')
    ax.spines[['top', 'right']].set_visible(False)
    ax.set_ylabel(english if en else zh, fontproperties=font)
    ax.set_xlabel('Incident command time (s)' if en else '事故指令时刻（秒）',
                  fontproperties=font, labelpad=5)
    if not relative:
        fig.text(.53, .948, (english if en else zh) + (' by incident time' if en else '与事故时刻'),
                 ha='center', fontproperties=font, fontsize=10)
    fig.legend(loc='upper center', bbox_to_anchor=(.609, .997) if relative else (.609, .931), ncols=len(ARMS), frameon=False,
               fontsize=8, handlelength=2, handletextpad=.5, columnspacing=1.7)
    # Each strategy is paired with the same untreated case, so show it only once.
    table_data = data if relative else load(root, 'recovery_profile')
    by_case = {(r['strategy_id'], r['request_s']): r for r in table_data}
    if name == 'delay':
        metric, precision = 'delay_vehicle_h', 2
        heading = 'Mean total delay per scenario (vehicle-hours)' if en else '每个场景的平均总延误（车·小时）'
    else:
        metric, precision = 'recovery_s', 1
        heading = 'Mean time from reopening to recovery (s)' if en else '放行后至拥堵消散的平均用时（秒）'
    tab = fig.add_axes([.25, .03, .718, .24] if relative else [.25, .085, .718, .226])
    rows = 1 + len(ARMS)
    tab.set(xlim=ax.get_xlim(), ylim=(0, rows))
    tab.axis('off')
    tab.set_title(heading, fontproperties=font, pad=6)
    tab.axhspan(rows - 1, rows, color='#e7edf2', lw=0)
    for y in range(rows + 1):
        tab.axhline(y, color='#b9c5cf', lw=.55, clip_on=False)
    for i, arm in enumerate([None, *ARMS]):
        y = rows - .5 - i
        title = ARMS[arm][0] if arm else ('No VSL' if en else '自然恢复')
        color = ARMS[arm][1] if arm else '#172937'
        tab.text(-.035, y, title, transform=tab.get_yaxis_transform(), ha='right', va='center',
                 fontproperties=(fm.FontProperties(family="STIXGeneral", size=8.5) if arm else font), color=color)
        for t in times:
            row = by_case[arm or 'V1', t]
            value = row[('controlled_' if arm else 'natural_') + metric]
            tab.text(t, y, f'{value:.{precision}f}', ha='center', va='center', color=color)
    if not relative:
        note = ('Each point covers 15 cases with congestion after the lane reopened.'
                if en else '每个点汇总 15 个放行后仍有拥堵的场景，两种策略均与自然恢复比较')
        fig.text(.53, .023, note, ha='center', fontproperties=font, fontsize=8)
    save(fig, root, name + '_profile', 'en' if en else 'zh')


def heatmap(name, font, en):
    field, zh, english, _, ticks, decimals = METRICS[name]
    data = load(root, name)
    scale = 100 if name == 'joint' else 1
    demand = sorted({int(r['demand_veh_h']) for r in data})
    minutes = sorted({int(r['incident_duration_min']) for r in data})
    def key(r):
        return r['strategy_id'], r['demand_veh_h'], r['incident_duration_min']

    values = {key(r): r[field] * scale for r in data}
    active = {key(r): r['n_active'] / r['n_cases'] for r in load(root, 'activation')}
    low, high = ticks[0], ticks[-1]
    palette = ['#a71930', '#eb7957', '#fff2b0', '#83cc8c', '#00683e']
    if name != 'joint':
        # Keep zero yellow on an asymmetric scale with a linear color bar.
        zero = -low / (high - low)
        palette = list(zip([0, zero / 2, zero, (1 + zero) / 2, 1], palette))
    cmap = colors.LinearSegmentedColormap.from_list(name, palette, N=512)
    cmap.set_bad('#e7ebef')
    recovery = {key(r): r for r in load(root, 'recovery')}
    fig, axes = plt.subplots(1, 1 + len(ARMS), figsize=(7.25, 4.15), sharey=True)
    fig.subplots_adjust(left=.108, bottom=.265, top=.788, right=.901, wspace=.095)
    fig.text(.5, .925, english if en else zh, ha='center', fontproperties=font, fontsize=10)
    axes[0].set_ylabel('Entry demand (veh/h)' if en else '入口请求量（辆/h）',
                       fontproperties=font)
    baseline = axes[0]
    baseline.set_title('Recovery without VSL (s)' if en else '自然恢复用时（秒）', fontproperties=font, pad=7)
    baseline.pcolormesh(np.zeros((len(demand), len(minutes))), cmap=colors.ListedColormap(['#e7edf2']),
                        edgecolors='white', linewidth=.45)
    baseline.set_ylim(len(demand), 0)
    baseline.set_xticks(np.arange(len(minutes)) + .5, minutes)
    baseline.tick_params(length=0, labelsize=8)
    baseline.spines[:].set_visible(False)
    for i, q in enumerate(demand):
        for j, d in enumerate(minutes):
            seconds = recovery['V1', q, d]['natural_recovery_s']
            baseline.text(j+.5, i+.5, f'{seconds:.1f}', ha='center', va='center', fontsize=8.5)
    for ax, (arm, (label, *_)) in zip(axes[1:], ARMS.items()):
        ax.set_title(label, pad=7, fontsize=8.8)
        grid = np.array([[values[arm, q, d] if active[arm, q, d] else np.nan
                          for d in minutes] for q in demand])
        im = ax.pcolormesh(grid, cmap=cmap, vmin=low, vmax=high,
                           edgecolors='white', linewidth=.45)
        ax.set_ylim(len(demand), 0)
        ax.set_xticks(np.arange(len(minutes)) + .5, minutes)
        ax.set_yticks(np.arange(len(demand)) + .5, demand)
        ax.tick_params(length=0, labelsize=8)
        ax.spines[:].set_visible(False)
        for i, q in enumerate(demand):
            for j, d in enumerate(minutes):
                v = grid[i, j]
                color, text = '#596677', '—'
                if np.isfinite(v):
                    rgb = cmap(im.norm(v))[:3]
                    linear = [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
                              for c in rgb]
                    color = 'white' if np.dot(linear, [.2126, .7152, .0722]) < .179 else 'black'
                    text = f'{v:.{decimals}f}'.replace('-', '−')
                if name == 'recovery':
                    seconds = recovery[arm, q, d]['controlled_recovery_s']
                    ax.text(j+.5, i+.737, f'({seconds:.1f})', ha='center', va='center',
                            fontsize=7.3, color=color)
                ax.text(j + .5, i + (.33 if name == 'recovery' else .5), text, va='center', ha='center', fontsize=8.5, color=color)
                if 0 < active[arm, q, d] < 1:
                    ax.plot(j + .865, i + .225, '^', ms=3.4, mew=0, color=color)
    bar = fig.colorbar(im, cax=fig.add_axes([.919, .265, .016, .523]), ticks=ticks)
    bar.solids.set_rasterized(False)
    bar.ax.tick_params(labelsize=8, direction='out', length=2)
    fig.text(.5, .169, 'Lane blockage duration (min)' if en else '占道时长（分钟）',
             ha='center', fontproperties=font)
    caption = ('The left panel shows mean recovery time without VSL. Colors apply only to the two speed limit strategies.'
               if en else '左栏为不追加限速时的平均散堵用时，右侧色标仅适用于两种限速策略。')
    if name == 'recovery':
        caption = ('Colored cells show seconds saved. Parentheses give mean recovery time in seconds under each strategy.'
                   if en else '彩色格上行为比自然恢复提前的秒数，括号内为采用该策略后的平均散堵用时（秒）。')
    fig.text(.5, .104, caption, ha='center', fontproperties=font, fontsize=8)
    note = ('Five start times per cell.  —  No speed limit applied.     ▲  Applied at some start times only.'
            if en else '每格含 5 个事故时刻。灰色横线表示均未限速，三角表示仅部分时刻限速。')
    fig.text(.5, .053, note, ha='center', fontproperties=font, fontsize=8)
    save(fig, root, name + '_heatmap', 'en' if en else 'zh')


if __name__ == '__main__':
    with TemporaryDirectory() as tmp:
        for en, font in [(False, chinese(tmp)), (True, fm.FontProperties(family='STIXGeneral', size=9))]:
            for name in METRICS:
                profile(name, font, en)
                heatmap(name, font, en)

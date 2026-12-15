"""Render four figures in Chinese and English from split CSVs. Set CJK_FONT to a TTF if needed."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import numpy as np

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent))
from plot_common import chinese, load, save
from matplotlib import pyplot as plt, font_manager as fm, colors


def draw(name, font, lang):
    en = lang == 'en'
    flow = name == 'flow'
    field, factor = ('flow_veh_h', 1) if flow else ('wave_rate', 100)
    label = '路中断面流量（辆/h）' if flow else '拥堵波发生率（%）'
    if en:
        label = 'Midpoint flow (veh/h)' if flow else 'Congestion wave incidence (%)'
    ink = '#084664' if flow else '#872e15'
    palette = ['#a71930','#eb7957','#fff2b0','#83cc8c','#00683e']
    cmap = colors.LinearSegmentedColormap.from_list(name, palette if flow else palette[::-1])
    ps, qs = list(range(0,31,5)), list(range(6000,7501,100))
    profile = {r['aggressive_share_pct']: r for r in load(root, name + '_profile')}
    def values(suffix):
        return np.array([profile[p][field + suffix] * factor for p in ps])
    curve = plt.figure(figsize=(4.4,3.6))
    table = plt.figure(figsize=(5.1,5.1))
    a = curve.add_axes([.173,.236,.78,.65])
    b = table.add_axes([.155,.18,.68,.73])
    mean_title = '入口请求量为 6000–6400 辆/h 时的' + ('平均断面流量' if flow else '拥堵波发生率')
    grid_title = '各档入口需求的' + ('断面流量（辆/h）' if flow else '拥堵波发生率（%）')
    if en:
        mean_title = ('Mean flow' if flow else 'Wave incidence') + ' at entry demands of 6000–6400 veh/h'
        grid_title = ('Midpoint flow (veh/h)' if flow else 'Congestion wave incidence (%)') + ' by entry demand'
    share = 'Share of drivers accepting smaller gaps (%)' if en else '加塞型司机占比（%）'
    demand = 'Entry demand (veh/h)' if en else '入口请求量（辆/h）'
    interval = ('Error bars show 95% bootstrap confidence intervals across seeds.'
                if en else '误差线表示按种子重采样的 95% 置信区间')
    backlog = ('●  The entry queue grew persistently in at least 11 of 20 runs.'
               if en else '●  表示 20 次模拟中至少 11 次出现持续入口积压')
    for axis, title in [(a,mean_title), (b,grid_title)]:
        axis.set_title(title, fontproperties=font, pad=10)
        axis.set_xlabel(share, fontproperties=font, labelpad=4)
    y = values('')
    a.errorbar(ps, y, yerr=[y-values('_low'),values('_high')-y], fmt='o-',
               lw=1.25, color=ink, ms=4.4, mfc='white', mew=1, capsize=3, elinewidth=.9)
    a.set(xticks=ps, xlim=(-2,32), ylim=(5200,6400) if flow else (-3,103),
          yticks=range(5200,6401,200) if flow else range(0,101,20))
    a.set_ylabel(label,fontproperties=font)
    a.grid(axis='y',lw=.45,color='#d5dadd')
    a.spines[['top','right']].set_visible(False)
    matrix = {(r['demand_veh_h'],r['aggressive_share_pct']):r[field]*factor for r in load(root, name)}
    marks = {(r['demand_veh_h'],r['aggressive_share_pct']) for r in load(root, 'backlog') if r['n_backlog']>r['n_runs']/2}
    grid = np.array([[matrix[q,p] for p in ps] for q in qs])
    im = b.pcolormesh(range(len(ps)), range(len(qs)), grid, shading='nearest',
                      cmap=cmap, vmin=2600 if flow else 0, vmax=6500 if flow else 100)
    b.invert_yaxis()
    bar = table.colorbar(im, cax=table.add_axes([.862,.18,.025,.73]),
                         ticks=[2600,3200,3800,4400,5000,5600,6200,6500] if flow else range(0,101,10))
    bar.solids.set_rasterized(False)
    bar.ax.tick_params(labelsize=8, direction='out',length=2)
    b.set_xticks(range(len(ps)), ps)
    b.set_yticks(range(len(qs)), qs)
    b.set_ylabel(demand,fontproperties=font)
    b.tick_params(length=0, labelsize=8)
    b.set_xticks(np.arange(.5,7),minor=True)
    b.set_yticks(np.arange(.5,16),minor=True)
    b.tick_params(which='minor',length=0)
    b.grid(which='minor',color='white',lw=.45)
    for i,q in enumerate(qs):
        for j,p in enumerate(ps):
            v = grid[i,j]
            rgb = cmap(im.norm(v))[:3]
            linear = [c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4 for c in rgb]
            color = 'white' if np.dot(linear,[.2126,.7152,.0722]) < .179 else 'black'
            b.text(j,i,f'{v:.0f}',ha='center',va='center',fontsize=7.5,color=color)
            if (q,p) in marks:
                b.plot(j+.37,i-.27,'o',ms=1.65,mew=0,color=color)
    curve.text(.55,.04,interval,ha='center',fontproperties=font,fontsize=8)
    table.text(.5,.035,backlog,ha='center',fontproperties=font,fontsize=8)
    for figure, suffix in [(curve,'profile'),(table,'heatmap')]:
        save(figure, root, f'{name}_{suffix}', lang)


if __name__ == '__main__':
    with TemporaryDirectory() as tmp:
        font = chinese(tmp)
        for name in ['flow','wave']:
            draw(name, font, 'zh')
            draw(name, fm.FontProperties(family='STIXGeneral', size=9), 'en')

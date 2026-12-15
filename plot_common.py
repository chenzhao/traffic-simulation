"""Shared styling, CSV handling and accessible vector export."""
from pathlib import Path
import json
import csv
from xml.sax.saxutils import escape
import os
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt, font_manager as fm


mpl.rcParams.update({
    'font.family': 'STIXGeneral', 'font.size': 9, 'axes.linewidth': .6,
    'xtick.direction': 'in', 'ytick.direction': 'in', 'xtick.major.width': .6,
    'ytick.major.width': .6, 'pdf.fonttype': 42, 'ps.fonttype': 42,
    'mathtext.fontset': 'stix', 'savefig.facecolor': 'white',
})


def chinese(tmp):
    path = os.getenv('CJK_FONT')
    song = Path('/System/Library/Fonts/Supplemental/Songti.ttc')
    if not path and song.exists():
        from fontTools.ttLib import TTFont
        path = Path(tmp) / 'song.ttf'
        TTFont(song, fontNumber=6).save(path)
    if not path:
        path = fm.findfont('Noto Sans CJK SC', fallback_to_default=False)
    return fm.FontProperties(fname=path, size=9)


def load(root, name):
    with (root / (name + '.csv')).open(encoding='utf-8', newline='') as f:
        return [{k: v if k in ('strategy_id', 'cohort') else float(v)
                 for k, v in r.items()} for r in csv.DictReader(f)]


def save(fig, root, name, lang):
    meta = json.loads((root / 'metadata.json').read_text(encoding='utf-8'))
    spec = meta['figures'][name]
    info = spec[lang]
    path = root / info['file']
    title = escape(info['title'])
    desc = escape(info['description'] + ' CSV: ' + ', '.join(spec['sources']))
    # Preserve existing Matplotlib element IDs for the original flow and wave figures.
    salt = name.split('_')[0] if root.name == 'ghost-grid-expanded' else name
    with mpl.rc_context({'svg.hashsalt': 'sumo-' + salt, 'svg.fonttype': 'path'}):
        fig.savefig(path, metadata={'Date': None})
    plt.close(fig)
    # Keep labels as outlines, but expose a native SVG title and description.
    svg = path.read_text(encoding='utf-8')
    start = svg.index('<svg ')
    end = svg.index('>', start)
    attrs = f' lang="{lang}" role="img" aria-labelledby="title desc"'
    labels = f'\n <title id="title">{title}</title>\n <desc id="desc">{desc}</desc>'
    svg = svg[:end] + attrs + '>' + labels + svg[end+1:]
    if root.name == 'incident-vsl':
        svg = '\n'.join(s.rstrip() for s in svg.splitlines()) + '\n'
    path.write_text(svg, encoding='utf-8')

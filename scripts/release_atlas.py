"""Build the linked matchup diagrams and their downloadable sheet."""
from html import escape
from math import cos, sin, pi
from pathlib import Path
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parents[1]
chart = ET.parse(root / '_includes/chakra-chart.svg')
seals = {}
for link in chart.findall('.//{*}a'):
    label = link.find('{*}text')
    if label is None:
        continue
    jp = label.find('{*}tspan')
    if jp is not None:
        tint = re.search(r'--tint:(#[a-fA-F0-9]+)', link.get('style')).group(1)
        seals[label.text] = (jp.text, link.get('href'), tint, link.get('data-parents'))

cycles = [['Fire', 'Wind', 'Lightning', 'Earth', 'Water']]
for line in (root / '_data/release_cycles.yml').read_text().splitlines():
    cycles.append(line.removeprefix('- [').removesuffix(']').split(', '))


def diagram(names):
    count = len(names)
    if count == 5:
        points = [(180, 28), (294, 108), (270, 212), (90, 212), (66, 108)]
    elif count == 4:
        points = [(89, 54), (271, 54), (271, 171), (89, 171)]
    else:
        points = [(180 + 134*sin(i*2*pi/count), 108 - 78*cos(i*2*pi/count)) for i in range(count)]
    parts = []
    # Clip each arrow to the label boxes, leaving a little space at both ends.
    for i, (x, y) in enumerate(points):
        a, b = points[(i+1) % count]
        dx, dy = a-x, b-y
        length = (dx*dx+dy*dy)**0.5
        ux, uy = dx/length, dy/length
        gap = min(61/max(abs(ux), .001), 26/max(abs(uy), .001)) + 4
        sx, sy, tx, ty = x+ux*gap, y+uy*gap, a-ux*gap, b-uy*gap
        parts.append(f'<path d="M{sx:.1f} {sy:.1f} L{tx:.1f} {ty:.1f} m{-ux*8-uy*4:.1f} {-uy*8+ux*4:.1f} L{tx:.1f} {ty:.1f} l{-ux*8+uy*4:.1f} {-uy*8-ux*4:.1f}" fill="none" stroke="#96aab4" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>')
    for i, (name, (x, y)) in enumerate(zip(names, points)):
        jp, href, tint, parents = seals[name]
        info = f'{name} beats {names[(i+1)%count]}. Weak against {names[i-1]}.'
        if parents:
            info += ' Parent natures: ' + parents + '.'
        parts.append(f'<a href="{href}" aria-label="{escape(info)}"><title>{escape(info)}</title><g transform="translate({x:.1f} {y:.1f})"><rect x="-59" y="-23" width="118" height="46" rx="9" fill="#192429" stroke="{tint}" stroke-width="1.5"/><text text-anchor="middle" fill="{tint}" y="-1" font-size="{13 if len(name) > 12 else 15}" font-weight="bold">{name}</text><text text-anchor="middle" fill="#e2eaeb" y="16" font-size="12">{jp}</text></g></a>')
    return '\n'.join(parts)


cards = [diagram(c) for c in cycles]
def panel(c, card):
    return f'<svg viewBox="0 0 360 {245 if len(c) == 5 else 210}" role="group" aria-label="{", ".join(c)}" xmlns="http://www.w3.org/2000/svg" font-family="sans-serif">{card}</svg>'

html = ['<section class="release-matchups" id="release-matchups"><h2>Elemental matchups</h2><p>Follow the arrow to see which element wins. Fire → Wind means Fire beats Wind.</p>']
for i, (c, card) in enumerate(zip(cycles, cards)):
    if i in (0, 1):
        html.append('<h3>' + ('Basic natures' if i == 0 else 'Advanced and Feral Releases') + '</h3><div class="matchup-grid">')
    html.append(panel(c, card))
    if i in (0, len(cards)-1):
        html.append('</div>')
html.append('</section>')
(root / '_includes/release-matchups.html').write_text('\n'.join(html)+'\n')

sheet = ['<svg xmlns="http://www.w3.org/2000/svg" width="800" height="1100" font-family="DejaVu Sans, sans-serif"><rect width="800" height="1100" fill="#10181c"/>']
def heading(title, y, size):
    sheet.append(f'<text x="26" y="{y}" fill="#f2f6f5" font-size="{size}" font-weight="bold">{title}</text>')
heading('Elemental matchups', 43, 31)
heading('Follow the arrow. Fire → Wind means Fire beats Wind.', 74, 17)
heading('Basic natures', 112, 20)
heading('Advanced and Feral Releases', 395, 20)
for i, card in enumerate(cards):
    x, y = (205, 121) if i == 0 else (205 if i == 5 else 20 + (i-1)%2*390, 412 + (i-1)//2*225)
    static_card = re.sub(r'<a [^>]+>', '<g>', card).replace('</a>', '</g>')
    sheet.append(f'<g transform="translate({x} {y})">{static_card}</g>')
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / 'atlas.svg'
    path.write_text('\n'.join(sheet)+'</svg>')
    subprocess.run(['inkscape', str(path), '--export-width=1600', '--export-filename='+str(root/'assets/img/elemental-matchups.png')], check=True)

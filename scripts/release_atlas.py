"""Export the full atlas and its elemental detail from the live SVG."""
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SVG = '{http://www.w3.org/2000/svg}'

def export():
    source = (ROOT / '_includes/chakra-chart.svg').read_text()
    # Resolve the site's theme for transparent exports. In the site these colors
    # continue to follow the reader's theme.
    for name, color in [('text', '#eef1f1'), ('bg', '#101417'), ('dim', '#899498')]:
        source = source.replace(f'var(--{name})', color)
    source = re.sub(r'color-mix\(in srgb, (#[0-9a-f]+) \d+%, #[0-9a-f]+\)', r'\1', source)
    root = ET.fromstring(source)
    ET.register_namespace('', SVG[1:-1])
    root.set('font-family', 'DejaVu Sans, sans-serif')
    for parent in root.iter():
        for child in list(parent):
            if child.get('class') in ('seal-aura', 'seal-dust'):
                parent.remove(child)
            elif child.tag == SVG+'a':
                child.tag = SVG+'g'
                child.attrib.pop('href', None)
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / 'atlas.svg'
        for filename, view, width in [('jutsu-atlas', '0 0 2000 2490', 4000),
                                      ('elemental-matchups', '0 0 2000 1670', 2800)]:
            if filename == 'elemental-matchups':
                root.remove(root.find(f"{SVG}g[@id='chakra-schools']"))
            root.set('viewBox', view)
            root.set('width', view.split()[2])
            root.set('height', view.split()[3])
            path.write_bytes(ET.tostring(root, encoding='utf-8'))
            subprocess.run(['inkscape', str(path), f'--export-width={width}',
                            '--export-filename='+str(ROOT/'assets/img'/(filename+'.png'))], check=True)

if __name__ == '__main__':
    export()

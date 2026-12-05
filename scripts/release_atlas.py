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
        for filename, view, width in [('jutsu-atlas', '0 0 2000 2040', 4000),
                                      ('elemental-matchups', '100 0 1800 1310', 2800)]:
            if filename == 'elemental-matchups':
                # The detail ends at the last elemental seal, above the combat schools.
                for child in list(root):
                    if child.get('d') == 'M1000 615 V1480':
                        root.remove(child)
                    if child.tag == SVG+'path' and child.get('d', '').startswith('M 1000.0 1480.0'):
                        start = list(root).index(child)
                        legend = next(i for i, item in enumerate(root) if item.get('points', '').startswith('815.0 45.0'))
                        for item in list(root)[start:legend]:
                            root.remove(item)
                        break
            root.set('viewBox', view)
            root.set('width', view.split()[2])
            root.set('height', view.split()[3])
            path.write_bytes(ET.tostring(root, encoding='utf-8'))
            subprocess.run(['inkscape', str(path), f'--export-width={width}',
                            '--export-filename='+str(ROOT/'assets/img'/(filename+'.png'))], check=True)

if __name__ == '__main__':
    export()

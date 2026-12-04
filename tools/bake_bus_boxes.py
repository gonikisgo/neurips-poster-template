"""Bake the ReImageNet boxes into the card-1 bus photo (public/assets/ex-bus-boxes.png).

The boxes used to be an SVG overlay with vector-effect="non-scaling-stroke", which Figma does not
support; baked into the image they cannot drift or change thickness on export.

Boxes are read from BUS_BOXES in src/App.tsx (image's own 500 x 375 px). The output has the size
the photo is shown at on the poster (H = 1750 px), so the 18 px stroke stays 18 poster px.
Re-run after editing BUS_BOXES:  python3 tools/bake_bus_boxes.py   (needs Pillow)
"""
import re
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'public/assets/ex-bus.jpg'
OUT = ROOT / 'public/assets/ex-bus-boxes.png'
H = 1750  # BusExample's H in App.tsx
STROKE = 18  # poster px, centred on the box edge
RED = (224, 65, 47)  # P.red (comic palette, #e0412f)
CROWD = (135, 70, 174)  # ATTR.crowd (#8746ae): crowd boxes
SS = 4  # supersampling for anti-aliased edges

app = (ROOT / 'src/App.tsx').read_text()
block = re.search(r'const BUS_BOXES[^=]*=\s*\[(.*?)\n\]', app, re.S).group(1)
boxes = [
    ([float(v) for v in m.group(1).split(',')], bool(m.group(2)))
    for m in re.finditer(r'b:\s*\[([^\]]+)\](\s*,\s*crowd:\s*true)?', block)
]
assert boxes, 'no BUS_BOXES found in App.tsx'

photo = Image.open(SRC).convert('RGB')
k = H / photo.height
size = (round(photo.width * k), H)
img = photo.resize(size, Image.LANCZOS)

for color in (RED, CROWD):
    mask = Image.new('L', (size[0] * SS, size[1] * SS), 0)
    for (x1, y1, x2, y2), crowd in boxes:
        if (CROWD if crowd else RED) != color:
            continue
        o = [v * k * SS for v in (x1, y1, x2, y2)]
        h = STROKE / 2 * SS
        ring = Image.new('L', mask.size, 0)  # one ring per box, so a box never clears another's stroke
        d = ImageDraw.Draw(ring)
        d.rectangle([o[0] - h, o[1] - h, o[2] + h, o[3] + h], fill=255)
        if o[2] - o[0] > 2 * h and o[3] - o[1] > 2 * h:
            d.rectangle([o[0] + h, o[1] + h, o[2] - h, o[3] - h], fill=0)
        mask = ImageChops.lighter(mask, ring)
    img.paste(Image.new('RGB', size, color), (0, 0), mask.resize(size, Image.BOX))

img.save(OUT, optimize=True)
print(f'{OUT.relative_to(ROOT)}: {size[0]}x{size[1]}, {len(boxes)} boxes, {OUT.stat().st_size / 1e6:.1f} MB')

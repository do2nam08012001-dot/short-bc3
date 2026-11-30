"""End-of-batch thumbnail sheet for the owner (rounded cards on navy, side by side).
  python pipeline/thumb_sheet.py out.jpg stories/<slug1> stories/<slug2> ...
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw

out, stories = Path(sys.argv[1]), sys.argv[2:]
assert stories, __doc__
cw, ch, gap, pad = 380, 676, 22, 30
sheet = Image.new("RGB", (pad * 2 + len(stories) * cw + (len(stories) - 1) * gap, ch + pad * 2), (14, 22, 42))
mask = Image.new("L", (cw, ch), 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, cw - 1, ch - 1), 14, fill=255)
for k, s in enumerate(stories):
    im = Image.open(Path(s) / "out" / "thumbnail.jpg").convert("RGB").resize((cw, ch), Image.LANCZOS)
    sheet.paste(im, (pad + k * (cw + gap), pad), mask)
sheet.save(out, quality=92)
print(out)

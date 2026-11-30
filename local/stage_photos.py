"""Management chat, after picking photos: bake out/picks.json into script.json and stage the photos for Drive.

  python local/stage_photos.py stories/<slug>     # then: bash local/drive.sh send-dir <slug> stories/<slug>/out/stage

Every beat without "img" gets "img": "ai/bNN.jpg" (the cloud pulls Drive inputs/<slug>/ into stories/<slug>/ai/),
and the picked candidate is copied to out/stage/bNN.jpg. The cloud never searches for photos itself.
"""
import json, shutil, sys
from pathlib import Path

story = Path(sys.argv[1]); out = story / "out"; stage = out / "stage"; stage.mkdir(parents=True, exist_ok=True)
s = json.loads((story / "script.json").read_text(encoding="utf-8"))
picks = json.loads((out / "picks.json").read_text(encoding="utf-8"))
for i, b in enumerate(s["beats"]):
    img = b.get("img", "")
    if img.startswith("ai/0"): continue                       # owner's AI image, already on Drive
    if img.startswith("out/cand/"): src = story / img           # cross-beat pick written by hand
    else: src = out / "cand" / f"b{i}_{int(picks.get(str(i), 0))}.jpg"
    assert src.exists(), f"beat {i}: missing {src}"
    name = f"b{i:02d}.jpg"; shutil.copyfile(src, stage / name); b["img"] = f"ai/{name}"
(story / "script.json").write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8")
missing = [i for i, b in enumerate(s["beats"]) if not b.get("img")]
assert not missing, f"beats without img: {missing}"
print(story.name, "staged", len(list(stage.glob('b*.jpg'))), "photos")

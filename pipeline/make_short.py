"""short-sport-3: build one 9:16 YouTube Short from a story folder.

  python pipeline/make_short.py fetch  stories/<slug>   # photo candidates + contact sheets
  python pipeline/make_short.py pick   stories/<slug> "1=0 2=3 6=b5_2"   # picks.json (bJ_K = another beat's candidate)
  python pipeline/make_short.py render stories/<slug>   # out/short.mp4 + out/thumbnail.jpg

story/script.json (see stories/_template/script.json). Top level "cast": {"大谷": {"g": "m", "age": 32}}. Each beat:
  {"ja": "line1|line2", "emo": "sad" | ["whisper","sad"], "vi": "...", "q": "search query", "t": "month",
   "hl": ["keyword"], "img": "ai/01.jpg" (optional user-made AI image), "sfx": "reveal" (optional),
   "speaker": "大谷" (optional: character line, voiced by cast age/gender)}
"""
import io, json, os, re, shutil, subprocess, sys, time, wave
from pathlib import Path
import numpy as np, requests
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS, SR = 1080, 1920, 30, 48000
NARRATOR = "Sadaltager"  # owner's pick 2026-11-25: male documentary narrator (voice C)
# Character voices picked by gender + age (cast in script.json: {"大谷": {"g": "m", "age": 32}})
GEMINI_CAST = {("m", 0): "Puck", ("m", 1): "Iapetus", ("m", 2): "Algenib", ("f", 0): "Leda", ("f", 1): "Kore", ("f", 2): "Sulafat"}
# Fallback (free, cloud, no key): Microsoft Edge neural voices, age via pitch/rate
EDGE_NARRATOR = ("ja-JP-NanamiNeural", "+12%", "+0Hz")
EDGE_CAST = {("m", 0): ("ja-JP-KeitaNeural", "+8%", "+4Hz"), ("m", 1): ("ja-JP-KeitaNeural", "+4%", "+0Hz"), ("m", 2): ("ja-JP-KeitaNeural", "-4%", "-8Hz"),
             ("f", 0): ("ja-JP-NanamiNeural", "+10%", "+10Hz"), ("f", 1): ("ja-JP-NanamiNeural", "+6%", "+3Hz"), ("f", 2): ("ja-JP-NanamiNeural", "-4%", "-8Hz")}
EDGE_EMO = {"sad": (-10, -3), "joy": (6, 3), "hot": (10, 2), "whisper": (-8, -2), "angry": (8, 0)}  # rate %, pitch Hz offsets
FONT = next((f for f in [os.environ.get("SHORT_FONT", ""), "C:/Windows/Fonts/YuGothB.ttc",  # Windows (local)
                          "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",            # Linux cloud (fonts-noto-cjk)
                          "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc", str(Path(__file__).parent / "fonts" / "NotoSansJP-Bold.ttf")]
             if f and Path(f).exists()), "C:/Windows/Fonts/YuGothB.ttc")
UA = {"User-Agent": "Mozilla/5.0"}
SHOP = re.compile(r"通販|ストア|販売|サンプル|楽天|amazon|価格|商品|送料|shop|store|mercari|メルカリ|オーダー|ヤフオク|キャンペーン|プレゼント", re.I)
# video thumbnails / reaction channels: big burned-in text, wrong person, useless full-screen (2026-11 sheets were ~30% these)
JUNK = re.compile(r"ytimg|youtube|tiktok|海外の反応|まとめ|切り抜き|反応集", re.I)
NEWS = re.compile(r"sponichi|nikkansports|full-count|hochi|sanspo|daily\.co|tospo|baseballking|yahoo|mlb\.com|dodgers|nikkei|asahi|yomiuri|mainichi|sankei|kyodo|jiji|nhk|number\.bunshun|sportiva|npb\.jp|espn|latimes|apnews|reuters|si\.com|cbssports|nbcsports|foxsports|jprime|bunshun|oricon|livedoor", re.I)

STORY = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else None
OUT = CAND = TMP = None
S = B = None


def setup():
    global OUT, CAND, TMP, S, B
    OUT = STORY / "out"; CAND = OUT / "cand"; TMP = OUT / "tmp"
    for d in (OUT, CAND, TMP): d.mkdir(parents=True, exist_ok=True)
    S = json.loads((STORY / "script.json").read_text(encoding="utf-8")); B = S["beats"]


def run(*a):
    if a[0] == "ffmpeg" and "-nostdin" not in a: a = (a[0], "-nostdin") + a[1:]  # never wait on stdin in background jobs
    r = subprocess.run(a, capture_output=True, text=True, encoding="utf-8", errors="ignore")
    if r.returncode: raise RuntimeError(r.stderr[-1500:])


def load_ok(data, min_side=700):
    try:
        im = Image.open(io.BytesIO(data)); im.load(); im = im.convert("RGB")
        return im if min(im.size) >= min_side else None
    except Exception:
        return None


# ---------------- faces / crop ----------------
_DET = None


def faces(im):
    global _DET
    import cv2
    if _DET is None: _DET = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    g = cv2.cvtColor(np.array(im.convert("RGB")), cv2.COLOR_RGB2GRAY)
    s = min(1.0, 900 / max(g.shape)); g = cv2.resize(g, None, fx=s, fy=s) if s < 1 else g
    f = _DET.detectMultiScale(g, 1.1, 6, minSize=(int(min(g.shape) * 0.035),) * 2)
    return [(x / s, y / s, w / s, h / s) for x, y, w, h in f]


def needs_fit(im, fs, tw):
    """A 9:16 crop of a wide photo cuts people (owner 2026-11-20: faces/people lost). Crop only when it keeps most
    of the width, or when there is exactly one big face (a close-up) and the crop holds it with margin."""
    if tw >= im.width * 0.75: return False
    if len(fs) != 1: return True  # several people, or nobody detected (side faces) -> keep the whole photo
    x, y, w, h = fs[0]
    return w < im.width * 0.12 or w * 1.6 > tw  # small face = wide scene with others; or face too big for the crop


def fit_cover(im, fs):
    """Whole photo across the full width (zoomed a bit onto the faces if they allow it) over a blurred copy of itself."""
    bg = im.resize((max(W, int(im.width * H / im.height)), H), Image.LANCZOS)
    bg = bg.crop(((bg.width - W) // 2, 0, (bg.width - W) // 2 + W, H)).filter(ImageFilter.GaussianBlur(28))
    bg = Image.blend(bg, Image.new("RGB", (W, H)), 0.35)
    s = W / im.width; cx = im.width / 2
    if fs:  # zoom up to 1.35x as long as every face + margin stays on screen
        x0 = min(x - w * 0.8 for x, y, w, h in fs); x1 = max(x + w * 1.8 for x, y, w, h in fs)
        x0, x1 = max(0, x0), min(im.width, x1)
        s = W / im.width * min(1.35, max(1.0, im.width / (x1 - x0))); cx = (x0 + x1) / 2
    fg = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    left = int(min(max(cx * s - W / 2, 0), fg.width - W))
    fg = fg.crop((left, 0, left + W, fg.height))
    top = int(min(max(H * 0.40 - fg.height / 2, 0), H - fg.height))  # upper-middle; captions sit at 0.70H
    bg.paste(fg, (0, top))
    return bg.filter(ImageFilter.UnsharpMask(2, 60, 2))


def smart_cover(im):
    """Full-screen 9:16 crop centred on the faces (biggest face weighted), then a light sharpen after upscale.
    Wide photos where a crop would cut people use fit_cover instead."""
    fs = faces(im)
    tw = min(im.width, im.height * W / H); th = tw * H / W
    if needs_fit(im, fs, tw): return fit_cover(im, fs)
    if fs:
        wsum = sum(w * h for _, _, w, h in fs)
        cx = sum((x + w / 2) * w * h for x, y, w, h in fs) / wsum
        cy = sum((y + h / 2) * w * h for x, y, w, h in fs) / wsum
    else:
        cx, cy = im.width / 2, im.height / 2
    left = min(max(cx - tw / 2, 0), im.width - tw)
    top = min(max(cy - th * 0.38, 0), im.height - th)  # faces sit in the upper-middle, captions stay clear
    im = im.crop((int(left), int(top), int(left + tw), int(top + th))).resize((W, H), Image.LANCZOS)
    return im.filter(ImageFilter.UnsharpMask(2, 60, 2))


# ---------------- photo search ----------------
def search(query, n=6, timelimit="month", skip=()):
    """Bing images via ddgs: fresh (timelimit), large, news sites first, must contain a face (people only)."""
    from ddgs import DDGS
    res = []
    for tl in (timelimit, "year"):
        for attempt in range(3):
            try:
                res += list(DDGS().images(query, backend="bing", region="jp-jp", safesearch="moderate", timelimit=tl, max_results=50)); break
            except Exception as e:
                print(f"  search retry {attempt + 1}: {str(e)[:80]}"); time.sleep(3)
        if len(res) >= 25: break
    seen, scored = set(), []
    for r in res:
        url = r.get("image") or ""
        if not url or url in seen or url in skip: continue
        seen.add(url)
        w, h = int(r.get("width") or 0), int(r.get("height") or 0)
        t = (r.get("title") or "") + url + (r.get("url") or "")
        if SHOP.search(t) or JUNK.search(t) or (w and min(w, h) < 700): continue
        scored.append((bool(NEWS.search((r.get("url") or "") + url)) * 2 + (h >= 1100) + (h > w), r))
    scored.sort(key=lambda x: -x[0])
    out = []
    for _, r in scored:
        try:
            resp = requests.get(r["image"], headers=UA, timeout=12)
            if not resp.headers.get("content-type", "").startswith("image"): continue
            im = load_ok(resp.content)
            if im and faces(im): out.append((im, r["image"], r.get("title", "")))
        except Exception:
            continue
        if len(out) >= n: break
    return out


def past_picks():
    """(slug, beat, url, path) of every photo picked for this channel's other videos (owner 02/12: reuse only a few)."""
    for pj in (Path(__file__).resolve().parents[1] / "stories").glob("*/out/picks.json"):
        if pj.parents[1] == STORY: continue
        cj = pj.parent / "cand.json"; meta = json.loads(cj.read_text(encoding="utf-8")) if cj.exists() else {}
        for b, v in json.loads(pj.read_text(encoding="utf-8")).items():
            m = meta.get(b, []); p = pj.parent / "cand" / f"b{b}_{v}.jpg"
            if p.exists(): yield pj.parents[1].name, b, (m[v]["url"] if v < len(m) else None), p


def ahash(p):
    g = Image.open(p).convert("L").resize((8, 8)); m = sum(g.getdata()) / 64
    return sum(1 << i for i, px in enumerate(g.getdata()) if px > m)


def fetch():
    meta, used = {}, {u for _, _, u, _ in past_picks() if u}  # used: no photo repeats across beats or past videos
    for i, b in enumerate(B):
        if b.get("img"): meta[str(i)] = [{"url": b["img"], "title": "user AI image"}]; continue
        q = b.get("q") or S["subject"]
        print(f"beat {i}: {q}")
        meta[str(i)] = []
        for k, (im, url, title) in enumerate(search(q, timelimit=b.get("t", "month"), skip=used)):
            im.save(CAND / f"b{i}_{k}.jpg", quality=92); meta[str(i)].append({"url": url, "title": title}); used.add(url)
    (OUT / "cand.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    sheets(meta)


def sheets(meta, tw=220, th=165, cols=6):
    rows = [i for i in meta if meta[i] and not B[int(i)].get("img")]
    f = ImageFont.truetype(FONT, 22)
    for s in range(0, len(rows), 6):
        chunk = rows[s:s + 6]
        sheet = Image.new("RGB", (cols * tw, len(chunk) * (th + 32)), "white"); d = ImageDraw.Draw(sheet)
        for r, i in enumerate(chunk):
            y = r * (th + 32); d.text((6, y + 4), f"beat {i}: {B[int(i)]['ja'].replace('|', '')[:32]}", font=f, fill="black")
            for k in range(len(meta[i])):
                im = Image.open(CAND / f"b{i}_{k}.jpg"); im.thumbnail((tw - 6, th - 6))
                sheet.paste(im, (k * tw + 3, y + 32)); d.text((k * tw + 6, y + 34), str(k), font=f, fill="red", stroke_width=3, stroke_fill="white")
        sheet.save(OUT / f"sheet{s // 6}.jpg", quality=85)
    print("sheets in", OUT)


def pick():
    """picks "1=0 2=3 6=b5_2" -> out/picks.json; bJ_K borrows another beat's candidate (copied to b<i>_9)."""
    out = {}
    for tok in sys.argv[3].split():
        b, v = tok.split("=")
        if v.startswith("b"): shutil.copyfile(CAND / f"{v}.jpg", CAND / f"b{b}_9.jpg"); v = "9"
        assert (CAND / f"b{b}_{v}.jpg").exists(), f"beat {b}: no candidate {v}"
        out[b] = int(v)
    need = {str(i) for i, b in enumerate(B) if not b.get("img")}
    assert need <= set(out), f"beats without a pick: {sorted(need - set(out), key=int)}"
    # 2026-12-01: Watson omikuji showed one Yamamoto photo twice (copies from different URLs) -> refuse near-duplicates
    # 02/12 owner: a few photos from other videos are OK, but not so many that videos look alike -> max REUSE per video
    REUSE = 2
    past = {f"{slug} beat {b}": ahash(p) for slug, b, _, p in past_picks()}
    seen, bad, reused = {}, [], []
    for b, v in sorted(out.items(), key=lambda kv: int(kv[0])):
        h = ahash(CAND / f"b{b}_{v}.jpg")
        near = lambda d: next((k for k, x in d.items() if bin(h ^ x).count("1") <= 4), None)
        if (d := near(seen)): bad.append(f"beat {b} repeats the photo of {d}")
        elif (d := near(past)): reused.append(f"beat {b} = {d}")
        seen[f"beat {b}"] = h
    if len(reused) > REUSE: bad += [f"{len(reused)} photos from other videos (max {REUSE}): " + ", ".join(reused)]
    assert not bad, "pick another photo:\n  " + "\n  ".join(bad)
    if reused: print("reused from other videos:", ", ".join(reused))
    (OUT / "picks.json").write_text(json.dumps(out), encoding="utf-8"); print("picks ok", len(out))


# ---------------- text ----------------
def draw_runs(d, x, y, runs, inner, outer, shadow):
    for text, fill, f in runs:
        if shadow: d.text((x + 6, y + 8), text, font=f, fill=shadow, stroke_width=inner + 4, stroke_fill=shadow)
        if outer: d.text((x, y), text, font=f, fill=outer, stroke_width=inner + 8, stroke_fill=outer)
        d.text((x, y), text, font=f, fill=fill, stroke_width=inner, stroke_fill="black")
        x += d.textlength(text, font=f)


CAP_Y, CAP_H = int(H * 0.70), 360  # caption band centre and height (small layer = faster overlay)


def caption_png(line, hl, quote, path, y_center=CAP_H // 2):
    """One spoken line at a time, big. Dialogue = yellow; keywords = orange and 12% bigger."""
    size = 96 if quote else 88
    im = Image.new("RGBA", (W, CAP_H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    while True:
        f, fb = ImageFont.truetype(FONT, size), ImageFont.truetype(FONT, int(size * 1.12))
        parts = [p for p in re.split("(" + "|".join(map(re.escape, hl)) + ")", line) if p] if hl else [line]
        base = "#FFE14D" if quote else "#FFFFFF"
        runs = [(p, "#FF9F1A", fb) if p in hl else (p, base, f) for p in parts]
        wl = sum(d.textlength(t, font=ff) for t, _, ff in runs)
        if wl <= W - 70 or size <= 56: break
        size -= 4
    draw_runs(d, (W - wl) / 2, y_center - size // 2, runs, 10, None, (0, 0, 0, 160))
    im.save(path)


THUMB_FONT = Path(__file__).parent / "fonts" / "NotoSansJP-VF.ttf"  # OFL; Black weight = bold but easy to read


def thumb_font(size):
    if not THUMB_FONT.exists(): return ImageFont.truetype(FONT, size)
    f = ImageFont.truetype(str(THUMB_FONT), size); f.set_variation_by_name("Black"); return f


def make_thumbnail(src, lines, out):
    """Owner-approved style "A" (2026-11-20): the owner's AI image full frame; both lines stacked at the TOP;
    line 1 yellow, line 2 red, thick black + white outlines and a drop shadow; Noto Sans JP Black."""
    img = Image.open(src).convert("RGB")
    s = max(W / img.width, H / img.height)
    img = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
    img = img.crop(((img.width - W) // 2, (img.height - H) // 2, (img.width - W) // 2 + W, (img.height - H) // 2 + H)).convert("RGBA")
    a = np.zeros((H, W), np.float32); t = int(H * 0.42)  # soft dark only behind the title block
    a[:t] = (np.linspace(1, 0, t) ** 1.3 * 0.7)[:, None]
    img = Image.alpha_composite(img, Image.fromarray(np.dstack([np.zeros((H, W, 3), np.uint8), (a * 255).astype(np.uint8)]), "RGBA"))

    def fit(text, size):
        while thumb_font(size).getlength(text) > W - 90 and size > 40: size -= 4
        return thumb_font(size)

    # 2026-11-26 owner: title lower (YouTube's "New" badge covers the top), both lines balanced in size
    l2 = lines[1] if len(lines) > 1 else ""
    f1 = fit(lines[0], 150); f2 = fit(l2, 140) if l2 else f1
    s1 = min(f1.size, int(f2.size * 1.15)); s2 = min(f2.size, s1)  # line 1 at most 15% bigger, never smaller
    d = ImageDraw.Draw(img); y = int(H * 0.11)
    for text, size, fill, inner, outer, iw, ow in [(lines[0], s1, "#FFE600", "black", "white", 14, 26),
                                                    (l2, s2, "#FF2B2B", "white", "black", 9, 22)]:
        if not text: continue
        f = thumb_font(size); x = (W - f.getlength(text)) / 2
        d.text((x + 7, y + 9), text, font=f, fill=(0, 0, 0, 160), stroke_width=ow, stroke_fill=(0, 0, 0, 160))
        d.text((x, y), text, font=f, fill=outer, stroke_width=ow, stroke_fill=outer)
        d.text((x, y), text, font=f, fill=fill, stroke_width=iw, stroke_fill=inner)
        y += int(f.size * 1.28)
    img.convert("RGB").save(out, quality=95)


def title_png(lines, path):
    """Thumbnail/opening title: line 1 yellow at the top, line 2 red at the bottom (JP variety style)."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for k, (ln, fill, y) in enumerate(zip(lines, ["#FFE14D", "#FF2D2D"], [int(H * 0.10), int(H * 0.80)])):
        size = 132
        while d.textlength(ln, font=ImageFont.truetype(FONT, size)) > W - 50: size -= 6
        f = ImageFont.truetype(FONT, size)
        draw_runs(d, (W - d.textlength(ln, font=f)) / 2, y, [(ln, fill, f)], 13, "white", None)
    im.save(path)


def shade_png(path):
    """Soft dark gradient behind captions so white text reads on any photo."""
    a = np.zeros((H, W), np.uint8); y0 = int(H * 0.55)
    a[y0:] = (np.linspace(0, 1, H - y0) ** 1.4 * 190).astype(np.uint8)[:, None]
    Image.fromarray(np.dstack([np.zeros((H, W, 3), np.uint8), a]), "RGBA").save(path)


# ---------------- audio ----------------
def age_band(age): return 0 if age < 26 else 1 if age < 46 else 2


def cast_key(speaker):
    c = (S.get("cast") or {}).get(speaker, {"g": "m", "age": 30})
    return (c.get("g", "m"), age_band(c.get("age", 30)))


def synth_lines(lines, emos, speakers):
    """Gemini (Erinome + age-matched character voice) first; Edge TTS when Gemini is out of free quota."""
    try:
        return gemini_tts_lines(lines, emos, speakers)
    except Exception as e:
        print(f"  Gemini TTS unavailable ({str(e)[:80]}) -> Edge TTS fallback")
        return [edge_tts_line(l, e, s) for l, e, s in zip(lines, emos, speakers)]


def edge_tts_line(text, emo, speaker):
    import asyncio, edge_tts, tempfile
    voice, rate, pitch = EDGE_CAST[cast_key(speaker)] if speaker else EDGE_NARRATOR
    dr, dp = EDGE_EMO.get(emo, (0, 0))
    rate = f"{int(rate.rstrip('%')) + dr:+d}%"; pitch = f"{int(pitch.rstrip('Hz')) + dp:+d}Hz"
    fd, name = tempfile.mkstemp(suffix=".mp3"); os.close(fd)  # Windows can't delete a file whose handle is still open
    mp3 = Path(name); wav = mp3.with_suffix(".wav")
    asyncio.run(edge_tts.Communicate(text, voice, rate=rate, pitch=pitch).save(str(mp3)))
    run("ffmpeg", "-nostdin", "-y", "-i", str(mp3), "-ac", "1", "-ar", str(SR), str(wav))
    x = read_wav(wav); mp3.unlink(); wav.unlink()
    e = np.abs(x) > 0.01
    return x[np.argmax(e): len(x) - np.argmax(e[::-1])] if e.any() else x


# 2026-11-25: viewers called the hyped sports-MC read "しゃべり… ナレーションのトーン最悪" -> documentary storytelling:
# calm, warm, natural; emotion only where the beat asks for it (never sleepy, never variety-show).
# 2026-11-26 viewer on Watson: "内緒話みたいなナレーション" -> no "softly/quietly/声を落として" cues: they make Gemini whisper.
EMO_JA = {"n": "自然に、落ち着いて", "flat": "淡々と", "sad": "しみじみと、はっきりした声で", "joy": "温かく、明るめに",
          "hot": "少し力を込めて", "whisper": "低めの声で緊張感を込めて（ささやかない）", "angry": "強めに"}


EMO_TAG = {"n": "warm, sincere", "flat": "calm", "sad": "moved, full clear voice", "joy": "warmly, with a smile", "hot": "with feeling",
           "whisper": "lower pitch, building tension, full voice", "angry": "firmly"}


def env_key(name):
    import os
    v = os.environ.get(name)
    if v: return v
    try:  # setx writes HKCU\Environment; already-running apps don't see it until restart
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k: return winreg.QueryValueEx(k, name)[0]
    except Exception:
        return None


def gemini_tts_lines(lines, emos, speakers):
    """Cloud voice: ONE Gemini TTS call reads the whole script (free tier allows ~10-15 calls/day),
    then the audio is split at the N-1 longest pauses so each caption line gets its own clip.
    Max 2 voices per call: narrator + the first character; other characters share that voice."""
    import base64
    chars = [s for s in dict.fromkeys(speakers) if s]
    char = chars[0] if chars else None
    label = lambda s: "キャラクター" if s else "ナレーター"
    script = "\n".join(f"{label(s)}: [{EMO_JA.get(e, EMO_JA['n'])}] {ln}" for ln, e, s in zip(lines, emos, speakers))
    script3 = "\n".join(f"{label(s)}: [{EMO_TAG.get(e, EMO_TAG['n'])}] {ln}" for ln, e, s in zip(lines, emos, speakers))
    g, band = cast_key(char) if char else ("m", 1)
    # 2026-11-25 viewer: "しゃべり…普通にナレーション入れろよ…トーン最悪" -> Japanese TV documentary narrator, natural Japanese prosody
    direction = ("Voice direction: a Japanese TV documentary narrator telling a true, heartwarming sports story "
              "(like NHK documentaries). Calm, warm and sincere, natural standard Japanese intonation with soft sentence endings. "
              "Steady medium pace, small natural pauses at commas, a slightly longer pause before a reveal. "
              "Full, clear, projected voice at normal speaking volume on every line, like studio-recorded broadcast narration. "
              "Feel the story and let it show: lean on the key word of each line, slow down a little on sad or tender lines, "
              "let warmth and a slight smile into happy lines, build gentle tension before the reveal and let the reveal land "
              "with feeling, with a light catch in the voice at the most moving moment. "
              "NOT a TV host, NOT excited or sing-song, NOT anime acting, NOT a robotic, flat or sleepy read, "
              "NEVER whispering, breathy, hushed or murmuring (viewers stop watching).\n"
              "スポーツの感動実話を伝えるYouTubeショートの台本です。[ ]内は演技指示なので読まないこと。各行の間は約0.5秒あける。\n"
              "ナレーター：ドキュメンタリー番組のナレーター。落ち着いた温かい声で、自然な日本語の抑揚。"
              "テンポは普通（1秒に約7文字）。語尾は自然に下げる。各行の大事な言葉をそっと立て、"
              "声量は常に普通で、はっきり聞こえる声（ささやき・小声・息まじりは厳禁）。悲しい場面は少しゆっくり、うれしい場面は温かく、山場の直前は間を取り、山場で気持ちを込める。"
              "大げさな抑揚や作った明るさは厳禁。\n"
              + (f"キャラクター：{char}（{'男性' if g == 'm' else '女性'}、{['20代前半', '30代', '50代以上'][band]}）。人物らしい自然な話し方。\n" if char else ""))
    if char:
        speech = {"multiSpeakerVoiceConfig": {"speakerVoiceConfigs": [
            {"speaker": "ナレーター", "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": NARRATOR}}},
            {"speaker": "キャラクター", "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": GEMINI_CAST[(g, band)]}}}]}}
    else:
        speech = {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": NARRATOR}}}
    r = None
    # newer TTS models are more expressive and each has its own free daily quota (2.5 flash: 10/day)
    for model in dict.fromkeys((os.environ.get("GEMINI_TTS_MODEL", "gemini-3.8-flash-tts"), "gemini-3.1-flash-tts-preview",
                                "gemini-2.5-flash-preview-tts", "gemini-2.5-pro-preview-tts", "gemini-3.8-flash-lite-tts")):
        # 3.x models read a plain in-prompt direction aloud and refuse systemInstruction: use Google's
        # AUDIO PROFILE / DIRECTOR'S NOTES / TRANSCRIPT layout (only the transcript is spoken) + English audio tags
        text = (f"# AUDIO PROFILE\n{direction}\n### DIRECTOR'S NOTES\nOnly speak the lines under TRANSCRIPT. "
                f"Square-bracket tags are performance cues, never spoken.\n#### TRANSCRIPT\n{script3}" if "-3." in model
                else "Read the following Japanese transcript aloud.\n" + direction + "\n" + script)
        body = {"contents": [{"parts": [{"text": text}]}]}
        if "-3.8" in model:  # 3.8 speaks any direction text aloud (2026-11-27): send only the tagged lines
            body = {"contents": [{"parts": [{"text": "\n".join(f"[{EMO_TAG.get(e, EMO_TAG['n'])}] {ln}" for ln, e in zip(lines, emos))}]}]}
        # 2026-11-27: 3.8 multi-speaker read a 70 s script as 132 s -> on 3.8 the narrator voices the character lines too
        sc = {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": NARRATOR}}} if char and "-3.8" in model else speech
        r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                          headers={"x-goog-api-key": env_key("GEMINI_API_KEY")}, timeout=300,
                          json={**body, "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": sc}})
        if r.status_code != 200: print(f"  {model}: {r.status_code} {r.text[:160]!r}"); continue
        try:  # a 200 can still come back without audio (finishReason OTHER); try the next model
            raw = base64.b64decode(r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]["data"])
            pcm = np.frombuffer(raw[44:] if raw[:4] == b"RIFF" else raw, np.int16) / 32768  # 3.8 sends a 24 kHz WAV, older models raw PCM
        except (KeyError, IndexError):
            print(f"  {model}: no audio ({r.json().get('candidates', [{}])[0].get('finishReason')})"); continue
        fr = pcm[: len(pcm) // 2400 * 2400].reshape(-1, 2400)  # 100 ms frames
        voiced = (np.sqrt((fr ** 2).mean(1)) > 0.02).sum() / 10; expect = sum(map(len, lines)) / 8
        if voiced > expect * 1.4: print(f"  {model}: {voiced:.0f}s voiced for ~{expect:.0f}s of text (read the directions?)"); continue
        print(f"  voice: {model}"); break
    else:
        r.raise_for_status(); raise RuntimeError("no Gemini TTS model gave clean audio")
    x = np.interp(np.arange(0, len(pcm), 24000 / SR), np.arange(len(pcm)), pcm)  # 24 kHz -> SR
    return split_on_pauses(x, len(lines), [len(l) for l in lines])


def split_on_pauses(x, n, lens):
    """Cut at the n-1 longest silences, keeping order; falls back to text-length proportions."""
    win = int(0.02 * SR); env = np.sqrt(np.convolve(x ** 2, np.ones(win) / win, "same"))
    quiet = env < max(0.01, env.max() * 0.03)
    runs, i = [], 0
    while i < len(quiet):
        if quiet[i]:
            j = i
            while j < len(quiet) and quiet[j]: j += 1
            if j - i > 0.15 * SR and i > 0 and j < len(quiet): runs.append((j - i, (i + j) // 2))
            i = j
        else:
            i += 1
    cuts = sorted(c for _, c in sorted(runs, reverse=True)[:n - 1])
    if len(cuts) < n - 1:  # shortcut: proportional split when pauses are missing; fine for review, upgrade to forced alignment if captions drift
        tot = sum(lens); cuts = [int(len(x) * sum(lens[:k + 1]) / tot) for k in range(n - 1)]
    segs = np.split(x, cuts)
    out = []
    for s in segs:  # trim leading/trailing silence of each piece
        e = np.abs(s) > 0.01
        out.append(s[np.argmax(e): len(s) - np.argmax(e[::-1])] if e.any() else s)
    return out


def read_wav(p):
    with wave.open(str(p)) as w: return np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768


def write_wav(p, x):
    with wave.open(str(p), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())


def tone(f, t, decay):
    return (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(4 * np.pi * f * t) + 0.08 * np.sin(6 * np.pi * f * t)) * np.exp(-t * decay)


def reverb(x):
    y = x.copy()
    for d, g in [(0.037, 0.5), (0.061, 0.4), (0.113, 0.3), (0.173, 0.22), (0.251, 0.15)]:
        n = int(d * SR); y[n:] += g * x[:-n]
    return y


def bgm(sec):
    """Soft emotional piano (Am–F–C–G, 72 bpm), self-made so no Content ID claims."""
    n = int(sec * SR); out = np.zeros(n); beat = 60 / 72 / 2
    prog = [[220.0, 261.6, 329.6, 440.0], [174.6, 220.0, 261.6, 349.2], [130.8, 196.0, 261.6, 329.6], [196.0, 246.9, 293.7, 392.0]]
    k = 0
    while k * beat < sec:
        ch = prog[(k // 8) % 4]; f = ch[[0, 1, 2, 3, 2, 1, 2, 3][k % 8]] * 2
        s = int(k * beat * SR); L = min(int(2.5 * SR), n - s); t = np.arange(L) / SR
        out[s:s + L] += 0.3 * tone(f, t, 2.4) * np.minimum(t * 200, 1)
        if k % 8 == 0:
            L2 = min(int(beat * 8 * SR * 1.1), n - s); t2 = np.arange(L2) / SR
            out[s:s + L2] += 0.4 * tone(ch[0] / 2, t2, 0.6)
        k += 1
    out = reverb(out); tt = np.arange(n) / SR
    return out / np.abs(out).max() * np.minimum(1, np.minimum(tt / 1.0, (sec - tt) / 1.5))


def lowpass(x, k):
    y = np.zeros_like(x); k = np.broadcast_to(k, x.shape)
    for i in range(1, len(x)): y[i] = y[i - 1] + k[i] * (x[i] - y[i - 1])
    return y


def sfx_soft_hit(sec=1.4):
    t = np.arange(int(sec * SR)) / SR
    return reverb(np.sin(2 * np.pi * (40 + 70 * np.exp(-t * 16)) * t) * np.exp(-t * 4)) * 0.8


def sfx_chime(sec=2.5):
    t = np.arange(int(sec * SR)) / SR
    return reverb(sum(tone(f, t, d) for f, d in [(1318.5, 2.2), (1975.5, 2.8), (2637, 3.5)]) / 3)


def place(mix, x, t, g):
    s = max(0, int(t * SR)); e = min(len(mix), s + len(x)); mix[s:e] += g * x[:e - s]


# ---------------- render ----------------
def zp(move, N):
    c = "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
    if move == "punch":  # opening: fast pull-back from 1.35x over the first second -> instant motion in the feed
        return f"z='max(1.0,1.35-0.35*on/{FPS})':{c}"
    return f"z='1.0+0.12*on/{N}':{c}" if move == "in" else f"z='1.12-0.12*on/{N}':{c}"


def thumb():
    """out/thumbnail.jpg from the opening AI image (beat with "img", any extension), else the first beat's photo."""
    b0 = next((b for b in B if b.get("img")), None)
    src = STORY / b0["img"] if b0 else TMP / "f0.png"
    if not src.exists(): src = next(src.parent.glob(src.stem + ".*"), src)
    make_thumbnail(src, S["thumb_text"], OUT / "thumbnail.jpg"); print("thumbnail:", OUT / "thumbnail.jpg")


def render():
    picks = json.loads((OUT / "picks.json").read_text(encoding="utf-8")) if (OUT / "picks.json").exists() else {}
    meta = json.loads((OUT / "cand.json").read_text(encoding="utf-8"))
    shade_png(TMP / "shade.png"); title_png(S["thumb_text"], TMP / "title.png")
    shade = Image.open(TMP / "shade.png")
    LINE_GAP, BEAT_GAP = 0.08, 0.15  # tight pacing: dead air loses viewers
    beats, credits = [], []
    plan = []
    for b in B:  # "speaker": "大谷" marks a beat spoken by a character (voice picked from cast age/gender)
        lines = b["ja"].split("|"); emos = b.get("emo", "n")
        plan.append((lines, emos if isinstance(emos, list) else [emos] * len(lines), b.get("speaker")))
    flat = [(ln, e, sp) for lines, emos, sp in plan for ln, e in zip(lines, emos)]
    wavs = [TMP / f"v{i}_{j}.wav" for i, (lines, _, _) in enumerate(plan) for j in range(len(lines))]
    # REUSE_VOICE=1: an image-only fix keeps the approved read and spends no TTS quota
    if not (os.environ.get("REUSE_VOICE") and all(w.exists() for w in wavs)):
        for w, x in zip(wavs, synth_lines(*map(list, zip(*flat)))): write_wav(w, x)
    for i, b in enumerate(B):
        lines, emos, _ = plan[i]
        quote_open = False; segs = []
        for j, (ln, emo) in enumerate(zip(lines, emos)):
            quote = quote_open or ln.startswith("「"); quote_open = quote and "」" not in ln
            with wave.open(str(TMP / f"v{i}_{j}.wav")) as w: d = w.getnframes() / w.getframerate()
            hl = [h for h in b.get("hl", []) if h in ln]
            caption_png(ln, hl, quote, TMP / f"c{i}_{j}.png")
            segs.append(d + (0.25 if ln.endswith(("…", "――")) else LINE_GAP))
        segs[-1] += BEAT_GAP
        src = STORY / b["img"] if b.get("img") else CAND / f"b{i}_{int(picks.get(str(i), 0))}.jpg"
        if not src.exists():  # owner may upload ai/01.png or .webp from a phone
            src = next(src.parent.glob(src.stem + ".*"), src)
        # shade baked into the frame: one less full-frame overlay per clip (render speed)
        Image.alpha_composite(smart_cover(Image.open(src).convert("RGB")).convert("RGBA"), shade).convert("RGB").save(TMP / f"f{i}.png")
        m, k = meta.get(str(i)) or [], int(picks.get(str(i), 0))  # borrowed (_9) or empty-beat picks have no meta entry
        credits.append(f"beat{i}: {m[k]['url'] if not b.get('img') and k < len(m) else src.name}")
        beats.append(segs)
    beats[-1][-1] += 1.0  # music tail
    durs = [sum(s) for s in beats]; total = sum(durs); print(f"total {total:.1f}s, " + ", ".join(f"{d:.1f}" for d in durs))

    thumb()

    clips = []
    for i, segs in enumerate(beats):
        d = sum(segs); N = int(round(d * FPS))
        ins = ["-i", str(TMP / f"f{i}.png")]
        move = "punch" if i == 0 else ("in" if i % 2 == 0 else "out")
        fl = [f"[0]scale={W * 2}:{H * 2},zoompan={zp(move, N)}:d={N}:s={W}x{H}:fps={FPS}[v0]"]
        last, t0 = "v0", 0.0
        # No static title card in the video: Shorts viewers see the video, not the thumbnail, and swipe in 1-2 s
        # (2026-11-20: 59% swiped with a 2.2 s title card). Hook caption + voice start at frame 0.
        for j, sd in enumerate(segs):
            k = ins.count("-i"); ins += ["-loop", "1", "-t", f"{d:.3f}", "-i", str(TMP / f"c{i}_{j}.png")]
            a = t0; e = t0 + sd
            if e > a:  # caption pops in: quick fade + 30px rise, stays until the next line starts
                fl += [f"[{k}]format=rgba,fade=in:st={a:.2f}:d=0.12:alpha=1[c{j}]",
                       f"[{last}][c{j}]overlay=0:'{CAP_Y - CAP_H // 2}+30*max(0,1-(t-{a:.2f})/0.12)':enable='between(t,{a:.2f},{e:.2f})'[o{j}]"]; last = f"o{j}"
            t0 = e
        out = TMP / f"clip{i}.mp4"
        run("ffmpeg", "-y", *ins, "-filter_complex", ";".join(fl), "-map", f"[{last}]", "-t", f"{d:.3f}",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(FPS), "-preset", "veryfast", "-crf", "19", str(out))
        clips.append(out)
    (TMP / "list.txt").write_text("".join(f"file '{c.as_posix()}'\n" for c in clips), encoding="utf-8")  # path may be non-ASCII
    run("ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(TMP / "list.txt"), "-c", "copy", str(TMP / "video.mp4"))

    n = int(total * SR); voice = np.zeros(n); sfx = np.zeros(n); t = 0.0; starts = []
    for i, segs in enumerate(beats):
        starts.append(t)
        for j, sd in enumerate(segs):
            place(voice, read_wav(TMP / f"v{i}_{j}.wav"), t + 0.03, 1.0); t += sd
    # sparse SFX (user rule): one soft hit at the open, one hit + chime at the beat marked "sfx": "reveal"
    place(sfx, sfx_soft_hit(), 0, 0.12)
    for i, b in enumerate(B):
        if b.get("sfx") == "reveal": place(sfx, sfx_soft_hit(), starts[i], 0.10); place(sfx, sfx_chime(), starts[i] + 0.05, 0.05)
    env = np.convolve(np.abs(voice), np.ones(int(0.25 * SR)) / int(0.25 * SR), "same")
    mix = voice + sfx + bgm(total) * (0.035 - 0.02 * np.clip(env / 0.05, 0, 1))  # owner: music barely audible, lower still under voice
    write_wav(TMP / "audio.wav", mix / np.abs(mix).max() * 0.95)
    run("ffmpeg", "-y", "-i", str(TMP / "video.mp4"), "-i", str(TMP / "audio.wav"), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
        "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-shortest", str(OUT / "short.mp4"))
    (OUT / "credits.txt").write_text("\n".join(credits), encoding="utf-8")
    # owner rule: at least 1 minute; Shorts allow up to 3 minutes
    assert 60 <= total <= 180, f"Short must be 60-180 s (owner: at least 1 minute), got {total:.1f}s - lengthen the script"
    print("done:", OUT / "short.mp4")


if __name__ == "__main__":
    if len(sys.argv) < 3: sys.exit(__doc__)
    setup()
    {"fetch": fetch, "pick": pick, "render": render, "thumb": thumb, "sheets": lambda: sheets(json.loads((OUT / "cand.json").read_text(encoding="utf-8")))}[sys.argv[1]]()

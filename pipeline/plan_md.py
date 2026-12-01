"""Bilingual day plan from the day's script.json files, so the agent writes each script once (no hand-copied tables).

  python pipeline/plan_md.py 2026-11-26        # -> plans/2026-11-26.md, prints length estimate per short

Each script.json needs a top-level "plan": {"slot": "09:00", "hot": "9/10", "why": "...", "ai": "<AI image prompt, Vietnamese>"}.
Checks per beat: emo count = line count, highlight inside the text, at most ONE speaking character, est. 60-90 s.
"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TAIL = ("Tỉ lệ 9:16 (dọc, cho Shorts)\nẢnh góc nhìn toàn cảnh, trực diện, bao quát, thực tế, ảnh chân thực không giả, không AI, "
        "như ảnh chụp thật, tự nhiên và cảm xúc, chính xác chi tiết mặt, rõ mặt nhân vật. Chừa khoảng trống phía trên cho chữ tiêu đề.")
CPS, CPS_FAST, CPS_SLOW = 5.8, 6.8, 5.4  # Sadaltager renders: 440 ch 81 s (5.4) ... 406 ch 60.3 s (6.7, 02/12 Kershaw)


def vn(slot):
    h, m = map(int, slot.split(":")); return f"{(h - 2) % 24:02d}:{m:02d}"


def check(slug, s):
    for i, b in enumerate(s["beats"]):
        emo = b.get("emo", "n"); n = b["ja"].count("|") + 1
        assert isinstance(emo, str) or len(emo) == n, f"{slug} beat {i}: {len(emo)} emo for {n} lines"
        assert all(h in b["ja"].replace("|", "") for h in b.get("hl", [])), f"{slug} beat {i}: highlight not in text"
    assert len({b["speaker"] for b in s["beats"] if b.get("speaker")}) <= 1, f"{slug}: more than one speaking character"
    assert "※本動画は実際の出来事に着想を得た創作ストーリーです。" in s["description"], f"{slug}: disclaimer missing"
    ch = sum(len(b["ja"].replace("|", "")) for b in s["beats"]); sec = ch / CPS
    # a fast take must still pass render's 60 s floor, a slow one stay under 90 s
    assert ch / CPS_FAST >= 60 and ch / CPS_SLOW <= 90, f"{slug}: {ch} chars = {ch/CPS_FAST:.0f}-{ch/CPS_SLOW:.0f}s, need 408-486 chars"
    return sec


def main(day):
    stories = sorted(((json.loads(p.read_text(encoding="utf-8")), p.parent.name) for p in ROOT.glob(f"stories/{day}-*/script.json")),
                     key=lambda x: x[0]["plan"]["slot"])
    assert stories, f"no stories/{day}-*/script.json"
    slots = [s["plan"]["slot"] for s, _ in stories]  # 02/12: two stories shared 11:00
    assert len(set(slots)) == len(slots), f"two stories share a slot: {slots}"
    md = [f"# Kế hoạch {day} — {len(stories)} Shorts\n", "| # | Giờ JST (VN) | Short | Hot | Lý do |", "|---|---|---|---|---|"]
    md += [f"| {k} | {s['plan']['slot']} ({vn(s['plan']['slot'])}) | {s['title'].split(' #')[0]} | {s['plan']['hot']} | {s['plan']['why']} |"
           for k, (s, _) in enumerate(stories, 1)]
    for k, (s, slug) in enumerate(stories, 1):
        sec = check(slug, s); p = s["plan"]
        print(f"{slug}: {len(s['beats'])} beats ~{sec:.0f}s")
        md += [f"\n## {k}. {p['slot']} JST ({vn(p['slot'])} VN) — {p['hot']}  `{slug}`", f"**{s['title']}**",
               f"Ảnh bìa: {' / '.join(s['thumb_text'])}",
               "\n**Prompt ảnh AI:**", "> " + p["ai"] + "\n> " + TAIL.replace("\n", "\n> "), "\n| # | 日本語 | Tiếng Việt |", "|---|---|---|"]
        md += [f"| {i} | {b['ja'].replace('|', '')}{' 🗣' + b['speaker'] if b.get('speaker') else ''} | {b['vi']} |" for i, b in enumerate(s["beats"])]
    out = ROOT / "plans" / f"{day}.md"; out.write_text("\n".join(md) + "\n", encoding="utf-8"); print("plan ->", out)


if __name__ == "__main__":
    if len(sys.argv) != 2: sys.exit(__doc__)
    assert vn("09:00") == "07:00" and vn("01:30") == "23:30"
    main(sys.argv[1])

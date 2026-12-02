"""YouTube Data API v3 uploader (free, runs anywhere incl. the cloud sandbox). Plain requests, no Google SDK.

One time, on the owner's PC:
  python pipeline/yt_api.py auth path/to/client_secret.json
  -> browser sign-in; prints YT_CLIENT_ID / YT_CLIENT_SECRET / YT_REFRESH_TOKEN and saves them to
     %LOCALAPPDATA%/short-sport-3/yt_token.json. The owner pastes them into the cloud environment's
     variables on claude.ai (never into chat or the repo).

Every day (cloud or local):
  python pipeline/yt_api.py upload stories/<slug> "2026-11-21 17:30"     # JST publish time
  python pipeline/yt_api.py upload stories/<slug> private                 # private test
  python pipeline/yt_api.py upload-day 2026-11-26                          # every story of the day at its plan.slot; skips published
  python pipeline/yt_api.py report reports/<date>.json                     # last 7 days stats + revenue

Note: until Google approves the API project (free audit form), YouTube keeps API uploads private.
"""
import json, os, sys, time, webbrowser
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlencode, urlparse, parse_qs
import requests

SCOPES = ("https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube "
          "https://www.googleapis.com/auth/youtube.force-ssl "  # commentThreads.insert (first comment) needs it
          "https://www.googleapis.com/auth/yt-analytics.readonly https://www.googleapis.com/auth/yt-analytics-monetary.readonly")
LOCAL = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "short-sport-3" / "yt_token.json"
JST = timezone(timedelta(hours=9))


def creds():
    # own channel only: never read the plain YT_* variables (YT_* = short-sport, SS2_* = short-sport-2)
    c = {k: os.environ.get("SS3_" + k) for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")}
    if not all(c.values()) and LOCAL.exists(): c = json.loads(LOCAL.read_text())
    if not all(c.values()): sys.exit("missing YT_CLIENT_ID / YT_CLIENT_SECRET / YT_REFRESH_TOKEN (run `auth` once)")
    return c


def access_token():
    c = creds()
    r = requests.post("https://oauth2.googleapis.com/token", timeout=30, data={
        "client_id": c["YT_CLIENT_ID"], "client_secret": c["YT_CLIENT_SECRET"],
        "refresh_token": c["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"})
    r.raise_for_status(); return r.json()["access_token"]


def auth(client_secret_file):
    cs = json.loads(Path(client_secret_file).read_text())["installed"]
    got = {}

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            got.update(parse_qs(urlparse(self.path).query)); self.send_response(200); self.end_headers()
            self.wfile.write("OK - you can close this tab.".encode())
        def log_message(self, *a): pass

    # port 0 = any free port (Windows can reserve fixed ports -> WinError 10013); Desktop OAuth clients accept any loopback port
    srv = HTTPServer(("127.0.0.1", 0), H); redirect = f"http://127.0.0.1:{srv.server_address[1]}"
    url = "https://accounts.google.com/o/oauth2/v2/auth?" + urlencode({
        "client_id": cs["client_id"], "redirect_uri": redirect, "response_type": "code", "scope": SCOPES,
        "access_type": "offline", "prompt": "consent"})
    print("Opening the Google sign-in page... (if it does not open, paste this link into your browser)\n" + url)
    webbrowser.open(url)
    while "code" not in got and "error" not in got: srv.handle_request()
    if "error" in got: sys.exit(f"sign-in refused: {got['error']}")
    r = requests.post("https://oauth2.googleapis.com/token", timeout=30, data={
        "code": got["code"][0], "client_id": cs["client_id"], "client_secret": cs["client_secret"],
        "redirect_uri": redirect, "grant_type": "authorization_code"})
    r.raise_for_status()
    tok = {"YT_CLIENT_ID": cs["client_id"], "YT_CLIENT_SECRET": cs["client_secret"], "YT_REFRESH_TOKEN": r.json()["refresh_token"]}
    LOCAL.parent.mkdir(parents=True, exist_ok=True); LOCAL.write_text(json.dumps(tok))
    print(f"saved to {LOCAL}")  # local-only: never print the secrets


def publish_at(when):
    """JST 'YYYY-MM-DD HH:MM' -> RFC3339 UTC; a slot already past (or <15 min away) moves to now + 20 min."""
    t = datetime.strptime(when, "%Y-%m-%d %H:%M").replace(tzinfo=JST)
    t = max(t, datetime.now(JST) + timedelta(minutes=20))
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# SEO (owner 2026-11-26: "hashtag + tag cần SEO hơn để tăng đề xuất"): English names catch overseas/romaji searches,
# broad tags put the short in the MLB/野球 cluster, long-tail "<name> エピソード/感動" matches what JP viewers type.
EN = {"大谷翔平": ["Shohei Ohtani", "Ohtani", "大谷"], "山本由伸": ["Yoshinobu Yamamoto", "山本"], "ドジャース": ["Dodgers", "LAドジャース"],
      "ベッツ": ["Mookie Betts"], "デコピン": ["Decoy", "大谷 犬"], "村上宗隆": ["Munetaka Murakami"], "鈴木誠也": ["Seiya Suzuki"],
      "今永昇太": ["Shota Imanaga"], "レンジャーズ": ["Texas Rangers"], "ダルビッシュ有": ["Yu Darvish"], "菊池雄星": ["Yusei Kikuchi"], "吉田正尚": ["Masataka Yoshida"],
      "ワトソン": ["Kirsten Watson"], "ブルック": ["Brooke Fletcher"], "ロハス": ["Miguel Rojas"], "ジョー・ケリー": ["Joe Kelly"], "アイアトン": ["Will Ireton"], "フリーマン": ["Freddie Freeman"], "カーショウ": ["Clayton Kershaw"], "カーショー": ["Clayton Kershaw"], "佐藤輝明": ["Teruaki Sato"], "ピート・クロウ＝アームストロング": ["Pete Crow-Armstrong"], "PCA": ["Pete Crow-Armstrong"], "伊藤大海": ["Hiromi Ito"], "ムーキー・ベッツ": ["Mookie Betts"]}
BASE_TAGS = ["MLB", "メジャーリーグ", "野球", "感動", "感動する話", "いい話", "エピソード", "大谷あったか話"]
BASE_HASH = ["#MLB", "#メジャーリーグ", "#野球", "#感動", "#shorts"]


def seo(s):
    """-> (tags, description). Tags: script tags + English names + long-tail + broad, deduped, <= 480 chars (YouTube cap 500).
    Description: story text kept; hashtags = script's + broad ones, max 10 (YouTube ignores ALL hashtags past 15)."""
    text = s["title"] + " " + " ".join(s.get("tags", []))
    names = [k for k in EN if k in text]
    main = names[0] if names else (s.get("tags") or [""])[0]
    tags = [*s.get("tags", []), *[e for n in names for e in EN[n]], f"{main} エピソード", f"{main} 感動", f"{main} 最新", *BASE_TAGS]
    out, n = [], 0
    for t in dict.fromkeys(t.strip() for t in tags if t.strip()):
        cost = len(t) + (2 if " " in t else 0) + 1
        if n + cost > 480: break
        out.append(t); n += cost
    body, _, hs = s["description"].rpartition("\n\n#")
    if not body: body, hs = s["description"], ""
    hashes = list(dict.fromkeys([*(("#" + hs).split()[:5] if hs else []), *BASE_HASH]))  # 5 story + 5 broad = 10
    dis = "※本動画は実際の出来事に着想を得た創作ストーリーです。"  # viewer 2026-11-29: say "fiction" before the story
    body = dis + "\n\n" + body.replace(dis, "").strip()
    return out, body + "\n\n" + " ".join(hashes)


def upload(story, when):
    story = Path(story); s = json.loads((story / "script.json").read_text(encoding="utf-8"))
    mp4 = story / "out" / "short.mp4"; assert mp4.exists(), f"render first: {mp4}"
    title = s["title"] if len(s["title"]) <= 100 else s["title"][:100].rsplit(" ", 1)[0]
    status = {"privacyStatus": "private", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True}
    if when != "private": status["publishAt"] = publish_at(when)  # scheduled: private until publishAt
    tags, desc = seo(s)
    meta = {"snippet": {"title": title, "description": desc, "tags": tags,
                        "categoryId": "17", "defaultLanguage": "ja", "defaultAudioLanguage": "ja"}, "status": status}
    tok = access_token(); h = {"Authorization": f"Bearer {tok}"}
    init = requests.post("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
                         headers={**h, "Content-Type": "application/json; charset=UTF-8", "X-Upload-Content-Type": "video/mp4"},
                         data=json.dumps(meta), timeout=60)
    init.raise_for_status()
    with open(mp4, "rb") as f:
        r = requests.put(init.headers["Location"], headers={**h, "Content-Type": "video/mp4"}, data=f, timeout=900)
    r.raise_for_status(); vid = r.json()["id"]
    thumb = story / "out" / "thumbnail.jpg"
    # a thumbnail set while YouTube is still processing gets replaced by a video frame in Studio (2026-11-20)
    for _ in range(60):
        p = requests.get("https://www.googleapis.com/youtube/v3/videos", headers=h, timeout=60,
                         params={"part": "processingDetails", "id": vid}).json()
        if ((p.get("items") or [{}])[0].get("processingDetails") or {}).get("processingStatus") != "processing": break
        time.sleep(15)
    if thumb.exists():  # needs a phone-verified channel; harmless if refused
        t = requests.post(f"https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={vid}",
                          headers={**h, "Content-Type": "image/jpeg"}, data=thumb.read_bytes(), timeout=120)
        print("  thumbnail set" if t.status_code == 200 else f"  thumbnail not set: {t.status_code} {t.text[:120]}")
    rec = {"id": vid, "url": f"https://youtube.com/shorts/{vid}", "publishAt": status.get("publishAt"), "privacy": status["privacyStatus"]}
    (story / "published.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
    print("uploaded:", rec)


def upload_day(day):
    for p in sorted(Path("stories").glob(f"{day}-*/script.json")):
        if (p.parent / "published.json").exists(): print(p.parent.name, "already published, skipped"); continue  # never upload twice
        print("==", p.parent.name); upload(str(p.parent), f"{day} {json.loads(p.read_text(encoding='utf-8'))['plan']['slot']}")


def report(out_path, days=7):
    """Last-N-days stats per video + channel totals (views, watch, retention, subs, revenue) -> JSON for the 21:00 report.
    Revenue needs the channel in the YouTube Partner Program; otherwise it is reported as null."""
    h = {"Authorization": f"Bearer {access_token()}"}
    end = datetime.now(JST).date(); start = end - timedelta(days=days - 1)
    base = {"ids": "channel==MINE", "startDate": str(start), "endDate": str(end)}

    def q(metrics, **kw):
        r = requests.get("https://youtubeanalytics.googleapis.com/v2/reports", headers=h, timeout=60, params={**base, "metrics": metrics, **kw})
        if r.status_code != 200: return None
        j = r.json(); cols = [c["name"] for c in j.get("columnHeaders", [])]
        return [dict(zip(cols, row)) for row in j.get("rows", [])]

    core = "views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained,likes,comments"
    per_video = q(core + ",estimatedRevenue", dimensions="video", sort="-views", maxResults="25") or q(core, dimensions="video", sort="-views", maxResults="25") or []
    per_day = q(core + ",estimatedRevenue", dimensions="day", sort="day") or q(core, dimensions="day", sort="day") or []
    ids = ",".join(r["video"] for r in per_video)
    titles = {}
    if ids:
        v = requests.get("https://www.googleapis.com/youtube/v3/videos", headers=h, timeout=60,
                         params={"part": "snippet", "id": ids}).json()
        titles = {i["id"]: i["snippet"]["title"] for i in v.get("items", [])}
    for r in per_video: r["title"] = titles.get(r["video"], "")
    # our Shorts, one row per story: live counts now + Analytics (lags 1-3 days) for the topic keep/drop decision
    pubs = {json.loads(p.read_text(encoding="utf-8"))["id"]: p.parent.name for p in Path("stories").glob("*/published.json")}
    shorts = []
    if pubs:
        sid = ",".join(pubs)
        live = {i["id"]: i["statistics"] for i in requests.get("https://www.googleapis.com/youtube/v3/videos", headers=h, timeout=60,
                params={"part": "statistics", "id": sid}).json().get("items", [])}
        sm = "views,engagedViews,averageViewDuration,averageViewPercentage,likes,comments,shares,subscribersGained"
        an = {r["video"]: r for r in (q(sm + ",videoThumbnailImpressions,videoThumbnailImpressionsClickRate", dimensions="video", filters="video==" + sid)
                                      or q(sm, dimensions="video", filters="video==" + sid) or [])}
        for vid, slug in sorted(pubs.items(), key=lambda x: x[1]):
            s = live.get(vid, {})
            shorts.append({"slug": slug, "video": vid, "views_now": int(s.get("viewCount", 0)), "likes_now": int(s.get("likeCount", 0)),
                           "comments_now": int(s.get("commentCount", 0)), **{k: v for k, v in an.get(vid, {}).items() if k != "video"}})
    # retention curve per short (Studio shows "not enough data" for days; the API has it): watch ratio at key points +
    # the beat where most viewers leave, so the plan fixes the script pattern behind the drop (2026-11-26: beat 1 = news line)
    for row in shorts:
        cr = q("audienceWatchRatio", dimensions="elapsedVideoTimeRatio", filters=f"video=={row['video']}") or []
        if not cr: continue
        xs = [c["elapsedVideoTimeRatio"] for c in cr]; ws = [c["audienceWatchRatio"] for c in cr]
        at = lambda r: ws[min(range(len(xs)), key=lambda i: abs(xs[i] - r))]
        row["retention"] = {f"{int(r * 100)}%": round(at(r), 2) for r in (0.05, 0.1, 0.2, 0.5, 1.0)}
        beats = json.loads((Path("stories") / row["slug"] / "script.json").read_text(encoding="utf-8"))["beats"]
        lens = [len(b["ja"].replace("|", "")) for b in beats]; tot = sum(lens)
        i = max(range(3, min(60, len(ws) - 1)), key=lambda k: ws[k] - ws[k + 1])  # steepest loss after the loop bump
        acc, k = 0, 0
        while k < len(lens) - 1 and acc + lens[k] < xs[i] * tot: acc += lens[k]; k += 1
        row["retention"]["worst_drop"] = f"{int(xs[i] * 100)}% beat {k}: {beats[k]['ja'].replace('|', '')[:30]}"
    # viewer complaints about voice/thumbnail/images (2026-11-26: a whisper complaint went unnoticed) -> the plan must act on them
    keys = ("ナレ", "声", "しゃべ", "喋", "ささや", "囁", "小声", "内緒", "聞こえ", "聞きにく", "ボソボソ", "発音", "AI", "画像", "サムネ", "違う")
    feedback = []
    for vid, slug in pubs.items():
        cr = requests.get("https://www.googleapis.com/youtube/v3/commentThreads", headers=h, timeout=60,
                          params={"part": "snippet", "videoId": vid, "maxResults": 100, "textFormat": "plainText"})
        for it in cr.json().get("items", []) if cr.status_code == 200 else []:
            t = it["snippet"]["topLevelComment"]["snippet"]["textDisplay"]
            if any(k in t for k in keys): feedback.append({"slug": slug, "video": vid, "text": t[:200]})
    rep = {"from": str(start), "to": str(end), "per_day": per_day, "per_video": per_video, "shorts": shorts, "viewer_feedback": feedback,
           "revenue_available": any("estimatedRevenue" in r for r in per_day)}
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"report {start}..{end}: {sum(r.get('views', 0) for r in per_day)} views, {len(per_video)} videos -> {out_path}")
    # per-short table for the daily analysis (02/12: was ad-hoc code every day); age from published.json publishAt
    now = datetime.now(timezone.utc)
    for r in sorted(shorts, key=lambda r: r["slug"]):
        pa = json.loads((Path("stories") / r["slug"] / "published.json").read_text(encoding="utf-8")).get("publishAt")
        age = max((now - datetime.fromisoformat(pa.replace("Z", "+00:00"))).total_seconds() / 3600, 0.1) if pa else 0
        print(f"  {r['slug']:<42} {r['views_now']:>7} views  {age:5.1f} h  {r['views_now'] / age if age else 0:6.0f}/h  "
              f"like {100 * r['likes_now'] / max(r['views_now'], 1):.1f}%")


def export_day(day):
    """owner 2026-12-01: upload/<day>/"HHhMM <slug>".mp4/.jpg/.txt (VN time = JST - 2 h) for manual upload; git-ignored."""
    import shutil
    out = Path("upload") / day; out.mkdir(parents=True, exist_ok=True)
    for st in sorted(Path("stories").glob(f"{day}-*")):
        s = json.loads((st / "script.json").read_text(encoding="utf-8"))
        mp4, thumb = st / "out" / "short.mp4", st / "out" / "thumbnail.jpg"
        assert mp4.exists() and thumb.exists(), f"render first: {st}"
        hh, mm = map(int, s["plan"]["slot"].split(":"))
        name = f"{(hh - 2) % 24:02d}h{mm:02d} {st.name[len(day) + 1:]}"
        title = s["title"] if len(s["title"]) <= 100 else s["title"][:100].rsplit(" ", 1)[0]
        tags, desc = seo(s)
        shutil.copyfile(mp4, out / f"{name}.mp4"); shutil.copyfile(thumb, out / f"{name}.jpg")
        hashes = " ".join(w for w in desc.split() if w.startswith("#"))
        txt = "\n".join(["【タイトル】", title, "", "【説明】", desc, "", "【ハッシュタグ】", hashes, "",
                         "【タグ】", ", ".join(tags), "", "※公開時: 「改変または合成されたコンテンツ」= はい", ""])
        (out / f"{name}.txt").write_text(txt, encoding="utf-8")
        print(out / name)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "auth": auth(sys.argv[2])
    elif len(sys.argv) == 4 and sys.argv[1] == "upload": upload(sys.argv[2], sys.argv[3])
    elif len(sys.argv) == 3 and sys.argv[1] == "upload-day": upload_day(sys.argv[2])
    elif sys.argv[1:2] == ["report"]: report(sys.argv[2] if len(sys.argv) > 2 else f"reports/{datetime.now(JST).date()}.json")
    elif len(sys.argv) == 3 and sys.argv[1] == "export-day": export_day(sys.argv[2])
    else: sys.exit(__doc__)

# short-sport-3 — agent rules

## Independent channel (owner 2026-11-30)
- Copied on 2026-11-30 from short-sport-2 (= short-sport's code, prompts, learnings and topics up to 2026-11-29, plus the
  independent-channel setup). This repo serves a **third, different YouTube channel** and has nothing to do with
  short-sport or short-sport-2: never read, edit, push to or upload from them, and never reuse their stories, scripts,
  titles or videos (same content on two channels = YouTube reused/spam content). Every story here is new; check
  `_short-sport-archive/` and `_short-sport-2-archive/` only to avoid repeating a story the other channels already told.
- YouTube auth is separate: `python pipeline/yt_api.py auth <client_secret.json>` signed in to the NEW channel saves
  `%LOCALAPPDATA%/short-sport-3/yt_token.json`. The code ignores YT_* (short-sport) and SS2_* (short-sport-2); env
  override uses `SS3_YT_*`. Before the first upload, check the channel name the token belongs to.
- Channel: 大谷あったか話 (@大谷あったか話, UCYYCPVFvW2MwKhhaJCtYvpQ; token checked 2026-11-30). It already has 111 public long videos (~27 min, daily since 2026-08-19, still posting on 2026-11-30). Ask the owner before touching them.
- Remote: private GitHub repo `do2nam08012001-dot/short-bc3` (branch `main`, created 2026-11-30). Images, mp4, tokens stay git-ignored.

Auto-run YouTube Shorts channel: Japanese "behind-the-scenes / heartwarming" stories (partly fictional, inspired by real events) about Shohei Ohtani and the hottest MLB/NPB players of the day. Audience: Japanese.

## Where it runs
Everything runs on the owner's PC (owner rule 2026-11-20: no cloud). Branch `main` only. The app must be open at 21:00
and while building. `cloud/` is kept only as history — do not use it (cloud IPs get wrong people from image search).

## Daily loop
1. **Report + plan (when the owner asks in chat):** report from `pipeline/yt_api.py report`, then follow `prompts/daily-plan.md`: research, **4 shorts** for tomorrow with why / hotness / keywords, script.json, AI image prompts. Commit and push `main`, show report + plan inline.
2. **Approval (management chat):** the owner replies "duyệt" with the 4 AI images (image 1 → short 1 …). Save each as `stories/<slug>/ai/01.<ext>` (git-ignored; images never go to GitHub).
3. **Build (one command per step for the whole day):**
   `powershell -File pipeline/day.ps1 fetch <date>` (all stories in parallel; skips YouTube/reaction thumbnails and never repeats a photo across beats) →
   read every `out/sheet*.jpg` ONCE, then per story `python pipeline/make_short.py pick stories/<slug> "1=0 2=3 6=b5_2"` (people only, no text thumbnails; `bJ_K` borrows another beat's photo; it refuses missing beats) →
   `powershell -File pipeline/day.ps1 render <date>` (refuses < 60 s) → look at the one stacked `stories/strips-<date>.jpg`; re-render only a broken story.
4. **Publish (Claude does it):** the owner's approval is the go-ahead to upload exactly those Shorts:
   `python pipeline/yt_api.py upload-day <date>` (each at its `plan.slot` JST; skips any story that already has published.json; sets thumbnail after processing, synthetic-media flag). Confirm "thumbnail set". Nothing else gets published without a new approval.
5. Send the owner the links and the thumbnail sheet (`python pipeline/thumb_sheet.py <out.jpg> stories/<slug>...`).

## Hard rules (from the owner)
- Images: **people only** (face filter enforced), recent (Bing month filter), high resolution, search by the main subject's name. No product/object/shop images. Full-screen 9:16, zoom in/out.
- Missing photos (owner rule 2026-11-27): when a side character has no real photo (e.g. Yamamoto's mother, a private person), use photos of the MAIN character (Yamamoto) for those beats, borrowed from this or earlier stories' picks. Never fill with unrelated people. **Only pick a photo when the person is unmistakable** (team uniform/cap, next to a known teammate, team-logo backdrop); a face in a plain suit or street clothes that merely looks similar is skipped, even if an earlier short used it (owner 2026-11-27: two wrong-person photos in the Watson letter short), old-team photos (Orix/Buffaloes etc.), video thumbnails with a play button, cards or screenshots.
- AI images: the owner makes them. **Never use Pollinations.** Our own free AI (Z-Image-Turbo) only as a fallback when the owner asks.
- Captions: one spoken line at a time, big, keyword highlight; no top banner.
- Voice: Gemini TTS (cloud), narrator **Sadaltager** (owner pick 2026-11-25: male TV-documentary narrator). Characters get a voice by gender/age from `"cast"`; mark their beats with `"speaker"`. Fallback when the free quota is out: Edge TTS (automatic). Never VOICEVOX.
- Delivery = **calm, warm documentary narration** with gentle emotion and emphasis (viewers rejected the hyped sports-MC read on 2026-11-25). Never excited/sing-song, never sleepy.
- Music bed **barely audible**, SFX quiet; SFX only at the open and one `"sfx": "reveal"` beat.
- End of each batch: send the owner the thumbnail sheet (`python pipeline/thumb_sheet.py stories/thumbs-<date>.jpg stories/<slug>...`).
- Script: hook spoken from frame 0 (start at the most emotional moment), mid-video hook every ~15 s, 60–75 s (see prompts/script-rules.md). Before saving, run the `humanizer:humanizer` skill ONCE on all of the day's scripts together (batch, not per script), then the Japanese re-read in prompts/script-rules.md.
- Every Short is a standalone story (no part 2).
- Hotness gate: only stories scoring **≥ 8/10** (evidence: this week's competitor views + news freshness) make the plan; replace anything lower.
- Description must include: `※本動画は実際の出来事に着想を得た創作ストーリーです。` and the upload must set the "altered/synthetic content" flag when AI images of real people are used.
- Posting: **4 per day** (owner rule from 2026-11-21, until changed), **midday to afternoon only, never evening**:
  JST **11:00 / 13:00 / 15:00 / 17:00** every day (Vietnam 09:00 / 11:00 / 13:00 / 15:00); hottest story at 11:00.
  A story the owner requests goes first. Re-tune inside that window from analytics.
- Real people: warm fiction is fine; never imply romance between real people, scandals, crimes or other negative claims.

## Research tools
- **News: Firecrawl** `firecrawl_search` with `sources: ["news"]`, `tbs: "qdr:d"` (last 24 h; `qdr:w` only if thin), `location: "Japan"`, `limit: 8`,
  one query per player (大谷翔平, 山本由伸, …). ~2 credits, results minutes-to-hours old with dates. Open an article only with
  `firecrawl_scrape` + `formats: ["summary"]` when a detail is needed. Do not use WebSearch "extended" (slow, costly).
- **Competitor views: TubeAlfred**, max 2 calls/day (credits are low): `youtube_search_query` upload_date=week, sort=popularity on the 1–2 candidate topics.
- Our own numbers: `pipeline/yt_api.py report` (per-short views, likes, retention) — free, use it first.

## Tokens / speed
- Write each script once: script.json carries a `"plan"` block (slot, hot, why, ai prompt); `python pipeline/plan_md.py <date>` builds the bilingual plan and checks length (60–90 s), emo counts, one speaker, disclaimer. Never hand-copy the beats into the plan or write ad-hoc build scripts.
- Contact sheets are small on purpose; read each once, pick for all stories, run `pick`. No re-reading images.
- One `day.ps1` / `upload-day` call per step instead of per-story loops. Long steps run in the background.
- Owner rule 2026-11-25: no stories about Sasaki Roki (佐々木朗希) from 2026-11-26 on.

## Owner rule 2026-11-25
- No first comments on any channel (the comments command was removed). No scheduled report/plan tasks: report + plan only when the owner asks in chat.
- Never lower video quality to save tokens or time: savings come from research, planning and tool calls only (sheets are smaller, the rendered video is not).


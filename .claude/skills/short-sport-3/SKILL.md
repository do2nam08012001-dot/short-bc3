---
name: short-sport-3
description: Run the daily YouTube Shorts loop for the channel 大谷あったか話 (short-sport-3) — report, plan 5 heartwarming Ohtani/MLB shorts, build them from the owner's AI images, export, schedule, and list 3 shopping products per short. Use for "báo cáo", "kế hoạch mai", "ảnh đây làm", "render", "lên lịch", "shopping" on this channel.
---

# short-sport-3 · 大谷あったか話 — daily Shorts loop

This file is the **current** rule set (2026-12-03). Where `CLAUDE.md` or `README.md` disagree (e.g. "4 shorts", old slots, Erinome voice), this file wins.

Channel: 大谷あったか話 (UCYYCPVFvW2MwKhhaJCtYvpQ). Repo: private GitHub `do2nam08012001-dot/short-bc3`, branch `main`.
Owner talks in Vietnamese and reads **VN time only** (JST = VN + 2 h). Answer in Vietnamese, give times in VN.

## The loop (only when the owner asks in chat — never schedule report/plan tasks)

1. **"báo cáo, tối ưu, kế hoạch mai"**
   - `python -W ignore pipeline/yt_api.py report` → per-short views, age, views/h, like %.
   - Update the scoreboard in `prompts/topics.md` (topic → views/h → verdict) and add learnings to `prompts/learnings.md`.
   - News: Firecrawl `firecrawl_search`, `sources:["news"]`, `tbs:"qdr:d"`, `location:"Japan"`.
   - Write 5 `stories/<day>-<slug>/script.json` (copy the shape of the previous day's), then `python pipeline/plan_md.py <day>` → `plans/<day>.md` (it checks length, emo counts, one speaker, disclaimer). Commit + push `main`, send the plan file.
2. **Owner sends 5 AI images** ("ảnh đây làm và set up"): image N → story N's `ai/01.jpg` (convert webp/png to jpg).
3. **Build**
   - `powershell -File pipeline/day.ps1 fetch <day>` → read each `out/sheet*.jpg` once → `python pipeline/make_short.py pick stories/<slug> "1=0 2=3 6=b5_2"` (`bJ_K` = borrow another beat's photo).
   - `powershell -File pipeline/day.ps1 render <day>` → check `stories/strips-<day>.jpg`. Re-render **only** a broken story/shot.
   - `python pipeline/thumb_sheet.py stories/thumbs-<day>.jpg stories/<day>-*`
4. **Deliver**
   - `python pipeline/yt_api.py export-day <day>` → `upload/<day>/` with `HHhMM slug.mp4/.jpg/.txt` (VN time; txt = title, description, hashtags, tags).
   - Write `upload/<day>/shopping.txt` (see Shopping).
   - Send the owner the 5 mp4s, the thumbnail sheet and shopping.txt.
   - **Ask before scheduling.** Only when the owner says so: `python pipeline/yt_api.py upload-day <day>` (private, publishAt = slot, thumbnail set). Confirm "thumbnail set" for each and send the 5 links.

## Content rules

- **5 shorts/day**, JST 09/11/13/15/17 = **VN 07/09/11/13/15**.
- Mix (from analytics up to 03/12):
  - 07h: **1 Decopin** story per day (cap from the owner). Decopin is #1, 400–750 views/h.
  - **Japanese player newly in MLB** (Sato × Cubs, 508 views/h), Ohtani × Yamamoto, Watson × Yamamoto Japan trip (1/day allowed on this channel), Dodgers teammates (max 1/day, last slot).
  - Stopped: Murakami × Brooke, Ohtani × Suzuki. Never: Sasaki Roki.
- Only plan stories that are hot ≥ 8/10 (fresh news + our numbers). One may be 7/10 in the last slot.
- **Vary the payoff**: an action or an object, not always a "hidden one-line note".
- Warm fiction inspired by real news. Never romance between real people, scandal or negative claims. No players' children or wives as characters.
- Description must contain `※本動画は実際の出来事に着想を得た創作ストーリーです。`. The upload sets the altered/synthetic flag.
- Script spec:
  - 18–23 beats; 408–486 spoken chars (60–90 s).
  - Caption lines ≤ 12 chars, split with `|`; emo count = line count.
  - At most **one** speaking character (`speaker`). Beat 0 = `ai/01.jpg` with the hook quote.
  - One `"sfx":"reveal"` beat.

## Photos (pick)

- Real, unmistakable people only: team uniform/cap, a known teammate or a logo backdrop. If unsure, don't use it; reuse a confirmed photo instead.
- No old-team photos (Angels, Fighters, Orix, Hanshin…), cards, screenshots, merch, play-button thumbnails, family or children.
- A side character with no photo → use the **main character's** photos.
- Max 2 photos reused from other videos and no repeat inside a video; `pick` enforces this.

## Voice / sound

Gemini TTS, narrator **Sadaltager**: a calm, warm documentary read. BGM about 1/10 of the voice loudness, SFX quiet. Never lower video quality to save time.

## Shopping (YouTube Shopping affiliate)

- Per short, 3 Rakuten products that fit **these viewers** (Studio 28 days to 2026-12-03): 75% aged 65+, 17% 55–64, **59% women** — Ohtani-loving grandmothers.
  Caps/hoodies got 138 clicks and 0 orders, so use them only as a gift item.
- Good fits: Decopin gifts (dog polo shirt, charms), おせち, winter food (カニ), Ohtani 2027 calendar, Ohtani books, the story player's goods as a gift.
- Prefer SALE/coupon, many reviews, good commission × realistic price.
- Never cosmetics, idol goods, toys, games or contact lenses.
- Sources: `search.rakuten.co.jp/search/mall/大谷翔平/?s=2`, `ranking.rakuten.co.jp/realtime/`.
- Write the picks to `upload/<day>/shopping.txt`. **The owner tags them by hand in Studio.**

## Owner rules that always apply

- No first comments. No scheduled tasks. Fix forward only: a flaw found in a made video fixes the pipeline for future videos.
- Never touch the channels short-sport / short-sport-2 or their repos.
- Secrets never in chat or git:
  - client_secret*.json and the token `%LOCALAPPDATA%\short-sport-3\yt_token.json` (or env `SS3_YT_CLIENT_ID/SECRET/REFRESH_TOKEN`), and `GEMINI_API_KEY`.
  - Images, mp4 and `upload/` never go to GitHub.
  - Don't rotate keys or accounts to dodge quota.

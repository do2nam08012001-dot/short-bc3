# Daily plan (runs 21:00 Asia/Ho_Chi_Minh, on branch `cloud`)

Write `plans/<tomorrow YYYY-MM-DD>.md` in **Vietnamese** (Japanese for the script column), commit it to `cloud`, push.

## 0. Báo cáo hôm nay (luôn đặt ĐẦU tin nhắn gửi chủ kênh)
1. `python pipeline/yt_api.py report reports/<today>.json` (7 ngày gần nhất; cần biến môi trường YT_*).
2. Viết ngắn gọn bằng tiếng Việt, tối đa ~8 dòng:
   - **Số liệu:** tổng view hôm nay / 7 ngày, sub mới, thời lượng xem trung bình, % xem hết trung bình.
   - **Doanh thu:** estimatedRevenue hôm nay / 7 ngày (USD). Nếu kênh chưa bật kiếm tiền → ghi "chưa có (kênh chưa vào YPP)" và tiến độ tới mốc YPP nếu tính được.
   - **Top / bottom video** (tiêu đề + view + % xem hết).
   - **Cần cải thiện:** 2–3 điểm cụ thể rút ra từ số liệu (hook, chủ đề, giờ đăng, độ dài, thumbnail).
   - **Ngày mai sẽ tự áp dụng:** nêu đúng các thay đổi sẽ dùng trong kế hoạch bên dưới.
3. Ghi các bài học vào `prompts/learnings.md` (rule — bằng chứng) và áp dụng ngay cho kế hoạch ngày mai.
   Nếu chưa có quyền YouTube API hoặc chưa có số liệu, ghi rõ 1 dòng và bỏ qua phần này.

## 1. Research today (last 24 h first, 48 h max)
- News: Firecrawl `firecrawl_search` sources ["news"], tbs "qdr:d", location "Japan", limit 8 — one call per player
  (大谷翔平, 山本由伸, then whoever trends). Headlines + dates are enough; scrape an article (formats ["summary"]) only for a needed detail.
- Competitors: TubeAlfred `youtube_search_query` (upload_date=week, sort=popularity), max 2 calls, only on the top candidate topics.
- Our own winners first: prompts/topics.md + the report's "shorts" section decide which topics continue (1/day) or stop.

## 2. Pick exactly 4 stories (the hottest, different players/angles). **Every short must score ≥ 8/10**; anything below 8 is replaced by another story before the plan is shown. Score from evidence: competitor views this week (TubeAlfred search by topic, week, popularity) + news freshness. For each short write:

### Short N — <working title JA> (<VI translation>)
- **Vì sao nên làm:** 2–3 câu: tin thật nào làm nền, cảm xúc gì, vì sao khán giả Nhật 50+ sẽ xem.
- **Độ hot hôm nay:** x/10 + bằng chứng (tin ngày nào, video đối thủ bao nhiêu view trong 48h).
- **Từ khóa hôm nay:** 5–8 từ khóa JA (dùng cho tiêu đề/tag), ghi cái nào đang lên.
- **Giờ đăng (JST, ghi kèm giờ VN = JST − 2h):** 11:00 / 13:00 / 15:00 / 17:00 mỗi ngày (không đăng buổi tối). Tin hot nhất đặt vào 11:00.
- **Tiêu đề JA** + **thumbnail 2 dòng** (dòng 1 vàng, dòng 2 đỏ).
- **Kịch bản song ngữ:** write it ONCE as `stories/<date>-<slug>/script.json` (format: stories/_template/script.json, rules:
  prompts/script-rules.md), with the `"plan"` block (slot, hot, why, ai). Then `python pipeline/plan_md.py <date>` writes
  `plans/<date>.md` (summary table + per-short bilingual table + AI prompt) and fails on a too-short script — fix and rerun.
  Do NOT hand-write the bilingual table.

- **Prompt ảnh AI cho chủ kênh** (mỗi short 1–2 ảnh; ảnh 01 = mở đầu + thumbnail). Viết bằng tiếng Việt theo đúng mẫu:

> Cho tôi hình ảnh <nhân vật chính, tên thật> và <nhân vật phụ> đang <hành động cụ thể> tại <địa điểm cụ thể>. <Cảm xúc / tư thế của từng người>. <Bối cảnh xung quanh>.
> Tỉ lệ 9:16 (dọc, cho Shorts)
> Ảnh góc nhìn toàn cảnh, trực diện, bao quát, thực tế, ảnh chân thực không giả, không AI, như ảnh chụp thật, tự nhiên và cảm xúc, chính xác chi tiết mặt, rõ mặt nhân vật. Chừa khoảng trống phía trên và phía dưới cho chữ tiêu đề.

## 3. End of file
A one-line summary: số short, giờ đăng, ảnh AI cần làm (tổng số).

## 0b. Topic scoreboard (owner rule 2026-11-21) — do this in every report
Use the "shorts" section of reports/<date>.json (views_now/likes_now from today; engagedViews, averageViewPercentage, averageViewDuration, shares, subscribersGained, videoThumbnailImpressions(ClickRate) once Analytics catches up, 1-3 days).
- Give every published short a topic tag (e.g. "Watson×Yamamoto", "Sasaki hometown", "Ohtani family", "Murakami Jingu") and keep a running table in prompts/topics.md: topic, shorts, views at 24 h, like rate, engaged-view %, avg view %, verdict.
- HOT topic = top-2 views at 24 h on the channel or like rate ≥ 1 %: continue it for the next 1-2 days, **max 1 short of that topic per day**, always a NEW heartwarming story (no-duplicate rule), never spam.
- WEAK topic = bottom of the day AND below channel median views at 24 h, or like rate < 0.3 %, or avg view % clearly lowest: drop it (mark "stop" in topics.md) unless big fresh news revives it.
- Packaging fixes from metrics, written into learnings.md with the evidence:
  - low avg view % / stayed-to-watch -> change the first 2 beats (stronger hook, shorter first line, faster payoff of the mid hook);
  - low thumbnail CTR (impressions) -> change thumbnail text / title pattern;
  - low like/comment rate -> stronger emotional climax + easier comment question;
  - high views but low engaged views -> the opening image/caption is not grabbing: start on the most emotional AI image + quote.
- The report shows this table and says, per topic: continue / stop / watch.
- Retention (`retention` per short in the report: watch ratio at 5/10/20/50/100% + `worst_drop` = the beat where most viewers leave; Studio says "not enough data" for days, the API has it after ~1 day): name the drop beat of yesterday's weakest shorts and check tomorrow's scripts do not repeat that pattern (prompts/script-rules.md, beat 2 rule).
- Viewer feedback (`viewer_feedback` in the report JSON: comments about voice, images, thumbnails): quote each new one in the report, decide a fix (voice direction in make_short.py, image rules, thumbnail), apply it to the next build and log it in learnings.md. Never ignore one.

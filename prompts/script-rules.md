# Script rules

- **Retention targets (from analytics):** "stayed to watch" ≥ 60 %, average view ≥ 80 % of length. 2026-11-20 baseline: 40.9 % stayed, 23 s of 41 s watched.
- **First 1 second decides everything:** beat 1 is spoken from frame 0 (no title card). First line ≤ 10 characters, a shocking fact or a question: 「大谷が泣いた。」「なぜ全員が号泣？」.
- **Length 60–75 s (owner rule 2026-11-20: at least 1 minute), 17–19 beats, ~4 s per image, about 420–460 Japanese characters of narration.** (2026-11-20: the approved energetic Gemini 3.x voice reads ~6.5 chars/s incl. pauses — 455–492 chars gave 73–86 s.) The pipeline refuses a render under 60 s.
- **Mid-video hooks:** every ~15 s open a new small question so viewers stay past the minute: 「だが、それだけではなかった。」「その理由は、2年前にあった。」「ところが――」. Every line must raise or answer a question; cut the rest.
- **Delay the payoff:** the answer to the hook comes in the last 25 % of the video, never earlier.
- **Loop ending:** the last line flows back into the first line (e.g. ends with 「…だから、彼は泣いた。」 → video restarts on 「大谷が泣いた。」) so replays count.
- **First comment (`"comment"` in script.json):** one easy question in Japanese that viewers answer in one word (「あなたなら何て書く？」). The uploader posts it.
- **Hook (beat 1, ≤ 3 s):** start at the most emotional moment, in medias res, with a curiosity gap. E.g. 「グラブを裏返した瞬間、20歳の若手は泣き崩れた――」 then rewind.
- **Beat 2 (biggest drop point, retention data 2026-11-26):** on 14 of 15 shorts the steepest loss came at beat 1-2 (5-8% of the video), right after the quote, when the narration turns into a news/background line (「今季限りで引退した、ミゲル・ロハス。」「ニューバランスが発表した…」「岩手・大船渡。…大会『Roki Series』」). The best keeper (Okayama, 80% at the end) went straight into the scene. Rule: beat 2 continues the scene of the quote: who is holding/finding/receiving what, where, now (「リグレーのロッカーで、佐藤輝明は小さな紙袋を見つけた。」), with the star's name in it. The news fact (contract, retirement, award) comes at beat 3-4 as half a line, never as its own opener.
- **By 20% of the video the mystery object/message must be on screen** (average curve: 1.07 at 10% -> 0.85 at 20% -> 0.66 at 50%).
- **Arc:** setup (real recent event) → small mystery → reveal (mark that beat `"sfx": "reveal"`) → reaction → warm closing line. Standalone, no "part 2".
- **Length:** see retention rules above (60–75 s); never over 90 s. One speaking character per short (voice limit). Each caption line ≤ 12 characters, split with `|` at natural phrase breaks.
- **Emotion per line** (`emo`): `n` storyteller, `whisper`, `sad`, `joy`, `hot`. Vary it — no three identical lines in a row.
- **Keywords** (`hl`): 1–2 per beat, the words the eye should catch.
- **Images:** each beat has a person photo query starting with the subject's name, or `"img": "ai/NN.jpg"` for an owner-made AI image.
- **Humanizer pass (required):** after drafting, rewrite like a real Japanese narrator: concrete details (place, time, object), varied sentence length, spoken endings (〜だった。〜のだ。), no AI clichés (「心温まる」「感動の嵐」「〜と言えるでしょう」 overused), no English-style structure. Run the installed `humanizer:humanizer` skill ONCE on all of the day's scripts (paste the narration lines of every story together; apply its cuts: staged openers, forced triads, not-X-but-Y, one-line moral closers, inflated words), then re-read in Japanese — the skill is English-tuned, so keep its structural cuts and keep natural Japanese wording.
- **Fiction:** fine to invent warm scenes around real events; never invent scandals, crimes, or negative claims about real people.

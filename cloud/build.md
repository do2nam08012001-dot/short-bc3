# Build + publish (cloud, env jp-video) — after the owner approves in the management chat

**The cloud never searches for photos.** Image search from cloud IPs returns the wrong people (2026-11-20: "Murakami"
gave other celebrities, Hello Kitty, dolls). The management chat (owner's PC) fetches and picks every photo at approval
time and sends them with the AI image to Drive; every beat in script.json then has `"img": "ai/<file>"`.

Drive layout: `gdrive:jp-studio/short-sport-3/inputs/<slug>/` = `01.<ext>` (owner's AI image) + `bNN.jpg` (picked photos) →
outputs go to `gdrive:jp-studio/short-sport-3/outputs/<slug>/` (short.mp4, thumbnail.jpg, preview.jpg) and `outputs/thumbs-<date>.jpg`.

1. `bash cloud/setup.sh` (ffmpeg, Japanese font, rclone, Python deps for the `python` on PATH; prints DRIVE OK). Use `python` (not python3) afterwards.
2. `bash cloud/drive.sh pending` → slugs to build. For each: `bash cloud/drive.sh pull <slug>` (→ stories/<slug>/ai/).
3. Check every beat has `img` and the file exists in stories/<slug>/ai/. If any is missing, stop and report it — do NOT run `fetch`.
4. `python pipeline/make_short.py render stories/<slug>` (Gemini Erinome news-anchor voice; Edge fallback; refuses < 60 s).
   Frames check: `ffmpeg -i stories/<slug>/out/short.mp4 -vf "select='eq(n\,5)+eq(n\,600)+eq(n\,1400)',scale=324:576,tile=3x1" -frames:v 1 stories/<slug>/out/preview.jpg`, then Read it.
5. Upload scheduled at the plan's JST slot: `python pipeline/yt_api.py upload stories/<slug> "YYYY-MM-DD HH:MM"`
   (needs GEMINI_API_KEY, SS3_YT_CLIENT_ID, SS3_YT_CLIENT_SECRET, SS3_YT_REFRESH_TOKEN; stop and say which is missing).
6. `bash cloud/drive.sh push <slug>`; thumbnail sheet: `python pipeline/thumb_sheet.py /tmp/thumbs-<date>.jpg stories/<slug>...`
   then `bash cloud/drive.sh push-file /tmp/thumbs-<date>.jpg outputs/thumbs-<date>.jpg`.
7. Commit only text: `git add stories/*/published.json && git commit -m "publish: <date>" && git push origin cloud`.
   Never commit images, audio or video (they are git-ignored).
8. Final message (Vietnamese, short): each short's link + publish time (JST and VN) + whether the designed thumbnail
   (out/thumbnail.jpg: AI image + yellow/red title) was set — the uploader prints "thumbnail set" / "thumbnail not set".

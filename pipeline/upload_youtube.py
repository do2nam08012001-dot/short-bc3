"""Upload a rendered Short through YouTube Studio with the owner's own login (free, no API, no Posty).

  python pipeline/upload_youtube.py login                                   # once: sign in to YouTube in the window
  python pipeline/upload_youtube.py upload stories/<slug> "2026-11-20 17:30"  # schedule at a JST time
  python pipeline/upload_youtube.py upload stories/<slug> private             # private test upload

Safety: any failed step (above all the altered/synthetic-content disclosure) stops before the
visibility step, so the video stays an unpublished draft. A screenshot is saved to out/upload_error.png.
"""
import json, os, re, sys
from datetime import datetime
from pathlib import Path
from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout

PROFILE = Path(os.environ.get("LOCALAPPDATA", ".")) / "short-sport-3" / "yt-profile"  # login stays here, outside the repo
STUDIO = "https://studio.youtube.com"


def browser(p, headless=False):
    PROFILE.mkdir(parents=True, exist_ok=True)
    # Tokyo timezone + English UI: the schedule picker then takes JST in a fixed "Nov 20, 2026" / "5:30 PM" format
    return p.chromium.launch_persistent_context(str(PROFILE), channel="chrome", headless=headless, locale="en-US",
                                                timezone_id="Asia/Tokyo", viewport={"width": 1400, "height": 950},
                                                args=["--disable-blink-features=AutomationControlled"])


def login():
    with sync_playwright() as p:
        ctx = browser(p); page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.goto(STUDIO)
        print("Sign in to the channel's Google account in the Chrome window (waiting up to 10 min)...")
        page.wait_for_url(re.compile(r"studio\.youtube\.com/channel/"), timeout=600_000)
        print("logged in:", page.url); ctx.close()


def title_100(t):
    """Studio limit is 100 characters; cut at the last full hashtag/word that fits."""
    if len(t) <= 100: return t
    cut = t[:100]; return cut[:cut.rfind(" ")] if " " in cut else cut


def click_any(page, selectors, what, timeout=8000):
    for s in selectors:
        try:
            page.locator(s).first.click(timeout=timeout); return
        except PWTimeout:
            continue
    raise RuntimeError(f"could not find: {what}")


def upload(story, when):
    story = Path(story).resolve(); s = json.loads((story / "script.json").read_text(encoding="utf-8"))
    mp4 = story / "out" / "short.mp4"; assert mp4.exists(), f"render first: {mp4}"
    with sync_playwright() as p:
        ctx = browser(p); page = ctx.pages[0] if ctx.pages else ctx.new_page()
        try:
            page.goto(STUDIO, wait_until="domcontentloaded")
            if "accounts.google" in page.url: raise RuntimeError("not signed in: run `upload_youtube.py login` first")
            click_any(page, ["#create-icon", "ytcp-button#create-icon"], "Create button")
            click_any(page, ["#text-item-0", "tp-yt-paper-item:has-text('Upload videos')"], "Upload videos")
            page.locator("input[type=file]").set_input_files(str(mp4))
            box = page.locator("#title-textarea #textbox"); box.wait_for(timeout=60_000)
            box.click(); page.keyboard.press("Control+A"); page.keyboard.type(title_100(s["title"]))
            d = page.locator("#description-textarea #textbox"); d.click(); d.fill(s["description"])
            click_any(page, ["tp-yt-paper-radio-button[name='VIDEO_MADE_FOR_KIDS_NOT_MFK']"], "Not made for kids")
            click_any(page, ["#toggle-button", "ytcp-button:has-text('Show more')"], "Show more")
            # Required disclosure: realistic AI images of real people -> "altered or synthetic content: Yes"
            click_any(page, ["tp-yt-paper-radio-button[name='VIDEO_HAS_ALTERED_CONTENT_YES']",
                             "#altered-content-radios tp-yt-paper-radio-button:first-child",
                             "ytcp-video-metadata-altered-content tp-yt-paper-radio-button:has-text('Yes')"], "altered content = Yes")
            try:
                tags = page.locator("#tags-container input, input[aria-label='Tags']").first
                tags.fill(",".join(s.get("tags", [])) + ",", timeout=5000)
            except PWTimeout:
                print("  (tags field not found, skipped)")
            for _ in range(3): page.locator("#next-button").click(); page.wait_for_timeout(1200)
            if when == "private":
                click_any(page, ["tp-yt-paper-radio-button[name='PRIVATE']"], "Private")
            else:
                t = datetime.strptime(when, "%Y-%m-%d %H:%M")  # JST (browser timezone is Asia/Tokyo)
                click_any(page, ["#second-container-expand-button"], "Schedule")
                click_any(page, ["#datepicker-trigger"], "date picker")
                di = page.locator("ytcp-date-picker tp-yt-paper-input input").first
                di.fill(t.strftime("%b %d, %Y").replace(" 0", " ")); di.press("Enter")
                ti = page.locator("#time-of-day-container input, ytcp-form-input-container#time-of-day-container input").first
                ti.click(); ti.fill(t.strftime("%I:%M %p").lstrip("0")); ti.press("Enter")
            page.locator("#done-button:not([disabled])").wait_for(timeout=600_000)  # waits for upload to finish
            link = page.locator("a.ytcp-video-info, .video-url-fadeable a").first.get_attribute("href", timeout=10_000)
            page.locator("#done-button").click(); page.wait_for_timeout(4000)
            print("uploaded:", link, "|", "private" if when == "private" else f"scheduled {when} JST")
            (story / "out" / "upload.json").write_text(json.dumps({"url": link, "when": when}, ensure_ascii=False), encoding="utf-8")
        except Exception as e:
            page.screenshot(path=str(story / "out" / "upload_error.png"), full_page=True)
            print("UPLOAD STOPPED (video left as draft):", e); sys.exit(1)
        finally:
            ctx.close()


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "login": login()
    elif len(sys.argv) == 4 and sys.argv[1] == "upload": upload(sys.argv[2], sys.argv[3])
    else: sys.exit(__doc__)

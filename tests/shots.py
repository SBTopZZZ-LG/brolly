#!/usr/bin/env python3
"""Screenshot every Brolly example page.

Usage: python3 tests/shots.py [dawn|noon|dusk|night] [--gallery] [name ...]
Expects `npm run preview` (python http.server on :4173) to be running.

Without --gallery the PNGs go to $BROLLY_SHOTS_DIR (or a temp directory).
With --gallery they go to docs/examples/ as 1600px-wide WebP, the set the
README gallery and examples/README.md link to.

Requires Playwright and Pillow.
"""
import os
import pathlib
import shutil
import sys
import tempfile

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = "http://127.0.0.1:4173/examples"
WIDTH, HEIGHT, DSF = 1440, 1000, 2
GALLERY_WIDTH = 1600
PAGES = [
    ("00-index", "index.html"),
    ("01-tasks", "tasks/index.html"),
    ("02-notes", "notes/index.html"),
    ("03-habits", "habits/index.html"),
    ("04-focus", "focus/index.html"),
    ("05-library", "library/index.html"),
    ("06-expenses", "expenses/index.html"),
    ("07-journal", "journal/index.html"),
    ("08-flashcards", "flashcards/index.html"),
]

# Pages that open empty get a realistic entry so a screenshot shows the thing working.
PREP = {
    "07-journal": """() => {
        const t = document.querySelector('#text');
        t.value = 'Tidied the cupboard behind the kettle. Found two more kettles, both ours.\\n\\n'
          + 'Replied to the email instead of drafting a reply into the void for a third day.\\n\\n'
          + 'Walked the long way home because the light was doing something worth looking at.';
        t.dispatchEvent(new Event('input', { bubbles: true }));
        const m = document.querySelector('input[name="mood"][value="good"]');
        m.checked = true; m.dispatchEvent(new Event('change', { bubbles: true }));
      }""",
    "08-flashcards": """() => {
        const card = document.querySelector('#card'), good = document.querySelector('[data-grade="good"]');
        for (let i = 0; i < 3; i++) { card.click(); good.click(); }
        card.click();
      }""",
}

THEMES = {"light": "dawn", "dawn": "dawn", "noon": "noon", "dusk": "dusk", "dark": "night", "night": "night"}
args = sys.argv[1:]
gallery = "--gallery" in args
args = [a for a in args if a != "--gallery"]
theme = args.pop(0) if args and args[0] in THEMES else "dawn"
theme_attr = THEMES[theme]
only = args or None
root = pathlib.Path(os.environ.get("BROLLY_SHOTS_DIR", pathlib.Path(tempfile.gettempdir()) / "brolly-shots"))
out_dir = (ROOT / "docs" / "examples") if gallery else (root / theme)
out_dir.mkdir(parents=True, exist_ok=True)

CHROMIUM = os.environ.get("BROLLY_CHROMIUM") or shutil.which("chromium") or shutil.which("chromium-browser") or shutil.which("google-chrome")
LAUNCH = {"executable_path": CHROMIUM} if CHROMIUM else {}

with sync_playwright() as p:
    browser = p.chromium.launch(**LAUNCH, args=["--force-color-profile=srgb", "--font-render-hinting=none"])
    ctx = browser.new_context(
        viewport={"width": WIDTH, "height": HEIGHT},
        device_scale_factor=DSF,
        color_scheme="dark" if theme_attr in ("dusk", "night") else "light",
    )
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
    for name, path in PAGES:
        if only and name not in only:
            continue
        page.goto(f"{BASE}/{path}", wait_until="networkidle")
        if theme_attr != "dawn":
            page.evaluate("t => document.documentElement.setAttribute('data-theme', t)", theme_attr)
            page.wait_for_timeout(200)
        if name in PREP:
            page.evaluate(PREP[name])
            page.wait_for_timeout(200)
        page.evaluate("document.fonts.ready")
        page.wait_for_timeout(900)
        metrics = page.evaluate(
            """() => {
                 const stage = document.querySelector('.br-stage');
                 const box = stage.getBoundingClientRect();
                 const top = box.top + window.scrollY;
                 let bottom = 0;
                 stage.querySelectorAll(':scope > *').forEach((c) => {
                   if (c.classList.contains('br-aurora')) return; /* decorative backdrop fills the stage */
                   const b = c.getBoundingClientRect().bottom + window.scrollY;
                   if (b > bottom) bottom = b;
                 });
                 return { stage: Math.round(box.height), content: Math.round(bottom - top) };
               }"""
        )
        slug = name.split("-", 1)[1] if gallery else name
        raw = out_dir / f"_raw-{name}.png"
        page.screenshot(path=str(raw), full_page=True)
        img = Image.open(raw)
        content_h = max(760, metrics["content"] + 40)
        crop_h = min(img.height, metrics["stage"] * DSF, content_h * DSF)
        img = img.crop((0, 0, img.width, crop_h))
        raw.unlink()
        if gallery:
            final = out_dir / f"{slug}.webp"
            w = min(GALLERY_WIDTH, img.width)
            img = img.resize((w, round(img.height * w / img.width)), Image.Resampling.LANCZOS)
            img.save(final, "WEBP", quality=86, method=6)
        else:
            final = out_dir / f"{slug}.png"
            img.save(final, optimize=True)
        print(f"{slug}: {img.width // (1 if gallery else DSF)}x{img.height // (1 if gallery else DSF)} {final.stat().st_size // 1024}KB errors={len(errors)}")
        for error in errors:
            print("   ", error)
        errors.clear()
    browser.close()

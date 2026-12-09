#!/usr/bin/env python3
"""Exercise the behaviours that make the kit a kit, not a stylesheet."""
import os
import shutil
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
CHROMIUM = os.environ.get("BROLLY_CHROMIUM") or shutil.which("chromium") or shutil.which("chromium-browser") or shutil.which("google-chrome")
LAUNCH = {"executable_path": CHROMIUM} if CHROMIUM else {}
PREVIEWS = ROOT / "docs" / "previews"


def load(page, name):
    page.goto("file://" + str(PREVIEWS / f"{name}.html"))
    page.wait_for_timeout(250)


def main():
    checks = []

    def check(name, ok, detail=""):
        checks.append((name, bool(ok), detail))
        print(("ok   " if ok else "FAIL ") + name + (f" — {detail}" if detail and not ok else ""))

    with sync_playwright() as p:
        browser = p.chromium.launch(**LAUNCH)
        page = browser.new_page(viewport={"width": 1100, "height": 800})

        # Tabs
        load(page, "Tabs")
        page.locator(".br-tabs__tab", has_text="This week").click()
        check("tabs switch", "Showing:" in page.locator("#o").inner_text())
        check("tabs aria", page.locator(".br-tabs__tab", has_text="This week").get_attribute("aria-selected") == "true")

        # Command bar
        load(page, "CommandBar")
        page.locator("#go").click()
        page.wait_for_timeout(200)
        check("command bar opens", page.locator(".br-cmd").count() > 0 and page.locator(".br-cmd").is_visible())
        page.keyboard.type("new")
        page.wait_for_timeout(200)
        check("command bar filters", page.locator(".br-cmd__item").count() >= 1)
        page.keyboard.press("Escape")
        page.wait_for_timeout(500)
        check("command bar closes", page.locator(".br-cmd").is_visible() is False if page.locator(".br-cmd").count() else True)

        # Bloom
        load(page, "Bloom")
        page.locator("#d").click()
        page.wait_for_timeout(250)
        check("bloom dialog opens", page.locator(".br-bloom").count() > 0)
        page.keyboard.press("Escape")
        page.wait_for_timeout(600)
        check("bloom closes", page.locator(".br-bloom:visible").count() == 0)
        page.locator("#m").click()
        page.wait_for_timeout(500)
        check("bloom menu opens", page.locator(".br-bloom--menu .br-menu__item").count() > 0)
        page.keyboard.press("Escape")
        page.wait_for_timeout(100)

        # Bloom: a string panel may have more than one root element
        load(page, "Bloom")
        page.evaluate(
            "() => { window._mr = Brolly.Bloom.open({ panel: "
            "'<p id=\"mr1\">one</p><p id=\"mr2\">two</p><button id=\"mrb\" data-br-close=\"yes\">ok</button>' }); }"
        )
        page.wait_for_timeout(250)
        check("bloom keeps every root", page.locator(".br-bloom #mr2").count() == 1)
        check("bloom keeps trailing action", page.locator(".br-bloom #mrb").count() == 1)
        page.locator(".br-bloom #mrb").click()
        page.wait_for_timeout(1000)
        check("bloom multi-root action closes", page.locator(".br-bloom:visible").count() == 0)
        text_panel = page.evaluate(
            "() => { try { const h = Brolly.Bloom.open({ panel: 'just text' });"
            " const r = h.panel.tagName + ':' + h.panel.textContent; h.close(); return r; }"
            " catch (e) { return 'THREW ' + e; } }"
        )
        check("bloom accepts text-only panel", text_panel == "DIV:just text", text_panel)
        page.wait_for_timeout(300)

        # Bloom menu: arrow keys with nothing focused
        arrows = page.evaluate(
            """() => {
                 const press = (k) => document.dispatchEvent(new KeyboardEvent('keydown', { key: k, bubbles: true, cancelable: true }));
                 const h = Brolly.Bloom.open({ kind: 'menu', trigger: document.querySelector('#m') || document.body,
                   panel: '<div><button class="br-menu__item" role="menuitem">A</button><button class="br-menu__item" role="menuitem">B</button><button class="br-menu__item" role="menuitem">C</button></div>' });
                 const out = {};
                 document.activeElement.blur(); press('ArrowUp'); out.up = document.activeElement.textContent.trim();
                 document.activeElement.blur(); press('ArrowDown'); out.down = document.activeElement.textContent.trim();
                 press('ArrowUp'); out.wrapUp = document.activeElement.textContent.trim();
                 press('ArrowDown'); press('ArrowDown'); out.wrapDown = document.activeElement.textContent.trim();
                 h.close();
                 return out;
               }"""
        )
        check("menu ArrowUp from no focus lands on last", arrows["up"] == "C", str(arrows))
        check("menu ArrowDown from no focus lands on first", arrows["down"] == "A", str(arrows))
        check("menu arrows wrap", arrows["wrapUp"] == "C" and arrows["wrapDown"] == "B", str(arrows))
        page.wait_for_timeout(400)

        # Field: helper markup carries the error slot setInvalid writes into
        load(page, "Field")
        field = page.evaluate(
            """() => {
                 const host = document.createElement('div');
                 host.innerHTML = Brolly.Field.html({ label: 'Name', id: 'check-name' });
                 document.body.appendChild(host);
                 const f = host.querySelector('.br-field'), i = f.querySelector('.br-field__input');
                 const m = f.querySelector('.br-field__msg');
                 const emptyGap = m ? getComputedStyle(m).marginTop : null;
                 Brolly.Field.setInvalid(f, 'Name is required');
                 const out = { hasMsg: !!m, text: m && m.textContent.trim(), invalid: f.getAttribute('data-invalid'),
                   ariaInvalid: i.getAttribute('aria-invalid'), described: i.getAttribute('aria-describedby'),
                   live: m && m.getAttribute('aria-live'), gaps: emptyGap, gap: m ? getComputedStyle(m).marginTop : null };
                 Brolly.Field.setInvalid(f, '');
                 out.after = { text: m ? m.textContent : null, invalid: f.getAttribute('data-invalid'),
                   ariaInvalid: i.getAttribute('aria-invalid'), described: i.getAttribute('aria-describedby'),
                   gap: m ? getComputedStyle(m).marginTop : null };
                 out.afterGap = out.after.gap;
                 host.remove();
                 return out;
               }"""
        )
        check("field html has an empty error slot", field["hasMsg"] and field["gaps"] == "0px", str(field))
        check("filled error slot has the message gap", field["gap"] == "8px" and field["afterGap"] == "0px", str(field))
        check("setInvalid writes the message", field["text"] == "Name is required" and field["invalid"] == "true", str(field))
        check("setInvalid wires aria", field["ariaInvalid"] == "true" and (field["described"] or "").startswith("br-field-msg-"), str(field))
        check("setInvalid clears message and aria", field["after"]["text"] == "" and field["after"]["ariaInvalid"] is None and field["after"]["described"] is None, str(field))

        # Island
        load(page, "Island")
        page.locator("[data-t=saved]").click()
        page.wait_for_timeout(300)
        check("island toast", page.locator(".br-island").count() > 0)
        check("toast copy", "Saved." in page.locator("body").inner_text())

        # Island: a queued toast returns a live handle, not a stub
        page.wait_for_timeout(6200)  # let the preview toast take its rich 5.6s timeout
        queued = page.evaluate(
            """() => new Promise((res) => {
                 window._first = Brolly.Island.show({ title: 'First', sticky: true });
                 window._second = Brolly.Island.show({ title: 'Second', detail: 'queued' });
                 window._second.update({ detail: 'progress 50%', sticky: true });
                 const counted = document.querySelectorAll('.br-island').length;
                 window._first.close();
                 setTimeout(() => {
                   const t = document.querySelector('.br-island__title'), d = document.querySelector('.br-island__detail');
                   res({ counted, n: document.querySelectorAll('.br-island').length, title: t && t.textContent, detail: d && d.textContent });
                 }, 700);
               })"""
        )
        check("island shows one toast at a time", queued["counted"] == 1 and queued["n"] == 1, str(queued))
        check("queued toast shows the updates it took while waiting", queued["title"] == "Second" and queued["detail"] == "progress 50%", str(queued))
        cancelled = page.evaluate(
            """() => new Promise((res) => {
                 window._victim = Brolly.Island.show({ title: 'Victim' });
                 window._victim.close();
                 window._second.close();
                 setTimeout(() => res({ n: document.querySelectorAll('.br-island').length,
                   titles: [...document.querySelectorAll('.br-island__title')].map((e) => e.textContent) }), 1200);
               })"""
        )
        check("closing a queued toast cancels it", cancelled["n"] == 0, str(cancelled))

        # Brolly.toast: the options-object form the previews use (#5)
        shapes = page.evaluate(
            """() => new Promise((res) => {
                 const read = () => { const el = document.querySelector('.br-island');
                   return el ? { title: el.querySelector('.br-island__title').textContent,
                                 detail: el.querySelector('.br-island__detail').textContent,
                                 tone: el.getAttribute('data-tone') } : null; };
                 const out = {};
                 const h1 = Brolly.toast({ title: 'Saved.', detail: 'Smugly, but saved.', tone: 'success' });
                 out.object = read();
                 h1.close();
                 setTimeout(() => {
                   const h2 = Brolly.toast('saved', { detail: 'overridden' });
                   out.key = read();
                   h2.close();
                   res(out);
                 }, 500);
               })"""
        )
        check("toast accepts an options object",
              bool(shapes.get("object"))
              and shapes["object"]["title"] == "Saved."
              and shapes["object"]["detail"] == "Smugly, but saved."
              and shapes["object"]["tone"] == "success", str(shapes))
        check("toast keeps voice-key overrides",
              bool(shapes.get("key")) and shapes["key"]["title"] == "Saved."
              and shapes["key"]["detail"] == "overridden", str(shapes))

        # Hold to confirm
        load(page, "HoldButton")
        hold = page.locator(".br-hold").first
        box = hold.bounding_box()
        page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        page.mouse.down()
        page.wait_for_timeout(1100)
        page.mouse.up()
        page.wait_for_timeout(300)
        check("hold confirms", page.locator(".br-island").count() > 0 and "Gone." in page.locator("body").inner_text())

        # Showcase: app behaviours
        load(page, "Showcase")
        rows = page.locator(".br-row").count()
        check("showcase rows", rows >= 5, f"{rows} rows")
        if rows:
            page.locator(".br-check__box").first.click()
            check("row toggles done", page.locator('.br-row[data-done="true"]').count() >= 1)
        page.locator("#cmd").click()
        page.wait_for_timeout(250)
        check("showcase command bar", page.locator(".br-cmd").count() > 0)
        page.keyboard.press("Escape")
        page.wait_for_timeout(150)
        page.locator("#add").click()
        page.wait_for_timeout(250)
        check("showcase bloom", page.locator(".br-bloom").count() > 0)
        page.keyboard.press("Escape")

        # Gallery theme + filter
        page.goto("file://" + str(ROOT / "docs" / "index.html"))
        page.wait_for_timeout(600)
        cards = page.locator(".card").count()
        check("gallery cards", cards >= 30, str(cards))
        page.locator('[data-set-theme="night"]').click()
        page.wait_for_timeout(400)
        src = page.locator(".card iframe").first.get_attribute("src")
        check("gallery theme propagates", "theme=night" in (src or ""), src or "")
        page.locator('[data-filter="Actions"]').click()
        visible = page.locator(".card:visible").count()
        check("gallery filter", 0 < visible < cards, f"{visible}/{cards}")

        browser.close()

    failed = [c for c in checks if not c[1]]
    print(f"\n{len(checks) - len(failed)}/{len(checks)} passed")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()

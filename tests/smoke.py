"""Browser run through the whole story: real app, real import, simulated Fediverse.

Usage: uv run python tests/smoke.py [--screenshots docs/screenshots]
"""

import argparse
import base64
import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tests.fakemasto import FakeFediverse  # noqa: E402

ORIGIN = "http://localhost:8765"
DECK = ROOT / "demo" / "licht-ueber-dem-hackspace.pdf"
DECK_V2 = ROOT / "demo" / "licht-ueber-dem-hackspace-v2.pdf"
KEYNOTE = ROOT / "tests" / "data" / "fixture.key"
CHROMIUM = shutil.which("chromium-browser") or shutil.which("chromium")
DESKTOP = {"width": 1440, "height": 900}
MOBILE = {"width": 390, "height": 844}


class Run:
    def __init__(self, shots: Path | None):
        self.shots = shots
        self.errors: list[str] = []

    def back_to_desktop(self, page):
        page.set_viewport_size(DESKTOP)
        # <picture> swaps the logo a moment later; until then the header measures wrong.
        expect(page.locator(".brand img")).to_have_js_property("width", 160)
        # It also slides back if the search was in use at phone width.
        page.locator(".brand").evaluate(
            "brand => Promise.allSettled(brand.getAnimations().map(move => move.finished)).then(() => null)"
        )

    def shot(self, page, name: str, full=False):
        if not self.shots:
            return
        page.wait_for_load_state("networkidle")
        for label, size in (("desktop", DESKTOP), ("mobil", MOBILE)):
            page.set_viewport_size(size)
            page.screenshot(path=self.shots / f"{name}-{label}.png", full_page=full)
        self.back_to_desktop(page)

    def narrow_ok(self, page, where: str):
        for size in (320, 768):
            page.set_viewport_size({"width": size, "height": 1024})
            width = page.evaluate("document.documentElement.scrollWidth")
            assert width <= size, f"{where}: {width}px wide at {size}px"
        self.back_to_desktop(page)

    def new_page(self, browser):
        context = browser.new_context(viewport=DESKTOP, locale="de-DE")
        page = context.new_page()
        page.on("pageerror", lambda error: self.errors.append(str(error)))
        return page


def connect(page, handle: str):
    """Fill the single account field; the fake home server approves at once."""
    page.get_by_label("Deine bestehende Fediverse-Adresse reicht:").fill(handle)
    page.locator("form:has([data-account]) button[type=submit]").click()


def open_conversation(page, url: str):
    page.goto(url)
    expect(page.locator("#gespraech .counts")).to_be_visible(timeout=15000)


def send_reply(page, text: str):
    box = page.locator("#reply-text")
    box.fill(box.input_value() + text)
    page.get_by_role("button", name="Öffentlich senden").click()


def drop_files(page, contents: list[bytes]):
    """Drag and drop PDF files onto the drop area, as a browser would hand them over."""
    transfer = page.evaluate_handle(
        """(files) => {
          const transfer = new DataTransfer();
          files.forEach((data, index) => {
            const bytes = Uint8Array.from(atob(data), (c) => c.charCodeAt(0));
            transfer.items.add(new File([bytes], `talk-${index}.pdf`, { type: "application/pdf" }));
          });
          return transfer;
        }""",
        [base64.b64encode(content).decode() for content in contents],
    )
    for event in ("dragover", "drop"):
        page.dispatch_event("[data-drop]", event, {"dataTransfer": transfer})


# Replaces the overview by made-up copies of its cards.
FILL = """() => {
      window.fill = (groups, size) => {
        const root = document.querySelector("[data-results]");
        const list = root.querySelector("[data-grid]");
        const strip = list.querySelector(".group").cloneNode(true);
        const card = list.querySelector(".talk").cloneNode(true);
        const items = [];
        for (let group = 1; group <= groups; group += 1) {
          const head = strip.cloneNode(true);
          head.id = `g-${group}`;
          head.querySelector("h2").textContent = `Gruppe ${group}`;
          items.push(head);
          for (let talk = 1; talk <= size(group); talk += 1) {
            const copy = card.cloneNode(true);
            copy.querySelector("strong").textContent = `Vortrag ${group}/${talk}`;
            items.push(copy);
          }
        }
        list.replaceChildren(...items);
        const rail = root.querySelector("[data-rail]");
        rail.replaceChildren(rail.querySelector(".rail-top"));
        window.scrollTo(0, 0);
        setupRail(root);
      };
    }"""


def long_lists(page) -> None:
    """The page rail with more talks than it has room for: made-up copies of the cards on the page."""
    page.evaluate(FILL)
    rail = page.locator("[data-rail]")
    names = rail.locator(".rail-name:visible")
    aimed = rail.locator(".rail-group.aimed")
    box = page.viewport_size

    def strip_to(share: float) -> None:
        area = rail.locator(".rail-aim").bounding_box()
        page.mouse.move(box["width"] - 10, area["y"] + area["height"] * share)
        page.mouse.move(box["width"] - 12, area["y"] + area["height"] * share)
        expect(aimed.locator(".rail-name")).to_be_visible()
        page.wait_for_function(  # the names have come in
            "() => !document.querySelector('[data-rail]').getAnimations({ subtree: true }).length"
        )

    # Few enough: marks as ever, no strip.
    page.evaluate("fill(20, () => 8)")
    expect(rail.locator(".rail-cell")).to_have_count(160)
    expect(rail.locator(".rail-heat")).to_be_hidden()
    # Close together, the marked name still leaves its neighbours alone.
    page.evaluate("fill(Math.floor((innerHeight - 120) / 18), () => 1)")
    expect(rail.locator(".rail-heat")).to_be_hidden()
    many = rail.locator(".rail-group").count()
    rail.locator(".rail-group").nth(many // 2).hover()
    expect(names).to_have_count(many + 1)
    page.mouse.move(300, 300)
    expect(names).to_have_count(0)
    # Too many rows, but every name fits.
    page.evaluate("fill(20, (group) => (group % 3 ? 90 : 1))")
    expect(rail.locator(".rail-heat")).to_be_visible()
    expect(rail.locator(".rail-cell")).to_have_count(0)
    rail.hover()
    expect(names).to_have_count(21)  # all of them and "to the top"
    # A resize that leaves the rail as it is must not lose the places on it.
    page.set_viewport_size({"width": box["width"] - 2, "height": box["height"]})
    page.wait_for_timeout(200)
    page.set_viewport_size(box)
    before = page.evaluate("scrollY")
    for number in (1, 7, 12, 18):  # the strip belongs to the names: its stretch leads to the group
        link = rail.locator(".rail-group").nth(number - 1)
        row = link.bounding_box()
        page.mouse.move(box["width"] - 12, row["y"] + row["height"] / 2)
        expect(link.locator(".rail-name")).to_be_visible()
        page.mouse.down()
        page.mouse.up()
        expect(page.locator(".stuck h2")).to_have_text(f"Gruppe {number}")
        page.go_back()
        page.wait_for_function("before => Math.abs(scrollY - before) < 2", arg=before)
    page.mouse.move(300, 300)
    page.evaluate("document.activeElement.blur()")
    expect(names).to_have_count(0)
    # A name among marks or beside the strip closes the rail too. Ground and names leave as one piece.
    rail.hover()
    label = rail.locator(".rail-group").nth(6).locator(".rail-name")
    label.click()
    expect(names).to_have_count(0)
    page.wait_for_timeout(300)
    expect(names).to_have_count(0)
    page.mouse.move(300, 300)
    apart = rail.evaluate("""rail => {
        const shift = (element, pseudo) => parseFloat(getComputedStyle(element, pseudo).translate) || 0;
        const name = rail.querySelector(".rail-group .rail-name");
        return [true, false].map(open => {
            rail.classList.toggle("open", open);
            shift(name);
            const runs = rail.getAnimations({ subtree: true });
            for (const run of runs) { run.pause(); run.currentTime = 80; }
            const row = name.parentElement;
            const found = [shift(rail, "::before"), shift(name), shift(row, "::before")];
            for (const run of runs) run.finish();
            return found;
        });
    }""")
    for ground, *others in apart:
        assert ground > 5 and all(abs(ground - other) < 1 for other in others), apart
    page.go_back()
    page.wait_for_function("before => Math.abs(scrollY - before) < 2", arg=before)
    # Not even the names fit: they run along with the strip and stand still under the pointer.
    page.evaluate("fill(400, (group) => (group % 50 ? 1 : 30))")
    for share, first in ((0, 1), (0.5, None), (0.999, 400)):
        strip_to(share)
        name = aimed.inner_text()
        if first:
            assert name == f"Gruppe {first}", name
        row = aimed.bounding_box()
        assert row["height"] >= 24
        page.mouse.move(row["x"] + 20, row["y"] + 12, steps=8)
        link = rail.get_by_role("link", name=f"{name},")
        assert link.bounding_box() == row, "the names moved away from the pointer"
        page.mouse.down()
        page.mouse.up()
        expect(page.locator(".stuck h2")).to_have_text(name)
        expect(names).to_have_count(0)  # a click on a name closes the rail
        page.wait_for_timeout(300)
        expect(names).to_have_count(0)  # and it stays closed under the resting pointer
        page.mouse.move(300, 300)
    # The names are as bright as their stretch of the strip, and the darkest still reads.
    small, large = rail.evaluate("""rail => {
        const light = color => {
            const probe = document.createElement("canvas").getContext("2d");
            probe.fillStyle = color;
            probe.fillRect(0, 0, 1, 1);
            const [r, g, b] = [...probe.getImageData(0, 0, 1, 1).data].map(value => {
                const part = value / 255;
                return part <= .04045 ? part / 12.92 : ((part + .055) / 1.055) ** 2.4;
            });
            return .2126 * r + .7152 * g + .0722 * b + .05;
        };
        const ground = light(getComputedStyle(rail, "::before").backgroundColor);
        const links = rail.querySelectorAll(".rail-group");
        return [100, 99].map(index => light(getComputedStyle(links[index]).color) / ground);
    }""")
    assert 4.5 <= small < large - 3, (small, large)
    # A click on the strip itself opens the group marked.
    strip_to(0.37)
    name = aimed.inner_text()
    page.mouse.down()
    page.mouse.up()
    expect(page.locator(".stuck h2")).to_have_text(name)
    page.mouse.move(300, 300)
    page.evaluate("document.activeElement.blur()")
    expect(names).to_have_count(0)
    # After a very large group the names still lie beside the pointer.
    page.evaluate("fill(60, (group) => (group === 1 ? 900 : 1))")
    strip_to(0.5)
    row = rail.locator(".rail-group.aimed").bounding_box()
    area = rail.locator(".rail-aim").bounding_box()
    assert abs(row["y"] + row["height"] / 2 - area["y"] - area["height"] / 2) <= 13
    page.mouse.move(300, 300)
    expect(names).to_have_count(0)
    page.evaluate("fill(400, (group) => (group % 50 ? 1 : 30))")
    # The wheel moves the names, not the page.
    strip_to(0.5)
    row = rail.locator(".rail-group.aimed").bounding_box()
    page.mouse.move(row["x"] + 20, row["y"] + 12, steps=4)
    before = page.evaluate("scrollY")
    link = rail.locator(".rail-group").nth(200)
    start = link.bounding_box()["y"]
    page.mouse.wheel(0, 240)
    page.wait_for_function(
        """start => {
             const { y } = document.querySelectorAll(".rail-group")[200].getBoundingClientRect();
             return Math.abs(y - start + 240) < 2;
           }""",
        arg=start,
    )
    assert page.evaluate("scrollY") == before
    page.mouse.move(300, 300)
    # The keyboard brings the focused name into view.
    rail.locator(".rail-group").nth(299).focus()
    page.keyboard.press("PageDown")
    link = rail.locator(".rail-group").nth(309)
    expect(link).to_be_focused()
    expect(link.locator(".rail-name")).to_be_visible()
    assert 0 < link.bounding_box()["y"] < box["height"] - 24
    page.keyboard.press("Escape")
    # Back to marks when the list is short again.
    page.evaluate("document.activeElement.blur(); fill(20, () => 8)")
    expect(rail.locator(".rail-heat")).to_be_hidden()


def touch_rail(browser, address: str) -> None:
    """The page rail on a phone: the grip, both gears of the drag, and the tapped names."""
    context = browser.new_context(viewport=MOBILE, has_touch=True, is_mobile=True)
    page = context.new_page()
    page.goto(address)
    page.evaluate(FILL)
    touch = context.new_cdp_session(page)
    box, grip = page.locator("[data-grip]"), page.locator(".touch-grip")
    names = page.locator(".touch-names a")
    aimed = page.locator(".touch-names .aimed")
    edge = MOBILE["width"] - 18

    def finger(kind: str, *at: float) -> None:
        points = [{"x": at[0], "y": at[1]}] if at else []
        touch.send("Input.dispatchTouchEvent", {"type": f"touch{kind}", "touchPoints": points})

    def drag(y: float) -> None:
        page.evaluate("scrollBy(0, 30)")
        expect(box).to_have_class(re.compile("moving"))
        page.wait_for_timeout(100)
        rect = grip.bounding_box()
        middle = rect["y"] + rect["height"] / 2
        finger("Start", edge, middle)
        finger("Move", edge, middle + 12)
        finger("Move", edge, y)
        expect(aimed).to_be_visible()
        page.wait_for_function(  # the page has followed the finger
            """y => {
                const box = document.querySelector(".touch-grip").getBoundingClientRect();
                return Math.abs(box.top + box.height / 2 - y) < 2;
            }""",
            arg=y,
        )

    page.evaluate("fill(2, () => 1)")
    expect(box).to_have_attribute("hidden", "")  # short
    page.evaluate("fill(300, (group) => (group % 50 ? 1 : 30))")
    expect(box).not_to_have_attribute("hidden", "")
    expect(page.locator("[data-rail]")).to_be_hidden()
    expect(page.locator(".touch-panel")).to_be_hidden()
    # Along the edge: letting go leads to the group marked, and "back" returns.
    page.evaluate("scrollTo(0, 5000)")
    drag(500)
    before = page.evaluate("scrollY")
    group = aimed.inner_text()
    finger("End")
    expect(page.locator(".touch-panel")).to_be_hidden()
    expect(page.locator(".stuck h2")).to_have_text(group)
    page.go_back()
    page.wait_for_function("before => Math.abs(scrollY - before) < 2", arg=before)
    # Over the names they stand still.
    drag(400)
    place = "document.querySelector('.touch-names').firstElementChild.style.translate"
    before = page.evaluate(place)
    for step in range(1, 10):
        finger("Move", edge - step * 12, 400 + step)
    # The finger also slips down a little, which may lead into the next name: wait for the one below it.
    page.wait_for_function(
        """y => {
            const row = document.querySelector(".touch-names .aimed").getBoundingClientRect();
            return row.top <= y && y < row.bottom;
        }""",
        arg=409,
    )
    group = aimed.inner_text()
    rect = aimed.bounding_box()
    assert rect["height"] >= 44
    finger("Move", edge - 120, rect["y"] + rect["height"] * 2.5)
    wanted = f"Gruppe {int(group.split()[1]) + 2}"
    expect(aimed).to_have_text(wanted)
    assert page.evaluate(place) == before, "the names moved away from the finger"
    finger("End")
    expect(page.locator(".stuck h2")).to_have_text(wanted)
    # The address bar changes the window while the finger is down.
    drag(500)
    page.set_viewport_size({"width": MOBILE["width"], "height": 760})
    page.wait_for_timeout(200)
    finger("Move", edge, 600)
    page.wait_for_timeout(100)
    group = aimed.inner_text()
    assert int(group.split()[1]) > 200, group
    finger("End")
    expect(page.locator(".stuck h2")).to_have_text(group)
    expect(grip).to_be_in_viewport()
    page.set_viewport_size(MOBILE)
    page.wait_for_timeout(200)
    # Further left, or taken over by the system: called off.
    for end in ("End", "Cancel"):
        drag(300)
        before = page.evaluate("scrollY")
        if end == "End":
            finger("Move", 10, 300)
            expect(aimed).to_have_count(0)
        finger(end)
        expect(page.locator(".touch-panel")).to_be_hidden()
        assert page.evaluate("scrollY") == before
    # Above the names there is nothing to let go on.
    drag(300)
    for step in range(1, 10):
        finger("Move", edge - step * 12, 300)
    finger("Move", edge - 120, 30)
    expect(aimed).to_have_count(0)
    finger("End")
    expect(page.locator(".touch-panel")).to_be_hidden()
    grip.press("Enter")  # a drag must not swallow the next press
    expect(grip).to_have_attribute("aria-expanded", "true")
    grip.press("Enter")
    # Tapped, the names stay open with the current one in view.
    page.evaluate("scrollBy(0, 30)")
    page.wait_for_timeout(100)
    grip.tap()
    expect(grip).to_have_attribute("aria-expanded", "true")
    expect(page.locator(".touch-names [aria-current]")).to_be_in_viewport()
    page.touchscreen.tap(20, 400)  # beside them: closes, opens no talk
    expect(grip).to_have_attribute("aria-expanded", "false")
    assert page.evaluate("typeof fill") == "function", "a talk was opened"
    grip.press("Enter")
    expect(grip).to_have_attribute("aria-expanded", "true")
    page.keyboard.press("Escape")
    expect(grip).to_have_attribute("aria-expanded", "false")
    grip.press("Enter")
    names.nth(120).tap()
    expect(page.locator(".stuck h2")).to_have_text("Gruppe 121")
    grip.press("Enter")
    page.locator(".touch-top").tap()
    page.wait_for_function("scrollY === 0")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    # As wide as the names need, and at the edge where the thumb scrolls.
    panel = page.locator(".touch-panel")
    grip.press("Enter")
    page.wait_for_function("() => !document.querySelector('.touch-panel').getAnimations().length")
    rect = panel.bounding_box()
    assert rect["x"] + rect["width"] == MOBILE["width"] and rect["width"] < 200, rect
    page.keyboard.press("Escape")
    expect(panel).to_be_hidden()
    page.evaluate("scrollTo(0, 5000)")

    def swipe(x: float) -> None:
        before = page.evaluate("scrollY")
        finger("Start", x, 700)
        for step in range(1, 8):
            finger("Move", x, 700 - step * 20)
        finger("End")
        page.wait_for_function("before => scrollY > before", arg=before)

    right = MOBILE["width"] - 84
    for x, place in ((100, 0), (195, 0), (300, right), (195, right), (100, 0)):
        swipe(x)
        assert grip.bounding_box()["x"] == place, x
    finger("Start", 300, 700)  # sideways
    for step in range(1, 8):
        finger("Move", 300 - step * 15, 700)
    finger("End")
    assert grip.bounding_box()["x"] == 0
    # Caught beside the glass it runs along the edge too; only further in the names stand still.
    edge = 78
    place = "() => document.querySelector('.touch-names').firstElementChild.style.translate"
    drag(400)
    before = page.evaluate(place)
    finger("Move", edge + 4, 500)
    page.wait_for_function(
        "before => document.querySelector('.touch-names').firstElementChild.style.translate !== before",
        arg=before,
    )
    page.wait_for_timeout(100)
    before = page.evaluate(place)
    finger("Move", edge + 30, 505)
    finger("Move", edge + 32, 530)
    page.wait_for_timeout(100)
    assert page.evaluate(place) == before
    group = aimed.inner_text()
    finger("End")
    expect(page.locator(".stuck h2")).to_have_text(group)
    expect(panel).to_be_hidden()
    page.evaluate("() => setupRail(document.querySelector('[data-results]'))")  # as after a search
    assert grip.bounding_box()["x"] == 0
    edge = 18
    drag(400)
    finger("Move", edge + 60, 401)
    finger("Move", edge + 90, 402)
    group = aimed.inner_text()
    finger("End")
    expect(page.locator(".stuck h2")).to_have_text(group)
    drag(300)
    before = page.evaluate("scrollY")
    finger("Move", MOBILE["width"] - 10, 300)
    expect(aimed).to_have_count(0)
    finger("End")
    expect(panel).to_be_hidden()
    assert page.evaluate("scrollY") == before
    # At the start of the list the grip leaves the way to the top free.
    grip.press("Enter")
    names.first.tap()
    grip.press("Enter")
    page.locator(".touch-top").tap()
    page.wait_for_function("() => scrollY === 0")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    context.close()


def talk_sections(page) -> None:
    """A talk on the phone: the slide shrinks into the bar and grows back, the sections are one tap away."""
    bar, flyer = page.locator("[data-talknav]"), page.locator(".flyer")
    links = bar.locator("a:not(.to-slide)")
    page.evaluate("scrollTo(0, 0)")
    expect(flyer).to_have_css("opacity", "0")
    stage = page.locator("[data-stage]").bounding_box()
    widths = []
    ways = [0, 20, 60, 100, 140, 180, 400]
    for way in ways + ways[::-1]:  # the same places on the way back
        page.evaluate("y => scrollTo(0, y)", stage["y"] + way)
        page.wait_for_timeout(100)
        rect = flyer.bounding_box()
        widths.append(round(rect["width"]))
        if 0 < way < 180:  # it ends where the controls begin
            controls = page.locator(".theater .pager").bounding_box()
            assert 0 <= controls["y"] - rect["y"] - rect["height"] <= 5, (way, rect, controls)
    assert widths == widths[::-1] and widths[:7] == sorted(widths[:7], reverse=True), widths
    assert widths[0] >= MOBILE["width"] - 2 and widths[6] < 60, widths
    # Tied to the scroll position by the browser, not moved by the script.
    timelines = (
        "() => document.querySelector('.flyer').getAnimations().map((way) => way.timeline.constructor.name)"
    )
    assert page.evaluate(timelines) == ["ScrollTimeline"] * 2
    page.evaluate("scrollTo(0, 400)")
    for index in range(links.count()):
        link = links.nth(index)
        target = page.locator(link.get_attribute("href"))
        link.click()
        expect(target).to_be_in_viewport()
        assert target.bounding_box()["y"] >= 52
        box = link.bounding_box()
        assert box["width"] >= 44 and box["height"] >= 44, box
        expect(link).to_have_attribute("aria-current", "location")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    bar.locator(".to-slide").click()
    page.wait_for_function("() => scrollY === 0")
    expect(flyer).to_have_css("opacity", "0")
    # The thumbnail follows the paging.
    page.locator("[data-next]").click()
    page.evaluate("scrollTo(0, 400)")
    page.wait_for_function(
        """() => {
            const box = document.querySelector(".flyer").getBoundingClientRect();
            const seen = [...document.querySelectorAll(".flyer img")].filter((img) => {
                const { left, right } = img.getBoundingClientRect();
                return left < box.right - 1 && right > box.left + 1;
            });
            const player = document.querySelector("[data-player]");
            const rest = document.querySelector(".rest").getAttribute("src");
            const src = player.slides[player.position()].src;
            return seen.length === 1 && seen[0].getAttribute("src") === src && rest === src;
        }"""
    )
    # Nothing lies over it: without the picture the bar looks different there.
    spot = {"x": 12, "y": 11, "width": 50, "height": 28}
    with_slide = page.screenshot(clip=spot)
    page.evaluate(
        "document.querySelectorAll('.flyer, .rest').forEach((part) => { part.style.visibility = 'hidden'; })"
    )
    assert page.screenshot(clip=spot) != with_slide, "the small slide is covered"
    page.evaluate(
        "document.querySelectorAll('.flyer, .rest').forEach((part) => { part.style.visibility = ''; })"
    )
    page.evaluate("scrollTo(0, 0)")
    page.locator("[data-prev]").click()


def license_picker(run: Run, page) -> None:
    """The four sides of the frame, by mouse, keyboard and finger width. Leaves the preset."""
    shown, posted = page.locator("[data-spoken]"), page.locator("#license")
    expect(posted).to_be_hidden()

    def expect_license(name: str, key: str, note: str = "") -> None:
        expect(shown).to_have_text(name)
        expect(page.locator("[data-written]")).to_have_text(name)
        expect(posted).to_have_value(key)
        expect(page.locator("[data-license-name]")).to_have_text(name)
        expect(page.locator("[data-note]")).to_have_text(re.compile(note) if note else "")

    expect_license("CC BY-SA 4.0", "by-sa-4.0")
    for size in (DESKTOP, MOBILE):
        page.set_viewport_size(size)
        page.locator(".frame-side.top .frame-knob").click()
        expect_license("CC BY-NC-SA 4.0", "by-nc-sa-4.0")
        page.locator(".frame-side.right .frame-knob").click()
        expect_license("CC BY-NC-ND 4.0", "by-nc-nd-4.0", "Gleiche Lizenz")
        page.locator(".frame-side.bottom .frame-knob").click()
        expect_license("CC0 1.0", "cc0-1.0", "Name nennen")
        page.locator(".frame-legend.left").click()
        expect_license("CC BY-SA 4.0", "by-sa-4.0", "Name nennen")
    # On a phone every quarter of the slide switches.
    slide = page.locator(".frame-slide").bounding_box()
    page.mouse.click(slide["x"] + slide["width"] * 0.7, slide["y"] + slide["height"] * 0.7)
    expect_license("CC BY-ND 4.0", "by-nd-4.0", "Gleiche Lizenz")
    page.set_viewport_size(DESKTOP)
    page.locator("#license-sa").focus()
    page.keyboard.press("Space")
    page.locator("[name=license_variant][value='lal-1.3']").check()
    expect_license("Lizenz Freie Kunst 1.3", "lal-1.3")
    page.locator("[name=license_variant][value='by-sa-4.0']").check()
    expect_license("CC BY-SA 4.0", "by-sa-4.0")
    # Neither knobs nor legends nor the name may touch each other.
    for width in (1440, 1024, 768, 641, 640, 390, 320):
        page.set_viewport_size({"width": width, "height": 900})
        page.wait_for_timeout(350)
        touching = page.evaluate(
            """() => {
              const parts = [...document.querySelectorAll(".frame-knob, .frame-legend, [data-written]")];
              const boxes = parts.map((part) => part.getBoundingClientRect());
              const meet = (a, b) => Math.min(a.right, b.right) - Math.max(a.left, b.left) > 1
                && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 1;
              return boxes.flatMap((a, i) => boxes.slice(i + 1).filter((b) => meet(a, b))).length;
            }"""
        )
        assert not touching, f"parts of the license frame overlap at {width} px"
    page.set_viewport_size(DESKTOP)
    if run.shots:
        page.locator(".frame").screenshot(path=run.shots / "lizenz.png")


def phone_menu(run: Run, page) -> None:
    """On phones, own talks and upload sit in the menu that grows out of the picture."""
    page.set_viewport_size(MOBILE)
    expect(page.locator(".split")).to_be_hidden()
    brand, search, account = (page.locator(part).bounding_box() for part in (".brand", ".search", ".account"))
    left = search["x"] - brand["x"] - brand["width"]
    right = account["x"] - search["x"] - search["width"]
    assert brand["width"] > 100 and abs(left - right) < 1, f"phone header: {brand}, {left} vs {right}"
    # In use, the search takes the place of the logo, which leaves the screen.
    page.locator("#q").focus()
    expect(page.locator(".brand")).not_to_be_in_viewport()
    page.wait_for_timeout(500)  # let the slide finish before measuring
    grown = page.locator(".search").bounding_box()
    assert grown["x"] < brand["x"] + 1, f"search did not grow: {grown}"
    assert abs(grown["x"] + grown["width"] - search["x"] - search["width"]) < 1, "right edge moved"
    page.locator("#q").blur()
    expect(page.locator(".brand")).to_be_in_viewport(ratio=1)
    page.locator(".usermenu summary").click()
    menu = page.locator(".usermenu .menu")
    expect(menu.get_by_role("link", name="Meine Vorträge")).to_be_visible()
    expect(menu.get_by_role("link", name="Neuer Vortrag")).to_be_visible()
    if run.shots:
        page.screenshot(path=run.shots / "kontomenue-mobil.png")
    assert page.evaluate("document.documentElement.scrollWidth") <= MOBILE["width"]
    page.mouse.click(20, MOBILE["height"] - 20)  # the dimmed page closes the menu
    expect(menu).to_be_hidden()
    page.set_viewport_size(DESKTOP)
    expect(page.locator(".split")).to_be_visible()


def talk_video(run: Run, page, slide_url: str, state: Path) -> None:
    """A video of the whole talk: preview on top, started on demand, still there after paging."""
    link = "https://video.example/w/oyuXhUk1XjLrWwdfAegR5p"
    page.route(
        "https://video.example/**",
        lambda route: route.fulfill(body="<p>player</p>", content_type="text/html"),
    )
    page.goto(slide_url)
    page.get_by_text("Material vorschlagen").click()
    page.locator("#link").fill(link)
    page.locator("#scope").select_option("talk")
    page.get_by_role("button", name="Verlinken").click()
    # The made-up platform does not answer the worker: put its answer where the worker keeps it.
    key = state / "videos" / hashlib.sha256(link.encode()).hexdigest()
    for _ in range(100):
        if key.with_suffix(".json").is_file():
            break
        time.sleep(0.2)
    key.with_suffix(".png").write_bytes(
        base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGNgYGD4DwABBAEAX+XDGwAAAABJRU5ErkJggg=="
        )
    )
    key.with_suffix(".json").write_text(
        json.dumps({"title": "Aufzeichnung", "picture": key.name + ".png", "at": time.time()})
    )
    page.goto(slide_url)
    expect(page.locator(".side > *").first).to_have_id("material")
    run.shot(page, "video", full=True)
    run.narrow_ok(page, "video")
    expect(page.locator("iframe")).to_have_count(0)
    page.locator(".videos a.screen").click()
    frame = page.locator(".videos iframe")
    expect(frame).to_have_attribute("src", re.compile("/videos/embed/"))
    frame.evaluate("frame => (frame.started = true)")
    page.locator("[data-player] [data-next]").click()
    page.wait_for_url("**/s/18/**")
    expect(page.locator(".side")).not_to_have_attribute("inert", "")
    assert frame.evaluate("frame => frame.started"), "paging restarted the video"
    expect(page.locator("#material")).to_have_count(1)
    expect(page.locator("#text")).to_have_count(1)
    # Slide 18 has no links of its own: the line below follows the video directly.
    button = page.locator(".videos button").bounding_box()
    line = page.locator("#material details").bounding_box()
    assert line["y"] - button["y"] - button["height"] >= 12, "button touches the line"
    page.locator(".videos").get_by_role("button", name="Entfernen").click()
    expect(page.locator(".videos")).to_have_count(0)


def story(run: Run, browser, fedi: FakeFediverse, servers: dict, add_demo, make_admin, state: Path):
    lea, sam, jo = (servers[name] for name in ("lea", "sam", "jo"))
    lea_page, sam_page, jo_page = (run.new_page(browser) for _ in range(3))

    # Lea uploads the demo deck through the web form.
    page = lea_page
    page.goto(ORIGIN)
    expect(page.get_by_role("link", name="Hochladen")).to_have_count(0)
    page.get_by_role("link", name="Anmelden").click()
    run.shot(page, "anmelden")
    connect(page, lea.handle("lea"))
    page.wait_for_url(f"{ORIGIN}/")
    page.get_by_role("banner").get_by_role("link", name="Neuen Vortrag hochladen").click()
    page.wait_for_url("**/hochladen/")
    run.narrow_ok(page, "upload")
    run.shot(page, "hochladen")
    # A click anywhere in the drop area opens the file picker: corners, texts and middle.
    box = page.locator("[data-drop]").bounding_box()
    spots = [(8, 8), (box["width"] - 8, 8), (8, box["height"] - 8), (box["width"] / 2, box["height"] - 8)]
    for x, y in spots:
        with page.expect_file_chooser(timeout=3000):
            page.locator("[data-drop]").click(position={"x": x, "y": y})
    for text in (".drop strong", ".drop-or", ".drop-meta"):
        with page.expect_file_chooser(timeout=3000):
            page.locator(text).click()
    run.narrow_ok(page, "upload")
    # On a phone there is nothing to drag: one button replaces the headline.
    page.set_viewport_size({"width": 390, "height": 844})
    expect(page.locator(".drop strong")).to_be_hidden()
    with page.expect_file_chooser(timeout=3000):
        page.locator(".drop-pick").click()
    page.set_viewport_size(DESKTOP)
    expect(page.locator(".drop-pick")).to_be_hidden()
    # Several files at once are refused; a single dropped one starts the transfer.
    drop_files(page, [b"x", b"x"])
    expect(page.get_by_role("alert")).to_have_text("Bitte nur eine Datei ablegen.")
    # The status is answered by hand, so that the processing view stays long enough to look at.
    page.route(
        "**/status/", lambda route: route.fulfill(json={"state": "processing", "done": 1, "total": 20})
    )
    drop_files(page, [DECK.read_bytes()])
    page.wait_for_url("**/entwurf/**")
    if page.locator(".making").count():
        expect(page.locator(".pile-view img")).to_be_visible(timeout=120000)
        expect(page.locator(".making [data-done]")).to_have_text("1")
        run.shot(page, "verarbeitung")
        run.narrow_ok(page, "processing")
    page.unroute("**/status/")
    page.reload()
    expect(page.locator("#alt-20")).to_be_attached(timeout=180000)
    expect(page.locator("#title")).to_have_value("Licht über dem Hackspace")
    expect(page.locator("#language")).to_have_value("de")
    page.locator("#subtitle").fill("Was ein Jahr Basteln am Dach über Lampen, Nachbarn und den Himmel lehrt")
    expect(page.locator("#alt-17")).to_be_hidden()  # optional, so folded away
    page.locator(".proof details", has=page.locator("#alt-17")).locator("summary").click()
    page.locator("#alt-17").fill("Ein grüner Polarlichtbogen über den Dächern")
    # Pick the date level by level and stop at the month.
    page.locator("#date-trigger").click()
    page.locator(".pk-typed").fill("Dezember 2025")
    page.locator(".pk-typed").press("Enter")
    expect(page.locator("#date-trigger")).to_contain_text("Dezember 2025")
    event = "Kolloquium der Bibliotheks-, Buch- und Mediengeschichte in Wolfenbüttel"
    page.locator("#event").fill(event)
    page.locator("#event").press("Enter")
    page.locator("#tags-search").fill(", ".join(f"Schlagwort {n}" for n in range(1, 17)))
    license_picker(run, page)
    run.shot(page, "vorschau")
    run.narrow_ok(page, "draft")
    draft_url = page.url
    stranger = sam_page.request.get(draft_url)
    assert "Nur für dich" not in stranger.text(), "draft visible to strangers"
    page.get_by_label(
        "Ich darf diese Inhalte veröffentlichen, und zwar unter dieser Lizenz: CC BY-SA 4.0"
    ).check()
    page.get_by_role("button", name="Veröffentlichen").click()
    page.wait_for_url("**/p/**")
    talk_url = page.url
    slide17 = f"{talk_url}v/1/s/17/"
    picture = page.locator(".stage img").first
    expect(picture).to_have_attribute("src", re.compile(r"image\.svg$"))
    expect(picture).to_have_js_property("complete", True)
    assert picture.evaluate("(img) => img.naturalWidth") > 0, "the vector graphic does not load"

    # Paging stays on the page: address, counter and reading text follow the slide.
    page.evaluate("window.samepage = true")
    page.keyboard.press("ArrowRight")
    expect(page).to_have_url(f"{talk_url}v/1/s/2/")
    expect(page.locator("#permalink")).to_have_value(re.compile(r"/s/2/$"))
    expect(page.locator("[data-folio]")).to_have_text("2")
    page.locator("[data-scrub]").fill("17")
    expect(page).to_have_url(slide17)
    page.locator("[data-prev]").click()
    expect(page).to_have_url(f"{talk_url}v/1/s/16/")
    assert page.evaluate("window.samepage"), "paging reloaded the page"
    # Controls are above the fold, at desktop size and on a phone either way round.
    page.reload()  # without the one-time message about the picture post above the stage
    for size in (DESKTOP, MOBILE, {"width": 844, "height": 390}, {"width": 1024, "height": 900}):
        page.set_viewport_size(size)
        page.evaluate("window.scrollTo(0, 0)")
        for part in ("[data-stage]", "[data-prev]", "[data-next]", "[data-full]"):
            box = page.locator(part).bounding_box()
            assert box["x"] >= 0 and box["x"] + box["width"] <= size["width"] + 0.5, (part, size, box)
            assert box["y"] + box["height"] <= size["height"], (part, size, box)
        expect(page.locator("[data-folio]")).to_have_text("16")
        if run.shots:
            page.screenshot(path=run.shots / f"buehne-{size['width']}x{size['height']}.png")
    # Sharing opens at the stage, inside the window, and keeps the slide.
    share, sheet = page.locator("[data-sharing] summary"), page.locator("[data-sharing] .sheet")
    code, symbol = sheet.locator(".qr img"), sheet.locator("[data-unfold]")
    large = page.locator("#qr-panel")
    sizes = (DESKTOP, {"width": 1024, "height": 900}, {"width": 768, "height": 1024}, MOBILE)
    for size in (*sizes, {"width": 320, "height": 640}, {"width": 844, "height": 390}):
        page.set_viewport_size(size)
        page.evaluate("window.scrollTo(0, 0)")
        share.click()
        expect(code).to_be_hidden()
        symbol.click()
        expect(code).to_have_js_property("complete", True)
        page.wait_for_function(
            "() => document.getAnimations().every((way) => way.timeline !== document.timeline)"
        )
        box = sheet.bounding_box()
        assert box["x"] >= 0 and box["x"] + box["width"] <= size["width"] + 0.5, (size, box)
        assert box["y"] >= 0 and box["y"] + box["height"] <= size["height"] + 0.5, (size, box)
        assert sheet.evaluate("el => el.scrollWidth <= el.clientWidth"), size
        # One left edge: heading, link field and code.
        edges = [sheet.locator(part).bounding_box()["x"] for part in ("h2", ".share-box")]
        assert max(edges) - min(edges) < 1, (size, edges)
        if run.shots:
            page.screenshot(path=run.shots / f"teilen-{size['width']}x{size['height']}.png")
        page.keyboard.press("ArrowRight")
        expect(page.locator("[data-folio]")).to_have_text("16")
        page.keyboard.press("Escape")
        expect(sheet).to_be_hidden()
    page.set_viewport_size(DESKTOP)
    # In full screen too; the large code closes first, then the panel.
    page.locator("[data-full]").click()
    expect(page.locator(".theater.full")).to_be_visible()
    expect(page.locator(".pager")).to_be_hidden()
    page.mouse.move(690, DESKTOP["height"] - 20)
    share.click()
    expect(sheet.locator("input")).to_have_value(re.compile(r"/s/16/$"))
    sheet.locator("h2").click()
    expect(sheet).to_be_visible()
    symbol.click()
    sheet.locator(".qr").click()
    expect(large.locator("img")).to_be_visible()
    if run.shots:
        page.screenshot(path=run.shots / "teilen-qr-gross.png")
    page.keyboard.press("ArrowRight")
    expect(page.locator("[data-folio]")).to_have_text("16")
    page.mouse.click(20, 20)  # anywhere, also beside the code
    expect(large).to_be_hidden()
    expect(sheet).to_be_visible()
    if run.shots:
        page.screenshot(path=run.shots / "teilen-vollbild.png")
    page.mouse.click(100, 100)  # beside the panel: closes it, without paging
    expect(sheet).to_be_hidden()
    expect(page.locator("[data-folio]")).to_have_text("16")
    page.locator("[data-full]").click(force=True)
    expect(page.locator(".theater.full")).to_have_count(0)
    # Paging renews the panel.
    page.keyboard.press("ArrowRight")
    expect(sheet.locator("input")).to_have_value(re.compile(r"/s/17/$"))
    page.keyboard.press("ArrowLeft")
    expect(sheet.locator("input")).to_have_value(re.compile(r"/s/16/$"))
    page.locator("[data-full]").click()
    expect(page.locator(".theater.full")).to_be_visible()
    # Presenting is undisturbed: no controls when paging by key or moving the mouse above.
    pager = page.locator(".pager")
    expect(pager).to_be_hidden()
    page.keyboard.press("End")
    expect(page.locator("[data-folio]")).to_have_text("20")
    page.mouse.move(700, 300)
    expect(pager).to_be_hidden()
    page.mouse.move(700, DESKTOP["height"] - 20)
    expect(pager).to_be_visible()
    page.keyboard.press("ArrowLeft")
    expect(pager).to_be_hidden()
    page.mouse.move(710, DESKTOP["height"] - 20)
    page.locator("[data-full]").click()
    expect(page.locator(".theater.full")).to_have_count(0)
    # The window-covering fallback of the iPhone fills a phone screen exactly.
    page.set_viewport_size(MOBILE)
    page.evaluate("document.querySelector('[data-player]').requestFullscreen = undefined")
    page.locator("[data-full]").click()
    assert page.locator(".theater.full").bounding_box() == {"x": 0, "y": 0} | MOBILE
    page.keyboard.press("Escape")
    expect(page.locator(".theater.full")).to_have_count(0)
    talk_sections(page)
    page.set_viewport_size(DESKTOP)
    expect(page.locator("[data-talknav]")).to_be_hidden()

    # Announce and post slide 17 as a picture; each asks for its own right first.
    page.goto(f"{talk_url}verwalten/")
    page.get_by_role("button", name="Öffentlich ankündigen").click()
    page.wait_for_url("**/verwalten/")
    page.get_by_role("button", name="Öffentlich ankündigen").click()
    page.wait_for_url(talk_url)
    page.goto(slide17)
    expect(page.locator("[data-sharing]").get_by_text("Folie zur Diskussion posten")).to_have_count(0)
    if run.shots:
        page.locator(".side [data-share]").screenshot(path=run.shots / "teilen-karte.png")
    page.get_by_role("link", name="Folie zur Diskussion posten").click()
    page.wait_for_url("**/als-bild/")
    preview = page.url
    page.get_by_role("button", name="Jetzt posten").click()  # asks for the right to post images
    page.wait_for_url(preview)
    run.shot(page, "bildbeitrag", full=True)
    run.narrow_ok(page, "image post preview")
    page.get_by_role("button", name="Jetzt posten").click()
    page.wait_for_url(slide17)
    expect(page.get_by_role("link", name="Bildbeitrag öffnen")).to_be_visible()

    # Sam asks under the picture, without an account at FediStage.
    open_conversation(sam_page, slide17)
    send_reply(sam_page, "War das wirklich mit bloßem Auge sichtbar?")
    connect(sam_page, sam.handle("sam"))
    sam_page.wait_for_url("**/s/17/**")
    expect(sam_page.locator("#reply-text")).to_contain_text("bloßem Auge")
    sam_page.get_by_role("button", name="Öffentlich senden").click()
    question = sam_page.locator("#gespraech li.post", has_text="bloßem Auge")
    expect(question).to_be_visible(timeout=15000)
    # One conversation per talk: another slide shows the same thread.
    open_conversation(sam_page, f"{talk_url}v/1/s/1/")
    expect(sam_page.locator("#gespraech li.post", has_text="bloßem Auge")).to_be_visible()

    # Lea answers in the player, Sam follows up.
    open_conversation(page, slide17)
    page.locator("#gespraech li.post", has_text="bloßem Auge").locator("a.answer").click()
    expect(page.locator("#reply-text")).to_contain_text("@sam@")
    send_reply(page, "Ja, aber viel blasser. Schau mal ab 12:43.")
    # Lea so far only proved her identity: she grants the right, then sends herself.
    expect(page.locator("#reply-text")).to_contain_text("viel blasser")
    page.get_by_role("button", name="Öffentlich senden").click()
    expect(page.locator("#gespraech li.post", has_text="viel blasser")).to_be_visible(timeout=15000)
    open_conversation(sam_page, slide17)
    sam_page.locator("#gespraech li.post", has_text="viel blasser").locator("a.answer").click()
    send_reply(sam_page, "Jetzt sehe ich den Unterschied.")
    expect(sam_page.locator("#gespraech li.post", has_text="Unterschied")).to_be_visible(timeout=15000)

    # Jo likes the talk in the player and likes Sam's question on Jo's own server.
    jo_page.goto(slide17)
    jo_page.get_by_role("button", name="Gefällt mir").click()
    connect(jo_page, jo.handle("jo"))
    jo_page.wait_for_url("**/s/17/**")
    jo_page.get_by_role("button", name="Gefällt mir").click()
    jo_page.wait_for_url("**/s/17/**")
    question_uri = next(u for u, post in fedi.posts.items() if "bloßem Auge" in post.content)
    jo.like("jo", question_uri)

    # Jo offers a link; Lea accepts it.
    jo_page.get_by_text("Material vorschlagen").click()
    jo_page.locator("#link").fill("https://video.example/w/abc?start=12m43s")
    jo_page.get_by_role("button", name="Vorschlag senden").click()
    expect(jo_page.get_by_text("nur für die Vortragenden sichtbar")).to_be_visible()
    page.goto(f"{ORIGIN}/meine/")
    run.shot(page, "meine")
    phone_menu(run, page)
    page.get_by_role("button", name="Verlinken").click()

    time.sleep(1)
    open_conversation(page, slide17)
    liked = page.locator("#gespraech li.post", has_text="bloßem Auge")
    expect(liked).to_contain_text("♥ 1", timeout=15000)  # counted at the comment's own server
    expect(page.locator("#gespraech .counts")).to_contain_text("1 Likes")
    expect(page.locator("#gespraech .counts")).to_contain_text("3 Kommentare")
    run.shot(page, "player", full=True)
    run.narrow_ok(page, "player")

    # The overview shows the same numbers on the card; they arrive after the page.
    page.goto(f"{ORIGIN}/")
    expect(page.locator(".grid > .talk .stats").first).to_contain_text("3 Kommentare", timeout=15000)
    pile = page.locator(".grid > .talk .pile").first.bounding_box()
    arrow = page.locator(".grid > .talk .pile svg").first.bounding_box()
    assert abs(arrow["x"] + arrow["width"] / 2 - (pile["x"] + pile["width"] / 2)) < 1.5, "arrow not centred"
    run.shot(page, "zahlen")
    talk_video(run, page, slide17, state)
    page.goto(f"{ORIGIN}/")
    slides = page.locator(".grid > .talk .pile > span:first-child").first.bounding_box()
    numbers = page.locator(".grid > .talk .stats").first.bounding_box()
    assert abs(slides["x"] - pile["x"] - 16) < 1.5, "slide count not flush left"
    assert abs(pile["x"] + pile["width"] - 16 - numbers["x"] - numbers["width"]) < 1.5, (
        "numbers not flush right"
    )
    # Open: every icon of the foot is upside down (ADR 0016).
    foot = page.locator(".grid > .talk .pile").first
    foot.click()
    expect(page.locator(".drawer")).to_be_visible()
    icons = foot.locator("svg")
    assert icons.count() > 1, "no statistic icons to check"
    for index in range(icons.count()):
        expect(icons.nth(index)).to_have_css("transform", re.compile(r"^matrix\(-1, .*, -1, 0, 0\)$"))
    page.keyboard.press("Escape")
    expect(page.locator(".drawer")).to_have_count(0)
    run.narrow_ok(page, "stats")

    # Hashtags: Lea takes a suggestion for the talk and gives the event one.
    page.goto(f"{talk_url}verwalten/")
    page.get_by_role("button", name="#LichtHackspace", exact=True).click()
    page.locator("button[name=details]").click()
    expect(page.locator("#hashtag")).to_have_value("#LichtHackspace".lstrip("#"))
    page.goto(talk_url)
    page.locator(".event-link").click()
    page.get_by_role("link", name="Bearbeiten").click()
    page.locator("#hashtag").fill("#Kolloquium25")
    run.shot(page, "veranstaltung-bearbeiten", full=True)
    run.narrow_ok(page, "event form")
    page.get_by_role("button", name="Speichern").click()
    expect(page.get_by_text("#Kolloquium25")).to_be_visible()
    run.shot(page, "veranstaltung")
    run.narrow_ok(page, "event")
    page.goto(f"{ORIGIN}/?gruppe=veranstaltung")
    expect(page.locator(".group .hashtag")).to_have_text("#Kolloquium25")
    run.shot(page, "gruppen-hashtag")
    run.narrow_ok(page, "event groups")
    # A post under the hashtag appears below the talk, until Lea hides it.
    sam.post("sam", "Gesehen und für gut befunden #LichtHackspace")
    open_conversation(page, slide17)
    below = page.locator("#gespraech .collected")
    expect(below).to_contain_text("für gut befunden", timeout=15000)
    run.shot(page, "hashtag", full=True)
    run.narrow_ok(page, "hashtag posts")
    below.get_by_role("button", name="Beitrag ausblenden").click()
    open_conversation(page, slide17)
    expect(page.locator("#gespraech .collected")).to_contain_text("Noch keine Beiträge", timeout=15000)

    # An administrator finds all events in one place.
    make_admin(f"lea@{lea.base.split('//')[1]}")
    page.goto(f"{ORIGIN}/verwaltung/")
    page.get_by_role("navigation", name="Bereiche der Verwaltung").get_by_role(
        "link", name="Veranstaltungen"
    ).click()
    run.shot(page, "verwaltung-veranstaltungen", full=True)
    run.narrow_ok(page, "event administration")
    # Start and end use the date picker; the end follows the start.
    events_url = page.url
    page.get_by_role("link", name="Bearbeiten").first.click()
    start, end = page.locator("#start-trigger"), page.locator("#end-trigger")

    def enter(field: str, date: str):
        page.locator(f"#{field}-trigger").click()
        page.locator(f"#{field}-dialog .pk-typed").fill(date)
        page.locator(f"#{field}-dialog .pk-typed").press("Enter")

    for field in ("start", "end"):
        if (clear := page.locator(f"#{field}-trigger ~ .pk-clear")).is_visible():
            clear.click()
    enter("start", "25.3.2025")
    expect(end).to_contain_text("25. März 2025")
    enter("end", "28.3.2025")
    enter("start", "26.3.2025")
    expect(end).to_contain_text("28. März 2025")
    assert page.locator("#start").input_value() == "2025-03-26"
    assert start.bounding_box()["y"] == end.bounding_box()["y"], "start and end in one row"
    end.click()
    run.shot(page, "veranstaltung-termin", full=True)
    page.keyboard.press("Escape")
    run.narrow_ok(page, "event form")
    page.get_by_role("button", name="Speichern").click()
    expect(page.get_by_text("Veranstaltung gespeichert.")).to_be_visible()
    page.goto(events_url)
    page.get_by_role("link", name="Zusammenlegen oder löschen …").click()
    expect(page.get_by_role("heading", name="Löschen")).to_be_visible()
    run.shot(page, "verwaltung-veranstaltung", full=True)
    run.narrow_ok(page, "event administration detail")
    make_admin(f"lea@{lea.base.split('//')[1]}", "--remove")

    # A correction: the search moves to slide 18, the old quote stays.
    page.goto(f"{talk_url}verwalten/")
    run.shot(page, "verwalten", full=True)
    run.narrow_ok(page, "manage")
    # A description added after publication, without a new version.
    slide = page.locator("#bildbeschreibungen li").nth(1)
    slide.get_by_text("Text der Folie prüfen").click()
    expect(slide.locator(".reading")).to_be_visible()
    slide.get_by_text("Bildbeschreibung (optional)").click()
    page.locator("#alt-2").fill("Nachgetragene Bildbeschreibung")
    page.locator("#bildbeschreibungen img").first.evaluate("image => image.decode()")
    run.shot(page, "verwalten-bilder")
    run.narrow_ok(page, "image descriptions")
    page.locator("#bildbeschreibungen").get_by_role("button", name="Speichern").click()
    expect(page.get_by_text("Bildbeschreibungen gespeichert.")).to_be_visible()
    expect(page.locator("#alt-2")).to_have_value("Nachgetragene Bildbeschreibung")
    page.get_by_text("Neue Fassung hochladen").click()
    page.locator("#file").set_input_files(DECK_V2)
    expect(page.locator("#alt-21")).to_be_attached(timeout=180000)
    page.get_by_label("Ich darf diese Inhalte veröffentlichen").check()
    page.get_by_role("button", name="Veröffentlichen").click()
    page.wait_for_url("**/p/**")
    page.goto(ORIGIN)
    switch = page.get_by_role("navigation", name="Vorträge gruppieren")
    place = switch.bounding_box()
    page.goto(f"{ORIGIN}/?q=Polarlicht")
    assert switch.bounding_box() == place, "the grouping switch moves when searching"
    # Talks first; the cover is the best slide. Then the single slides, still grouped.
    expect(page.locator(".grid > .talk")).to_have_count(1)
    page.get_by_role("link", name="Folien", exact=True).click()
    expect(page.locator(".hits > .group")).to_have_count(1)
    assert "ansicht=folien" in page.url, page.url
    expect(page.locator("a[href*='/v/2/s/18/']").first).to_be_visible()
    assert page.locator("a[href*='/v/1/']").count() == 0
    run.shot(page, "suche")
    page.goto(ORIGIN)
    expect(page.locator(".talk time")).to_have_text("Dezember 2025")
    run.narrow_ok(page, "overview")
    run.shot(page, "start")
    page.goto(f"{ORIGIN}/u/{lea.handle('lea')}/")
    run.shot(page, "profil")
    page.goto(slide17)
    expect(page.get_by_text("Du siehst eine ältere Fassung.")).to_be_visible()
    card = page.locator("meta[property='og:image']").get_attribute("content")
    assert card.endswith("/v/1/s/17/card.png") and page.request.get(card).ok

    # Filters: a second talk by someone else, then every change shows at once.
    add_demo()
    page.goto(slide17)
    page.locator(".filter-toggle").click()
    page.wait_for_url("**/?filter=1")
    expect(page.locator(".grid > .talk")).to_have_count(2)
    page.locator("[data-pile]").first.click()
    expect(page.locator(".drawer")).to_be_visible()
    page.evaluate("window.samepage = true")
    page.get_by_label("Bis Jahr").select_option("2025")
    expect(page.locator(".grid > .talk")).to_have_count(1)
    expect(page.locator("[data-filter-count]")).to_have_text("1")
    expect(page.locator("[data-filter-status]")).to_have_text("1 Vortrag gefunden")
    page.locator("[data-pile]").click()  # the slide pile works in the new results
    expect(page.locator(".drawer")).to_be_visible()
    page.keyboard.press("Escape")
    expect(page.locator(".drawer")).to_have_count(0)
    run.shot(page, "filter")
    run.narrow_ok(page, "filters")
    page.get_by_label("Schlagwort").select_option("Schlagwort 3")
    place = page.locator(".brand").bounding_box()
    page.locator("#q").press_sequentially("Polarlicht")
    expect(page.locator("[data-results] h1")).to_contain_text("Polarlicht")
    page.locator(".segments").get_by_role("link", name="Folien", exact=True).click()
    expect(page.locator(".hits > .hit").first).to_be_visible()
    run.narrow_ok(page, "slide hits")
    # Back from the narrow windows, the wide logo can take a moment.
    page.wait_for_function(
        "width => document.querySelector('.brand').getBoundingClientRect().width === width",
        arg=place["width"],
    )
    assert page.locator(".brand").bounding_box() == place, "header jumps while typing"
    shared = page.url
    assert "bis=2025" in shared and "q=Polarlicht" in shared, shared
    sam_page.goto(shared)
    expect(sam_page.get_by_label("Schlagwort")).to_have_value("Schlagwort 3")
    expect(sam_page.locator(".hits > .hit")).to_have_count(page.locator(".hits > .hit").count())
    page.get_by_role("link", name="Suche aufheben").click()
    expect(page.locator("#q")).to_have_value("")
    expect(page.locator(".grid > .talk")).to_have_count(1)
    assert "q=" not in page.url and "bis=2025" in page.url, page.url
    page.get_by_label("Person").select_option("demo@example.invalid")
    page.get_by_text("Kein Vortrag passt zu diesen Filtern.").wait_for()
    page.locator("[data-results] [data-filter-reset]").click()
    expect(page.locator(".grid > .talk")).to_have_count(2)

    # Grouping: years at first, then by person, without a reload.
    expect(page.locator(".segments [aria-current]")).to_have_text("Jahre")
    page.locator(".segments").get_by_role("link", name="Personen").click()
    expect(page.locator(".segments [aria-current]")).to_have_text("Personen")
    expect(page.locator(".grid > .group h2").first).to_contain_text("@")
    assert not page.locator(".segments :focus").count(), "a click leaves a focus ring"
    # The keyboard keeps its place in the switch.
    for name in ("Jahre", "Personen"):
        page.locator(".segments").get_by_role("link", name=name).press("Enter")
        expect(page.locator(".segments :focus")).to_have_text(name)
    expect(page.locator(".grid > .group")).to_have_count(2)
    assert "gruppe=person" in page.url, page.url
    assert page.evaluate("window.samepage"), "the page was reloaded"
    page.locator("[data-pile]").first.click()
    expect(page.locator(".drawer")).to_be_visible()
    page.keyboard.press("Escape")
    expect(page.locator(".drawer")).to_have_count(0)
    run.shot(page, "gruppen")
    run.narrow_ok(page, "groups")
    # The tab unrolls the selection window; a capsule jumps to its strip.
    tab, window = page.locator("[data-lasche]"), page.locator("#auswahl")
    tab.click()
    expect(window).to_be_visible()
    expect(window.locator(".capsule")).to_have_count(2)
    # The picture keeps the same room above, below and before it, in the narrowest column too.
    gaps = window.locator(".capsule").first.evaluate("""capsule => {
        capsule.closest("ul").style.gridTemplateColumns = "300px";
        const numbers = capsule.querySelector(".nums");
        numbers.children[0].children[1].textContent = "999";
        numbers.lastElementChild.textContent = "99 Vorträge";
        const out = capsule.getBoundingClientRect();
        const face = capsule.querySelector(".face").getBoundingClientRect();
        const gaps = [face.top - out.top, out.bottom - face.bottom, face.left - out.left];
        capsule.closest("ul").style.gridTemplateColumns = "";
        return gaps;
    }""")
    assert gaps == [7, 7, 7], gaps
    jump = window.locator(".capsule").last
    target = jump.get_attribute("href")
    jump.click()
    expect(page.locator(f"{target}.group.landed")).to_be_in_viewport()
    run.shot(page, "auswahl")
    run.narrow_ok(page, "selection window")
    # The tab travels with the mark, as one element: compare their sides halfway.
    years = page.locator(".segments").get_by_role("link", name="Jahre")
    page.evaluate("""() => {
        window.grown = 0;
        document.addEventListener("transitionrun", event => {
            if (event.target.matches("[data-lasche]") && event.propertyName === "height") window.grown++;
        });
    }""")
    apart = years.evaluate("""async choice => {
        // The window was just resized: the tab finds its place in the next frame.
        for (let i = 0; i < 2; i++) await new Promise(requestAnimationFrame);
        const tab = document.querySelector("[data-lasche]");
        const start = tab.getBoundingClientRect().left;
        const old = choice.parentElement.querySelector("[aria-current]");
        const before = start - old.getBoundingClientRect().left;
        choice.click();
        const runs = document.getAnimations().filter(run => run.effect.getTiming().duration === 280);
        for (const run of runs) { run.pause(); run.currentTime = 60; }
        const mark = getComputedStyle(choice, "::before");
        const left = choice.getBoundingClientRect().left + 1 + parseFloat(mark.left);
        const box = tab.getBoundingClientRect();
        const apart = [start - box.left, before, box.left - left, box.right - left - parseFloat(mark.width)];
        for (const run of runs) run.play();
        return apart;
    }""")
    assert apart[0] > 5 and max(map(abs, apart[1:])) < 4, apart
    expect(page.locator(".segments [aria-current]")).to_have_text("Jahre")
    expect(window).to_be_visible()  # stays open across a grouping switch
    expect(window.locator(".capsule .face")).to_have_count(0)
    page.wait_for_timeout(100)
    assert page.evaluate("window.grown") == 0, "the open tab grows anew after a switch"
    page.locator(".segments").get_by_role("link", name="Jahre").click()  # the chosen grouping closes it
    expect(window).to_be_hidden()
    tab.click()
    expect(window).to_be_visible()
    tab.click()
    expect(window).to_be_hidden()
    tab.click()
    page.keyboard.press("Escape")
    expect(window).to_be_hidden()
    page.locator(".segments").get_by_role("link", name="Personen").click()
    expect(page.locator(".segments [aria-current]")).to_have_text("Personen")
    # A long list has a map in the margin: the current group, a jump and the way back up.
    rail = page.locator("[data-rail]")
    expect(rail).to_be_hidden()  # not yet four windows long
    page.set_viewport_size({"width": 1440, "height": 240})
    links = rail.locator(".rail-group")
    expect(links).to_have_count(2)
    expect(rail.locator(".rail-cell")).to_have_count(page.locator(".grid > .talk").count())
    expect(links.first).to_have_attribute("aria-current", "location")
    target = links.last.get_attribute("href")
    # The strip of the group being read stays at the top, and a jump back up still moves there.
    stuck = page.locator(".stuck")
    expect(stuck).to_be_hidden()
    page.locator(".grid > .group").last.evaluate(
        "head => window.scrollTo(0, head.getBoundingClientRect().top + window.scrollY + 40)"
    )
    expect(stuck).to_be_visible()
    expect(stuck.locator("h2")).to_have_text(page.locator(".grid > .group h2").last.inner_text())
    links.first.evaluate("link => link.click()")
    page.wait_for_function(
        "Math.round(document.querySelector('.grid > .group').getBoundingClientRect().top) === 8"
    )
    expect(stuck.locator("h2")).to_have_text(page.locator(".grid > .group h2").first.inner_text())
    page.evaluate(
        "window.scrollTo(0, 0); history.replaceState(null, '', location.pathname + location.search)"
    )
    rail.hover()
    expect(links.last.locator(".rail-name")).to_be_visible()
    links.last.click()
    expect(page.locator(f"{target}.group")).to_be_in_viewport()
    page.go_back()
    page.wait_for_function("window.scrollY === 0 && !location.hash")
    links.last.click()
    rail.locator(".rail-top").click()
    page.wait_for_function("window.scrollY === 0")
    links.first.focus()
    page.keyboard.press("ArrowDown")
    expect(links.last).to_be_focused()
    expect(links.last.locator(".rail-name")).to_be_visible()
    page.keyboard.press("Escape")
    expect(links.last.locator(".rail-name")).to_be_hidden()
    page.set_viewport_size({"width": 800, "height": 240})
    expect(rail).to_be_hidden()  # narrow windows have none yet
    page.set_viewport_size(DESKTOP)
    long_lists(page)
    touch_rail(browser, page.url.split("?")[0].split("#")[0])
    assert page.evaluate("window.samepage"), "the page was reloaded"
    # A filter adds to the grouping.
    page.get_by_label("Bis Jahr").select_option("2025")
    expect(page.locator(".grid > .group")).to_have_count(1)
    expect(page.locator(".segments [aria-current]")).to_have_text("Personen")
    assert "bis=2025" in page.url and "gruppe=person" in page.url, page.url
    page.locator(".filter-toggle").click()
    expect(page.get_by_label("Bis Jahr")).to_be_hidden()
    assert page.evaluate("window.samepage"), "the page was reloaded"
    context = browser.new_context(java_script_enabled=False, locale="de-DE")
    plain = context.new_page()
    plain.goto(f"{ORIGIN}/?filter=1")
    plain.get_by_label("Bis Jahr").select_option("2025")
    plain.get_by_role("button", name="Anwenden").click()
    expect(plain.locator(".grid > .talk")).to_have_count(1)
    context.close()

    # Withdrawal closes every public address.
    page.goto(f"{talk_url}verwalten/")
    page.get_by_text("Vortrag zurückziehen …").click()
    page.get_by_label("Ja, diesen Vortrag zurückziehen.").check()
    page.get_by_role("button", name="Zurückziehen", exact=True).click()
    for url in (talk_url, slide17, card):
        assert sam_page.request.get(url).status == 410, url

    # A Keynote file is an approximation: the preview says so and takes a PDF for the same talk.
    page.goto(f"{ORIGIN}/hochladen/")
    page.locator("#file").set_input_files(KEYNOTE)
    expect(page.locator("#alt-2")).to_be_attached(timeout=180000)
    expect(page.locator("#alt-3")).to_have_count(0)  # skipped slide
    page.get_by_text("Stattdessen ein PDF hochladen").click()
    run.shot(page, "keynote")
    run.narrow_ok(page, "keynote draft")
    keynote_draft = page.url
    page.locator("#file").set_input_files(DECK)
    expect(page.locator("#alt-20")).to_be_attached(timeout=180000)
    assert page.url != keynote_draft

    # Deletion: the withdrawn talk is still in "Meine Vorträge" and goes for good.
    page.goto(f"{ORIGIN}/meine/")
    page.locator(".hit", has_text="Zurückgezogen").get_by_role("link", name="Löschen …").click()
    run.shot(page, "loeschen")
    run.narrow_ok(page, "delete")
    page.get_by_label("Ja, diesen Vortrag endgültig löschen.").check()
    page.get_by_role("button", name="Endgültig löschen").click()
    page.wait_for_url("**/meine/")
    expect(page.get_by_text("Zurückgezogen", exact=True)).to_have_count(0)
    assert sam_page.request.get(talk_url).status == 404

    # Without JavaScript: an ordinary file field and a button.
    context = browser.new_context(java_script_enabled=False, locale="de-DE")
    context.add_cookies(page.context.cookies())
    plain = context.new_page()
    plain.goto(f"{ORIGIN}/hochladen/")
    plain.locator("#file").set_input_files(DECK)
    plain.get_by_role("button", name="Private Vorschau erstellen").click()
    plain.wait_for_url("**/entwurf/**")
    for _attempt in range(180):
        if plain.locator("#year").count():
            break
        time.sleep(1)
        plain.reload()
    expect(plain.get_by_label("Jahr")).to_be_visible()
    expect(plain.locator("#event")).to_be_visible()
    context.close()


def account_panel(run: Run, page, acct: str) -> None:
    """The panel of an account: by mouse, keyboard and, on a phone, as a sheet."""
    link, panel = page.locator(f"main a[data-person='@{acct}']").first, page.locator("#person")
    address = page.url
    page.mouse.move(2, 2)
    link.hover()
    expect(panel).to_be_visible()
    expect(panel).to_contain_text(f"@{acct}")
    expect(panel.get_by_role("link", name="Im Fediverse öffnen")).to_be_visible()
    box = panel.bounding_box()
    assert box["x"] >= 0 and box["x"] + box["width"] <= page.viewport_size["width"], box
    panel.hover()  # on the way there it must not close
    page.wait_for_timeout(400)
    expect(panel).to_be_visible()
    run.shot(page, "konto")
    page.mouse.move(2, 2)
    expect(panel).to_be_hidden()
    link.click()
    page.mouse.move(2, 2)
    page.wait_for_timeout(400)
    expect(panel).to_be_visible()  # kept open
    link.click()
    expect(panel).to_be_hidden()
    page.mouse.move(2, 2)
    link.focus()
    page.keyboard.press("Enter")
    expect(panel.get_by_role("link", name="Im Fediverse öffnen")).to_be_focused()
    page.keyboard.press("Escape")
    expect(panel).to_be_hidden()
    expect(link).to_be_focused()

    for size in ({"width": 390, "height": 844}, {"width": 320, "height": 640}, {"width": 740, "height": 360}):
        page.set_viewport_size(size)
        link.click()
        menu = panel.locator(".menu")
        expect(menu).to_be_visible()
        box = menu.bounding_box()
        assert abs(box["x"] + box["width"] - size["width"]) < 1, (size, box)
        assert abs(box["y"] + box["height"] - size["height"]) < 1, (size, box)
        assert menu.evaluate("el => el.scrollWidth <= el.clientWidth"), size
        if run.shots:  # not run.shot: it changes the size, which closes the panel
            page.screenshot(path=run.shots / f"konto-{size['width']}.png")
        page.mouse.click(5, 5)  # the dimmed page closes it and takes the tap
        expect(panel).to_be_hidden()
        assert page.url == address
    run.back_to_desktop(page)
    link.click()
    panel.get_by_role("link", name="Alle Vorträge von").click()
    page.wait_for_url(f"**/u/{acct}/")


def co_speakers(run: Run, browser, lea, sam, state: Path) -> None:
    """Lea gives a talk with Sam, who links an account, and Kim, who has none."""
    page = run.new_page(browser)
    page.goto(f"{ORIGIN}/login/?next=/hochladen/")
    connect(page, lea.handle("lea"))
    page.wait_for_url("**/hochladen/")
    page.locator("#file").set_input_files(DECK)
    expect(page.locator("#alt-20")).to_be_attached(timeout=180000)
    page.locator("#title").fill("Gemeinsam unter dem Polarlicht")
    for name in ("Sam", "Kim"):
        page.locator("#speaker-name").fill(name)
        page.get_by_role("button", name="Hinzufügen").click()
        expect(page.get_by_label(f"Persönlicher Link für {name}")).to_be_visible()
    expect(page.locator("#title")).to_have_value("Gemeinsam unter dem Polarlicht")
    page.locator("#title").press("Enter")  # saves, and presses no button of the list
    expect(page.get_by_text("Antwort offen")).to_have_count(2)
    run.shot(page, "mitvortragende", full=True)
    run.narrow_ok(page, "co-speakers in the draft")
    links = {
        name: page.get_by_label(f"Persönlicher Link für {name}").input_value() for name in ("Sam", "Kim")
    }

    def publish():
        page.get_by_label("Ich darf diese Inhalte veröffentlichen").check()
        page.get_by_role("button", name="Veröffentlichen").click()

    publish()
    expect(page.get_by_text("Es fehlt die Zustimmung von: Sam, Kim")).to_be_in_viewport()

    kim = run.new_page(browser)
    kim.goto(links["Kim"])
    expect(kim.locator(".sheets img")).to_have_count(20)
    kim.wait_for_function("document.querySelector('.sheets img').naturalWidth > 0")
    run.shot(kim, "einladung")
    run.narrow_ok(kim, "invitation")
    kim.locator(".sheets .foot").nth(1).click()
    expect(kim.locator(".sheets .reading").nth(1)).to_be_visible()
    kim.locator(".preview").scroll_into_view_if_needed()
    run.shot(kim, "einladung-folien", full=True)
    tops = [button.bounding_box()["y"] for button in kim.locator(".answers .btn").all()]
    assert len(tops) == 3 and abs(tops[0] - 2 * tops[1] + tops[2]) < 1, f"answers unevenly spaced: {tops}"
    kim.get_by_role("button", name="Ja, nur mit Namen").click()
    expect(kim.get_by_text("Du hast zugestimmt.")).to_be_visible()

    guest = run.new_page(browser)
    guest.goto(links["Sam"])
    guest.get_by_role("link", name="Ja, mit Fediverse-Konto").click()
    connect(guest, sam.handle("sam"))
    expect(guest.get_by_text("Jetzt fehlt noch deine Antwort.")).to_be_visible()
    run.shot(guest, "einladung-angemeldet", full=True)
    guest.get_by_role("button", name="Ja, mit diesem Konto").click()
    expect(guest.get_by_text(f"Verknüpft mit @{sam.handle('sam')}.")).to_be_visible()
    run.narrow_ok(guest, "linked invitation")

    page.reload()
    expect(page.get_by_text("Hat zugestimmt")).to_have_count(2)
    publish()
    page.wait_for_url("**/p/**")
    expect(page.locator(".byline-talk")).to_contain_text("Kim")
    run.shot(page, "vortrag-gemeinsam")
    run.narrow_ok(page, "talk with co-speakers")
    page.goto(f"{ORIGIN}/u/{sam.handle('sam')}/")
    expect(page.locator(".grid > .talk")).to_have_count(1)
    run.shot(page, "profil-gemeinsam")
    run.narrow_ok(page, "profile of a co-speaker")
    page.locator(".pile").click()
    expect(page.locator(".drawer")).to_be_visible()
    page.locator("main a[data-person]").first.click()
    page.keyboard.press("Escape")
    expect(page.locator("#person")).to_be_hidden()
    expect(page.locator(".drawer")).to_be_visible()  # Escape closed the panel only
    page.keyboard.press("Escape")
    expect(page.locator(".drawer")).to_have_count(0)
    account_panel(run, page, sam.handle("sam"))
    # Names as the worker finds them; one is long.
    people = {
        lea.handle("lea"): "Lea Lichtenberg-Sternenfels von der Hackspace-Initiative",
        sam.handle("sam"): "Sam Beispiel",
    }
    collected = state / "interactions.json"
    data = json.loads(collected.read_text()) if collected.exists() else {"talks": {}, "people": {}}
    for acct, name in people.items():
        data["people"][acct] = {"avatar": "", "name": name, "url": "", "at": time.time()}
    collected.write_text(json.dumps(data))
    page.goto(f"{ORIGIN}/?gruppe=person")
    for name in people.values():
        expect(page.locator(".group:not(.stuck) .known", has_text=name)).to_be_visible()
    page.locator("[data-lasche]").click()
    expect(page.locator(".capsule").first).to_be_visible()
    heights = {round(each.bounding_box()["height"]) for each in page.locator(".capsule").all()}
    assert len(heights) == 1, f"capsules differ in height: {heights}"
    run.shot(page, "personen", full=True)
    run.narrow_ok(page, "groups by person")

    guest.reload()
    guest.get_by_role("button", name="Meinen Namen entfernen").click()
    expect(guest.get_by_text("Du bist nicht einverstanden.")).to_be_visible()
    page.goto(f"{ORIGIN}/meine/")
    expect(page.get_by_text("Sam ist nicht einverstanden")).to_be_visible()
    for each in (page, kim, guest):
        each.context.close()


def profile_code(run: Run, browser, robin) -> None:
    """Robin's service has no OAuth for us: a code in the profile proves the account."""
    page = run.new_page(browser)
    page.goto(f"{ORIGIN}/login/?next=/hochladen/")
    robin.software, robin.authorize_as = "mastodon", None  # declined: the page offers the code
    connect(page, robin.handle("robin"))
    expect(page.get_by_role("button", name="Mit Code bestätigen")).to_be_visible()
    run.shot(page, "anmelden-code-angebot", full=True)
    robin.software = "peertube"
    connect(page, robin.handle("robin"))
    page.wait_for_url("**/login/code/")
    for width in (320, 390, 768, 1024, 1440):
        page.set_viewport_size({"width": width, "height": 900})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
        run.shot(page, f"profil-code-{width}", full=True)
    page.set_viewport_size(DESKTOP)
    page.get_by_role("button", name="Prüfen").click()
    expect(page.get_by_text("Der Code steht noch nicht in deinem Profil.")).to_be_visible()
    robin.profiles["robin"] = {"summary": f"Videos. {page.get_by_label('Dein Code').input_value()}"}
    page.get_by_role("button", name="Prüfen").click()
    page.wait_for_url("**/hochladen/")
    expect(page.locator("[data-drop]")).to_be_visible()
    page.context.close()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--screenshots", type=Path)
    args = parser.parse_args()
    # A second run would talk to the server of the first one, and both would fail with odd errors.
    try:
        socket.create_server(("localhost", 8765)).close()
    except OSError:
        sys.exit("Port 8765 is in use. Is another smoke run active? Run one at a time.")
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as temp, FakeFediverse() as fedi:
        servers = {name: fedi.add_server([name]) for name in ("lea", "sam", "jo", "robin")}
        servers["robin"].software = "peertube"
        env = os.environ | {
            "APP_ENV": "test",
            "DEBUG": "0",
            "STATE_DIR": f"{temp}/state",
            "ACTION_TOKEN_DIR": f"{temp}/tokens",
            "PUBLIC_ORIGIN": ORIGIN,
            "FEDI_ALLOW_LOOPBACK": "1",
            "COMMENT_COUNT_CACHE_SECONDS": "0",
            "HASHTAG_CACHE_SECONDS": "0",
        }
        manage = [sys.executable, str(ROOT / "manage.py")]
        for command in (["migrate", "-v0"], ["collectstatic", "--noinput", "-v0"]):
            subprocess.run([*manage, *command], env=env, cwd=ROOT, check=True)
        log = open(f"{temp}/server.log", "w+")
        gunicorn = [sys.executable, "-m", "gunicorn", "config.wsgi", "-b", "localhost:8765", "-w", "2"]
        processes = [
            subprocess.Popen(cmd, env=env, cwd=ROOT, stdout=log, stderr=log)
            for cmd in (gunicorn, [*manage, "run_imports"])
        ]
        try:
            for _ in range(100):
                try:
                    urllib.request.urlopen(f"{ORIGIN}/health/", timeout=1)
                    break
                except OSError:
                    time.sleep(0.2)
            run = Run(args.screenshots)
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(executable_path=CHROMIUM)
                try:
                    demo = lambda: subprocess.run([*manage, "demo"], env=env, cwd=ROOT, check=True)  # noqa: E731

                    def admin(*args):
                        subprocess.run([*manage, "set_admin", *args], env=env, cwd=ROOT, check=True)

                    profile_code(run, browser, servers["robin"])
                    story(run, browser, fedi, servers, demo, admin, Path(env["STATE_DIR"]))
                    co_speakers(run, browser, servers["lea"], servers["sam"], Path(env["STATE_DIR"]))
                finally:
                    browser.close()
            assert not run.errors, run.errors
        except BaseException:
            log.seek(0)
            print(log.read()[-6000:], file=sys.stderr)
            raise
        finally:
            for process in processes:
                process.terminate()
                process.wait(timeout=10)
    print("Smoke run passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

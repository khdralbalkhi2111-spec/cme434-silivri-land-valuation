"""Take a screenshot of every tab of the running Streamlit app for the report.

    streamlit run app/streamlit_app.py          (in another terminal)
    python tools/app_screenshots.py [url]

Needs `pip install playwright` and an installed Google Chrome (no browser download).
Writes report/figures/fig_app_<n>_<tab>.png at 1440 px width.
"""
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "report" / "figures"
URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8501"
TABS = ["Value map", "Fair-price check", "Search", "Filter", "Scenarios", "Price index",
        "Upload", "Download", "About"]


def settle(page, ms=2500):
    page.wait_for_timeout(500)
    try:
        page.get_by_text("Running...").wait_for(state="hidden", timeout=60000)
    except Exception:
        pass
    page.wait_for_timeout(ms)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1000}, device_scale_factor=1)
        page.goto(URL, wait_until="networkidle")
        page.get_by_role("tab", name=re.compile("Value map")).wait_for(timeout=120000)
        settle(page, 4000)
        for i, name in enumerate(TABS, 1):
            tab = page.get_by_role("tab", name=re.compile(re.escape(name)))
            tab.click()
            settle(page, 3500)
            if name == "Value map":
                # click a point on the map (Silivri centre) so the valuation panel is filled
                frame = page.locator("iframe").first
                box = frame.bounding_box()
                if box:
                    page.mouse.click(box["x"] + box["width"] * 0.62, box["y"] + box["height"] * 0.70)
                    settle(page, 4000)
            # Streamlit scrolls inside its main block, so grow the window to the content height
            h = page.evaluate("""() => Math.max(...Array.from(document.querySelectorAll(
                '[data-testid=stMainBlockContainer]')).map(e => e.getBoundingClientRect().top
                + e.scrollHeight))""")
            page.set_viewport_size({"width": 1440, "height": int(min(max(h + 60, 1000), 4000))})
            settle(page, 2500)
            slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
            f = OUT / f"fig_app_{i}_{slug}.png"
            page.screenshot(path=str(f))
            page.set_viewport_size({"width": 1440, "height": 1000})
            print("saved", f.name)
        browser.close()


if __name__ == "__main__":
    main()

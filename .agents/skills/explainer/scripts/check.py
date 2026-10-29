# /// script
# requires-python = ">=3.10"
# dependencies = ["playwright"]
# ///
import argparse
import asyncio
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

from playwright.async_api import Error as PlaywrightError, async_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from page import diagram_orphans, find_root

PLACEHOLDER = Path(__file__).resolve().parents[2] / 'interactive-diagram' / 'scripts' / 'placeholder.py'
BROWSERS = ('brave', 'chromium', 'chromium-browser', 'google-chrome', 'google-chrome-stable', 'microsoft-edge')
INSTALLS = (r'BraveSoftware\Brave-Browser\Application\brave.exe', r'Google\Chrome\Application\chrome.exe',
            r'Microsoft\Edge\Application\msedge.exe')
MAC_APPS = ('Brave Browser', 'Google Chrome', 'Microsoft Edge', 'Chromium')
TIMEOUT = 60  # seconds of real time to wait for <html data-ex-check>
BUDGET = 20_000  # ms of page (virtual) time, as the former --virtual-time-budget
READ = "document.documentElement && document.documentElement.getAttribute('data-ex-check')"
# Playwright's headless-only switches change layout (scrollbars, hover media queries); plain headless has neither
HEADLESS_EXTRAS = ['--hide-scrollbars',
                   '--blink-settings=primaryHoverType=2,availableHoverTypes=2,primaryPointerType=4,availablePointerTypes=4']


def find_browser():
    found = [shutil.which(b) for b in BROWSERS]
    roots = [os.environ.get(v) for v in ('ProgramFiles', 'ProgramFiles(x86)', 'LocalAppData')]
    found += [str(Path(r) / p) for p in INSTALLS for r in roots if r]
    found += [f'/Applications/{a}.app/Contents/MacOS/{a}' for a in MAC_APPS]
    return next((p for p in found if p and Path(p).is_file()), None)


def placeholders(base, links):
    if not links:
        return []
    if not PLACEHOLDER.is_file():
        print(f'  提示：找不到 {PLACEHOLDER}，無法辨認佔位圖')
        return []
    out = subprocess.run([sys.executable, str(PLACEHOLDER), 'detect', *(str(base / unquote(h)) for h in links)],
                         capture_output=True, text=True).stdout.splitlines()
    return [h for h in links if str(base / unquote(h)) in out]


async def report(context, gate, path):
    """the page's ?check report, or None when it never appears.
    Virtual time pauses while fetches (fonts, CDN) are pending, so the report sees the page fully loaded."""
    async with gate:
        tab = await context.new_page()
        cdp = await context.new_cdp_session(tab)
        expired = asyncio.Event()
        cdp.on('Emulation.virtualTimeBudgetExpired', lambda _: expired.set())
        loop = asyncio.get_running_loop()
        try:
            await tab.goto(path.as_uri() + '?check', wait_until='commit', timeout=TIMEOUT * 1000)
            await cdp.send('Emulation.setVirtualTimePolicy', {'policy': 'pauseIfNetworkFetchesPending', 'budget': BUDGET})
            deadline = loop.time() + TIMEOUT
            while loop.time() < deadline:
                done = expired.is_set()
                try:
                    r = await tab.evaluate(READ)
                except PlaywrightError:  # page still navigating
                    r = None
                if r is not None:
                    return json.loads(r)
                if done:
                    return None
                await asyncio.sleep(0.1)
            return None
        except PlaywrightError:
            return None
        finally:
            await tab.close()


def show(page, path, r):
    """print one page's result; True when it has problems"""
    if r is None:
        print(f'{page}: no report (page did not finish; is ../_explainer/ synced?)')
        return True
    links = r.get('links', [])
    missing = [h for h in links if not (path.parent / unquote(h)).exists()]
    lines = [f'  錯誤：{x}' for x in r.get('errors', [])] + [f'  渲染：{x}' for x in r.get('warnings', [])] + \
            [f'  連結：{h} 指向的檔案不存在' for h in missing] + [f'  圖：{x}' for x in r.get('figure', [])]
    print(f'{page}: ' + ('OK' if not lines else f'{len(lines)} 項'))
    print('\n'.join(lines)) if lines else None
    todo = placeholders(path.parent, [h for h in links if h.endswith('.html') and (path.parent / unquote(h)).is_file()])
    for h in todo:
        print(f'  待補：{h} 還是佔位圖')
    return bool(lines)


async def run(exe, pages, jobs):
    bad = False
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path=exe, args=['--disable-gpu'], ignore_default_args=HEADLESS_EXTRAS)
        try:
            context = await browser.new_context(no_viewport=True)
            gate = asyncio.Semaphore(jobs)
            paths = [Path(p).resolve() for p in pages]
            tasks = [asyncio.create_task(report(context, gate, p)) for p in paths]
            for page, path, task in zip(pages, paths, tasks):
                bad = show(page, path, await task) or bad
        finally:
            await browser.close()
    return bad


def main():
    ap = argparse.ArgumentParser(description='explainer 頁面的渲染檢查：見 DESIGN.md「自我檢查」與 references/page/writing.md「工具」')
    ap.add_argument('page', nargs='+', help='頁面 .html')
    ap.add_argument('-j', '--jobs', type=int, default=4, help='同時檢查的頁數 (預設 4)')
    args = ap.parse_args()
    exe = find_browser()
    if not exe:
        sys.exit('check.py: no Chromium-based browser found')
    bad = asyncio.run(run(exe, args.page, max(1, args.jobs)))
    roots = {r for r in (find_root(Path(p).resolve().parent) for p in args.page) if r}
    for root in sorted(roots):
        orphans = diagram_orphans(root)
        if orphans:
            print(f'{root}: _diagram 有 {len(orphans)} 個沒有頁面引用的圖 (警告，不算錯誤；確定沒用就刪掉)')
            print('\n'.join(f'  孤兒：{o}' for o in orphans))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()

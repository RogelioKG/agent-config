#!/usr/bin/env python3
import argparse
import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))
from page import diagram_orphans, find_root

PLACEHOLDER = Path(__file__).resolve().parents[2] / 'interactive-diagram' / 'scripts' / 'placeholder.py'
BROWSERS = ('brave', 'chromium', 'chromium-browser', 'google-chrome', 'google-chrome-stable', 'microsoft-edge')


def placeholders(base, links):
    if not links:
        return []
    if not PLACEHOLDER.is_file():
        print(f'  提示：找不到 {PLACEHOLDER}，無法辨認佔位圖')
        return []
    out = subprocess.run([sys.executable, str(PLACEHOLDER), 'detect', *(str(base / unquote(h)) for h in links)],
                         capture_output=True, text=True).stdout.splitlines()
    return [h for h in links if str(base / unquote(h)) in out]


def main():
    ap = argparse.ArgumentParser(description='explainer 頁面的渲染檢查：見 DESIGN.md「自我檢查」與 references/page/writing.md「工具」')
    ap.add_argument('page', nargs='+', help='頁面 .html')
    args = ap.parse_args()
    exe = next((p for p in map(shutil.which, BROWSERS) if p), None)
    if not exe:
        sys.exit('check.py: no Chromium-based browser found')
    bad = False
    for page in args.page:
        path = Path(page).resolve()
        dom = subprocess.run([exe, '--headless=new', '--disable-gpu', '--virtual-time-budget=20000', '--dump-dom', path.as_uri() + '?check'],
                             capture_output=True, text=True, timeout=120).stdout
        m = re.search(r'data-ex-check="([^"]*)"', dom)
        if not m:
            print(f'{page}: no report (page did not finish; is ../_explainer/ synced?)')
            bad = True
            continue
        r = json.loads(html.unescape(m.group(1)))
        missing = [h for h in r.get('links', []) if not (path.parent / unquote(h)).exists()]
        lines = [f'  錯誤：{x}' for x in r.get('errors', [])] + [f'  渲染：{x}' for x in r.get('warnings', [])] + \
                [f'  連結：{h} 指向的檔案不存在' for h in missing] + [f'  圖：{x}' for x in r.get('figure', [])]
        print(f'{page}: ' + ('OK' if not lines else f'{len(lines)} 項'))
        print('\n'.join(lines)) if lines else None
        todo = placeholders(path.parent, [h for h in r.get('links', []) if h.endswith('.html') and (path.parent / unquote(h)).is_file()])
        for h in todo:
            print(f'  待補：{h} 還是佔位圖')
        bad = bad or bool(lines)
    roots = {r for r in (find_root(Path(p).resolve().parent) for p in args.page) if r}
    for root in sorted(roots):
        orphans = diagram_orphans(root)
        if orphans:
            print(f'{root}: _diagram 有 {len(orphans)} 個沒有頁面引用的圖 (警告，不算錯誤；確定沒用就刪掉)')
            print('\n'.join(f'  孤兒：{o}' for o in orphans))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()

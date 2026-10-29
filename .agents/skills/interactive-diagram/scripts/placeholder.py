#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
import argparse
import json
import re
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
SKELETON = SKILL / 'assets' / 'skeleton.html'
HUES = tuple(json.loads((SKILL.parent / 'design-principles/assets/tokens.json').read_text(encoding='utf-8'))['hues'])
FILES = ('index.html', 'style.css', 'script.js')
MARK = re.compile(r'<meta\s+name="interactive-diagram"\s+content="skeleton"')
BLOCK = re.compile(r'window\.DIAGRAM = \{\n.*?\n\};', re.S)
HEX = re.compile(r'#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})')


def is_placeholder(path):
    path = Path(path)
    if path.is_dir():
        path = path / 'index.html'
    return path.is_file() and bool(MARK.search(path.read_text(encoding='utf-8', errors='ignore')))


def concept(text):
    name, sep, color = text.rpartition('=')
    name, color = name.strip(), color.strip()
    if not sep or not name:
        raise argparse.ArgumentTypeError(f'{text!r}：要寫成 名稱=顏色')
    if color in HUES:
        return [name, color]
    pair = [c.strip() for c in color.split('/')]
    if len(pair) == 2 and all(HEX.fullmatch(c) for c in pair):
        return [name, *pair]
    raise argparse.ArgumentTypeError(f'{text!r}：顏色要是 {"、".join(HUES)} 之一，或 暗色值/亮色值')


def js(value):
    return json.dumps(value, ensure_ascii=False).replace('</', '<\\/')


def new(args):
    if len(args.concept) > 4:
        sys.exit('placeholder.py: 概念最多 4 個')
    folder = Path(args.folder)
    index = folder / 'index.html'
    if folder.exists():
        if not folder.is_dir():
            sys.exit(f'placeholder.py: {folder} 不是資料夾')
        others = sorted(p.name for p in folder.iterdir() if p.name != 'index.html')
        if others or (index.exists() and not is_placeholder(index)):
            sys.exit(f'placeholder.py: {folder} 已有正式的圖或其他檔案，不覆寫')
    block = '\n'.join(['window.DIAGRAM = {', f'  title: {js(args.title)},', f'  takeaway: {js(args.takeaway)},',
                       f'  concepts: {js(args.concept)},', '};'])
    text = BLOCK.sub(lambda _: block, SKELETON.read_text(encoding='utf-8'), count=1)
    folder.mkdir(parents=True, exist_ok=True)
    index.write_text(text, encoding='utf-8')
    print(index)


def detect(args):
    for p in args.path:
        if is_placeholder(p):
            print(p)


def main():
    ap = argparse.ArgumentParser(description='佔位圖：見 references/embed.md「佔位圖」')
    sub = ap.add_subparsers(dest='cmd', required=True)
    n = sub.add_parser('new', help='在圖的資料夾建立佔位圖 index.html')
    n.add_argument('folder', help='圖的資料夾')
    n.add_argument('--title', required=True, help='圖名')
    n.add_argument('--takeaway', required=True, help='那一句結論')
    n.add_argument('--concept', action='append', default=[], type=concept, metavar='名稱=顏色',
                   help='每個概念一個，依序最多 4 個；顏色是色調名 (blue) 或 暗色值/亮色值')
    n.set_defaults(run=new)
    d = sub.add_parser('detect', help='印出其中還是佔位圖的路徑')
    d.add_argument('path', nargs='+', help='圖的 index.html 或資料夾')
    d.set_defaults(run=detect)
    args = ap.parse_args()
    args.run(args)


if __name__ == '__main__':
    main()

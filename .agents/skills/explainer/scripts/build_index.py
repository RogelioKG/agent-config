#!/usr/bin/env python3
import argparse
from html import escape
import json
import re
import shutil
from pathlib import Path
from urllib.parse import quote

ASSETS = Path(__file__).resolve().parent.parent / 'assets'
DEFAULT_TITLE = 'All Topics'
PLACEHOLDER = '<script type="application/json" id="ex-index">[]</script>'


def site_of(root):
    # <root>/explainer.json -> settings the shell reads as window.EX_SITE
    f = root / 'explainer.json'
    if not f.exists():
        return {}
    conf = json.loads(f.read_text(encoding='utf-8'))
    site = {}
    title = str(conf.get('title') or '').strip()
    if title:
        site['title'] = title
    repo = str(conf.get('repo') or '').strip().rstrip('/').removesuffix('.git')
    if not repo:
        return site
    if not re.match(r'https://github\.com/[^/]+/[^/]+$', repo):
        raise SystemExit(f'{f}: repo must look like https://github.com/<owner>/<repo>')
    branch = str(conf.get('branch') or 'main').strip('/')
    path = str(conf.get('path') or '').strip('/')
    prefix = '/'.join(quote(p) for p in (branch, path) if p)
    site['edit'] = f'{repo}/edit/{prefix}/'
    return site


def config_of(html):
    i = html.find('explainer({')
    return html[i:] if i >= 0 else ''


def title_of(cfg):
    m = re.search(r"title:\s*'((?:[^'\\]|\\.)*)'", cfg)
    return m.group(1) if m else None


def summary_of(html):
    m = re.search(r'<script type="text/markdown" id="ex-content">(.*?)</script>', html, re.S)
    if not m:
        return ''
    for block in re.split(r'\n\s*\n', m.group(1)):
        block = block.strip()
        if block and not re.match(r'(#|:::|<|```|[-*+] |\d+\. |\|)', block):
            text = re.sub(r'\[\[([^\]|]+)(?:\|([^\]]+))?\]\]', lambda x: x.group(2) or x.group(1), block)
            text = re.sub(r'<[^>]+>|[`*_]', '', text)
            text = re.sub(r'\s+', ' ', text).strip()
            return text if len(text) <= 140 else text[:139] + '…'
    return ''


def tree_of(folder):
    f = folder / '_tree.js'
    if not f.exists():
        return []
    text = f.read_text(encoding='utf-8').strip()
    text = re.sub(r'^window\.EX_TREE\s*=\s*', '', text).rstrip(';').strip()
    nodes = json.loads(text)
    for n in nodes:
        h = n.get('href')
        n['href'] = f'{folder.name}/{h}' if h and (folder / h).exists() else None
    return nodes


def main():
    ap = argparse.ArgumentParser(description='同步共用外殼與 <根目錄>/explainer.json 的設定到 <根目錄>/_explainer/，並重產 <根目錄>/index.html：見 DESIGN.md「Index」')
    ap.add_argument('root', help='explainer 根目錄')
    root = Path(ap.parse_args().root).resolve()
    shell = root / '_explainer'
    shell.mkdir(exist_ok=True)
    for name in ('explainer.js', 'explainer.css'):
        shutil.copyfile(ASSETS / name, shell / name)
    site = site_of(root)
    (shell / 'site.js').write_text(f'window.EX_SITE = {json.dumps(site, ensure_ascii=False)};\n', encoding='utf-8')

    topics = []
    for folder in sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith(('_', '.'))):
        pages = [p for p in folder.glob('*.html') if 'explainer({' in p.read_text(encoding='utf-8', errors='ignore')]
        if not pages:
            continue
        main_page = folder / f'{folder.name}.html'
        if main_page not in pages:
            main_page = sorted(pages)[0]
        html = main_page.read_text(encoding='utf-8')
        uses = set()
        for p in pages:
            uses.update(re.findall(r"href:\s*'\.\./([^/']+)/", config_of(p.read_text(encoding='utf-8'))))
        uses.discard(folder.name)
        topics.append({
            'folder': folder.name,
            'title': title_of(config_of(html)) or folder.name,
            'href': f'{folder.name}/{main_page.name}',
            'summary': summary_of(html),
            'nodes': tree_of(folder),
            'pages': len(pages),
            'uses': sorted(uses),
            'mtime': max(p.stat().st_mtime for p in pages),
        })
    names = {t['folder'] for t in topics}
    for t in topics:
        t['uses'] = [u for u in t['uses'] if u in names]
        t['usedBy'] = sorted(o['folder'] for o in topics if t['folder'] in o['uses'])
    topics.sort(key=lambda t: -t['mtime'])
    for t in topics:
        del t['mtime']
    data = json.dumps(topics, ensure_ascii=False, indent=1).replace('</', '<\\/')
    out = (ASSETS / 'index.html').read_text(encoding='utf-8').replace(
        PLACEHOLDER, f'<script type="application/json" id="ex-index">{data}</script>')
    if site.get('title'):
        title = escape(site["title"])
        for tag in ('title', 'h1'):
            out = out.replace(f'<{tag}>{DEFAULT_TITLE}</{tag}>', f'<{tag}>{title}</{tag}>', 1)
    (root / 'index.html').write_text(out, encoding='utf-8')
    print(f'{root}: shell synced, index.html lists {len(topics)} topics, title {site.get("title", DEFAULT_TITLE)}, edit link {site.get("edit", "off")}')


if __name__ == '__main__':
    main()

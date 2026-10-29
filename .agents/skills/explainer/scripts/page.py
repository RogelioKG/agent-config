#!/usr/bin/env python3
import argparse
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

MD_OPEN = re.compile(r'^<script\s+type="text/markdown"\s+id="ex-content">\s*$')
SCRIPT_CLOSE = re.compile(r'^\s*</script>\s*$')
EXFIG = re.compile(r'<ex-fig\b([^>]*?)/?>', re.S)
ATTR = re.compile(r'([\w-]+)\s*=\s*"([^"]*)"')
TEXT_EL = re.compile(r'<text\b[^>]*>(.*?)</text>', re.S)
ARIA = re.compile(r'aria-label="([^"]*)"')
CJK = re.compile(r'[\u3400-\u9fff]')
FIGCALL = re.compile(r"""explainer\.fig\(\s*(?:'([^']*)'|"([^"]*)")\s*,\s*(?:/\*.*?\*/\s*)?""", re.S)
DIAGRAM_REF = re.compile(r"""_diagram/(static|interactive)/([^"'\s)?#/]+)""")
LITERAL = re.compile(r"'((?:[^'\\\n]|\\.)*)'|\"((?:[^\"\\\n]|\\.)*)\"|`((?:[^`\\]|\\.)*)`", re.S)


class PageError(Exception):
    pass


def template_end(text, p, name):
    q = p + 1
    while True:
        if q >= len(text):
            raise PageError(f'圖 {name} 的結尾反引號找不到')
        if text[q] == '\\':
            q += 2
        elif text[q] == '`':
            return q
        else:
            q += 1


def find_root(start):
    for d in [start, *start.parents]:
        if (d / '_explainer').is_dir() or (d / '_diagram').is_dir():
            return d
    return None


def diagram_refs(root):
    """(頁面, 行號, 'static' | 'interactive', 檔名或資料夾名) for every use of <root>/_diagram in <root>/<topic>/*.html"""
    out = []
    for page in sorted(root.glob('*/*.html')):
        if page.parent.name.startswith(('_', '.')):
            continue
        text = page.read_text(encoding='utf-8', errors='ignore')
        for m in EXFIG.finditer(text):
            of = dict(ATTR.findall(m.group(1))).get('of')
            if of:
                out.append((page, text.count('\n', 0, m.start()) + 1, 'static', f'{of}.js'))
        for m in DIAGRAM_REF.finditer(text):
            out.append((page, text.count('\n', 0, m.start()) + 1, m.group(1), m.group(2)))
    return out


def diagram_orphans(root):
    """entries of <root>/_diagram/static (files) and interactive (folders) that no page uses"""
    used = {(k, n) for _, _, k, n in diagram_refs(root)}
    have = []
    for kind, keep in (('static', Path.is_file), ('interactive', Path.is_dir)):
        d = root / '_diagram' / kind
        if d.is_dir():
            have += [(kind, e.name) for e in sorted(d.iterdir()) if keep(e) and not e.name.startswith('.')]
    return [f'_diagram/{k}/{n}' for k, n in have if (k, n) not in used]


class Page:
    def __init__(self, path):
        self.path = path
        self.lines = Path(path).read_text(encoding='utf-8').split('\n')
        self.md_start = next((i for i, l in enumerate(self.lines) if MD_OPEN.match(l)), None)
        if self.md_start is None:
            raise PageError('不是 explainer 頁面：找不到 <script type="text/markdown" id="ex-content">')
        self.md_end = next((i for i in range(self.md_start + 1, len(self.lines)) if SCRIPT_CLOSE.match(self.lines[i])), None)
        if self.md_end is None:
            raise PageError('正文的 </script> 找不到')
        self.fig_dir = Path(path).resolve().parent.parent / '_diagram' / 'static'
        self.fig_problems = []
        self.cfg_start = next((i for i in range(self.md_end + 1, len(self.lines)) if re.match(r'^\s*explainer\(\{', self.lines[i])), None)

    def md(self):
        return [(i + 1, self.lines[i]) for i in range(self.md_start + 1, self.md_end)]

    def block(self, key):
        if self.cfg_start is None:
            raise PageError('找不到 explainer({ 設定')
        for i in range(self.cfg_start, len(self.lines)):
            if re.match(r'^  %s:\s*\{\s*$' % key, self.lines[i]):
                for j in range(i + 1, len(self.lines)):
                    if re.match(r'^  \},?\s*$', self.lines[j]):
                        return i, j
                raise PageError(f'{key} 的結尾 (行首兩格縮排的 }}) 找不到')
        return None

    def terms(self):
        b = self.block('terms')
        if not b:
            return []
        return [(i + 1, self.lines[i]) for i in range(b[0], b[1] + 1)]

    def fig_rel(self, name):
        return f'../_diagram/static/{name}.js'

    def figures(self):
        """name -> (first line, last line, template, file) for every figure the text uses"""
        figs = {}
        names = [at.get('of') for _, at in self.refs()]
        self.fig_problems = []
        for name in dict.fromkeys(names):
            if name and name not in figs and (self.fig_dir / f'{name}.js').is_file():
                try:
                    figs[name] = self.file_figure(name)
                except PageError as e:
                    self.fig_problems.append(str(e))
        return figs

    def file_figure(self, name):
        rel = self.fig_rel(name)
        text = (self.fig_dir / f'{name}.js').read_text(encoding='utf-8')
        m = FIGCALL.search(text)
        if not m:
            raise PageError(f'{rel} 找不到 explainer.fig(\'{name}\', `…`)')
        key = m.group(1) if m.group(1) is not None else m.group(2)
        if key != name:
            raise PageError(f'{rel} 登記的圖名是 {key!r}，和檔名不同')
        p = m.end()
        if text[p:p + 1] != '`':
            raise PageError(f'{rel} 的圖不是樣板字串：{text[p:p + 60]!r}')
        q = template_end(text, p, name)
        body = text[p + 1:q]
        first = text.count('\n', 0, p) + 1
        if body.startswith('\n'):
            body, first = body[1:], first + 1
        return first, text.count('\n', 0, q) + 1, body, rel

    def refs(self):
        body = '\n'.join(self.lines[self.md_start + 1:self.md_end])
        out = []
        for m in EXFIG.finditer(body):
            a = dict(ATTR.findall(m.group(1)))
            out.append((self.md_start + 2 + body.count('\n', 0, m.start()), a))
        return out


def clean(s):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', s)).strip()


def cmd_md(p):
    for n, l in p.md():
        print(f'{n:>6}\t{l}')


def cmd_terms(p):
    t = p.terms()
    if not t:
        print('(沒有 terms)')
        return
    for n, l in t:
        print(f'{n:>6}\t{l}')


def cmd_figs(p):
    figs = p.figures()
    refs = p.refs()
    for name, (a, b, body, file) in figs.items():
        m = ARIA.search(body)
        print(f'{name}\t{file} 行 {a}-{b}\t{b - a + 1} 行\taria-label: {m.group(1) if m else "(無)"}')
        used = [(n, at) for n, at in refs if at.get('of') == name]
        for n, at in used:
            extra = f' at={at["at"]}' if 'at' in at else ''
            print(f'    引用：行 {n}{extra}  {at.get("caption", "")}')
        if not used:
            print('    引用：(正文沒有引用)')
    for e in p.fig_problems:
        print(f'注意：{e}')
    for n, at in refs:
        if at.get('of') not in figs and not (p.fig_dir / f'{at.get("of")}.js').is_file():
            print(f'注意：行 {n} 的 <ex-fig of="{at.get("of")}"> 找不到 {p.fig_rel(at.get("of"))}')
    ifr = [(i + 1, l.strip()) for i in range(p.md_start, p.md_end) for l in [p.lines[i]] if '<iframe' in l]
    for n, l in ifr:
        print(f'(iframe 行 {n})  {l}')


def cmd_fig(p, names):
    figs = p.figures()
    for n in names:
        if n not in figs and (p.fig_dir / f'{n}.js').is_file():
            figs[n] = p.file_figure(n)
    bad = [n for n in names if n not in figs]
    if p.fig_problems:
        print('\n'.join(p.fig_problems), file=sys.stderr)
    if bad:
        raise PageError(f'沒有這些圖：{", ".join(bad)}；有的圖：{", ".join(figs)}')
    for name in names:
        a, b, body, file = figs[name]
        print(f'--- {name} ({file} 行 {a}-{b})')
        for k, l in enumerate(body.split('\n')):
            print(f'{a + k:>6}\t{l}')


def cmd_text(p):
    figs = p.figures()
    for name, (a, b, body, file) in figs.items():
        print(f'--- {name} ({file})')
        for m in ARIA.finditer(body):
            print(f'{a + body.count(chr(10), 0, m.start()):>6}\t[{name} aria-label] {m.group(1)}')
        for m in TEXT_EL.finditer(body):
            t = clean(m.group(1))
            if t:
                print(f'{a + body.count(chr(10), 0, m.start()):>6}\t[{name}] {t}')
    if figs:
        print(f'--- 正文 ({Path(p.path).name})')
    for n, at in p.refs():
        if at.get('caption'):
            print(f'{n:>6}\t[ex-fig {at.get("of")} caption] {at["caption"]}')


INLINE = {'a', 'b', 'i', 'em', 'strong', 'span', 'sub', 'sup', 'code', 'small', 'kbd', 'tspan', 'u', 'mark'}


class Visible(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out = []
        self.cur = ''
        self.cur_ln = 0
        self.skip = None
        self.script_line = 0
        self.buf = []

    def flush(self):
        t = re.sub(r'\s+', ' ', self.cur).strip()
        if t:
            self.out.append((self.cur_ln, t))
        self.cur = ''

    def handle_starttag(self, tag, attrs):
        ln = self.getpos()[0]
        if tag not in INLINE:
            self.flush()
        for k, v in attrs:
            if k in ('aria-label', 'title', 'alt', 'placeholder') and v and CJK.search(v):
                self.out.append((ln, f'[{tag} {k}] {v}'))
        if tag in ('script', 'style'):
            self.skip = tag
            self.script_line = ln
            self.buf = []

    def handle_endtag(self, tag):
        if tag not in INLINE:
            self.flush()
        if tag == self.skip:
            if tag == 'script':
                code = ''.join(self.buf)
                for m in LITERAL.finditer(code):
                    s = next(g for g in m.groups() if g is not None)
                    if CJK.search(s) and '\n' not in s.strip():
                        self.out.append((self.script_line + code.count('\n', 0, m.start()), f'[script 字串] {s.strip()}'))
            self.skip = None

    def handle_data(self, data):
        if self.skip:
            if self.skip == 'script':
                self.buf.append(data)
            return
        if not self.cur.strip():
            self.cur_ln = self.getpos()[0]
        self.cur += data


def cmd_text_plain(path):
    v = Visible()
    v.feed(Path(path).read_text(encoding='utf-8'))
    v.flush()
    for n, t in v.out:
        print(f'{n:>6}\t{t}')


def cmd_users(names, root):
    refs = diagram_refs(root)
    for q in names:
        hits = [(pg, n, k, x) for pg, n, k, x in refs if q in (x, Path(x).stem)]
        exists = (root / '_diagram' / 'interactive' / q).is_dir() or any(q in (f.name, f.stem) for f in (root / '_diagram' / 'static').glob('*'))
        print(f'{q}{"" if exists else "  (注意：_diagram 底下沒有這個圖)"}')
        for pg, n, k, x in hits:
            print(f'    {pg.relative_to(root)}:{n}\t_diagram/{k}/{x}')
        if not hits:
            print('    (沒有頁面引用)')


def main():
    ap = argparse.ArgumentParser(description='explainer 頁面抽取：只印要讀的部分，每行帶檔案行號；見 references/page/writing.md「工具」')
    ap.add_argument('cmd', choices=['md', 'figs', 'fig', 'text', 'terms', 'users'],
                    help='md 正文 Markdown；figs 圖的清單 (圖檔 <根目錄>/_diagram/static/<圖名>.js)；fig 指定名稱的 SVG；text 圖內文字與 caption (非 explainer 頁面則為可見文字)；terms 術語表；users 反查哪些頁面用到某張圖')
    ap.add_argument('args', nargs='+', help='頁面 .html (可多個)；fig 另接圖名稱；users 只接圖名稱 (靜態圖名、圖片檔名或互動圖資料夾名)')
    ap.add_argument('--root', help='users 用的 explainer 根目錄；省略時從目前目錄往上找有 _explainer/ 或 _diagram/ 的資料夾')
    a = ap.parse_args()
    if a.cmd == 'users':
        root = Path(a.root).resolve() if a.root else find_root(Path.cwd().resolve())
        if not root:
            sys.exit('page.py: 找不到 explainer 根目錄，請用 --root 指定')
        cmd_users(a.args, root)
        return
    pages = [x for x in a.args if x.endswith('.html')]
    names = [x for x in a.args if not x.endswith('.html')]
    if not pages:
        sys.exit('page.py: 沒給頁面 (.html)')
    if a.cmd == 'fig' and not names:
        sys.exit('page.py: fig 需要至少一個圖名稱 (用 figs 查)')
    if a.cmd != 'fig' and names:
        sys.exit(f'page.py: {a.cmd} 不接圖名稱：{" ".join(names)}')
    rc = 0
    for path in pages:
        if len(pages) > 1:
            print(f'==> {path} <==')
        try:
            if a.cmd == 'text':
                try:
                    Page(path)
                except PageError:
                    cmd_text_plain(path)
                    continue
            p = Page(path)
            {'md': cmd_md, 'figs': cmd_figs, 'text': cmd_text, 'terms': cmd_terms}.get(a.cmd, lambda p: cmd_fig(p, names))(p)
        except (PageError, OSError) as e:
            print(f'page.py: {path}: {e}', file=sys.stderr)
            rc = 1
    sys.exit(rc)


if __name__ == '__main__':
    main()

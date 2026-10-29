#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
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
CJK = re.compile(r'[\u3400-\u9fff]')
DIAGRAM_REF = re.compile(r"""_diagram/(static|interactive)/([^"'\s)?#/]+)""")
LITERAL = re.compile(r"'((?:[^'\\\n]|\\.)*)'|\"((?:[^\"\\\n]|\\.)*)\"|`((?:[^`\\]|\\.)*)`", re.S)
# 靜態圖的檔名照 static-diagram/SKILL.md「檔案格式與輸出」；還沒畫時的 brief 是 <圖名>.brief.md
SVG = re.compile(r'^(?P<name>.+?)(?:\.step(?P<n>[1-9]\d*))?\.(?P<theme>light|dark)\.svg$')
THEMES = ('light', 'dark')
BRIEF = '.brief.md'


class PageError(Exception):
    pass


def find_root(start):
    for d in [start, *start.parents]:
        if (d / '_explainer').is_dir() or (d / '_diagram').is_dir():
            return d
    return None


def figure_of(filename):
    """_diagram/static 裡的檔屬於哪張圖：SVG 與 brief 照檔名規則，其他檔 (例：產生它的 spec) 取主檔名"""
    if filename.endswith(BRIEF):
        return filename[:-len(BRIEF)]
    m = SVG.match(filename)
    return m['name'] if m else Path(filename).stem


class Figure:
    """<根目錄>/_diagram/static 裡一張靜態圖的檔案"""

    def __init__(self, static_dir, name):
        self.dir, self.name = static_dir, name
        self.single, self.steps = set(), {}
        files = sorted(static_dir.glob(f'{glob_escape(name)}.*')) if static_dir.is_dir() else []
        for f in files:
            m = SVG.match(f.name)
            if not m or m['name'] != name:
                continue
            if m['n']:
                self.steps.setdefault(int(m['n']), set()).add(m['theme'])
            else:
                self.single.add(m['theme'])
        self.brief = static_dir / f'{name}{BRIEF}'
        self.legacy = static_dir / f'{name}.js'

    def file(self, at=None, theme='light'):
        return self.dir / (f'{self.name}.step{at}.{theme}.svg' if at else f'{self.name}.{theme}.svg')

    @property
    def drawn(self):
        return bool(self.single or self.steps)

    def problems(self, ats):
        """這張圖在一頁裡的引用 `ats` (各處的 at 值，省略時為 None) → (錯誤, 待補)"""
        rel = f'_diagram/static/{self.name}'
        if not self.drawn:
            if self.brief.is_file():
                return [], True
            if self.legacy.is_file():
                return [f'{rel}：只有舊格式的 {self.name}.js，要換成 SVG ({rel}.light.svg 等)'], False
            return [f'{rel}：找不到 SVG ({self.name}.light.svg 或 {self.name}.step<N>.light.svg)，也沒有 {self.name}{BRIEF}'], False
        out = []
        if self.single and self.steps:
            out.append(f'{rel}：單步 ({self.name}.<theme>.svg) 與分步 ({self.name}.step<N>.<theme>.svg) 的檔案混在一起')
        if self.single:
            out += [f'{rel}：缺 {self.name}.{t}.svg' for t in THEMES if t not in self.single]
            out += [f'{rel}：單步的圖不寫 at (正文寫了 at="{a}")' for a in dict.fromkeys(ats) if a]
        if self.steps:
            last = max(self.steps)
            for n in range(1, last + 1):
                out += [f'{rel}：缺 {self.name}.step{n}.{t}.svg' for t in THEMES if t not in self.steps.get(n, ())]
            for a in dict.fromkeys(ats):
                if not a:
                    out.append(f'{rel}：分成 {last} 步的圖要寫 at (1 ~ {last})')
                elif not a.isdigit() or int(a) not in self.steps:
                    out.append(f'{rel}：at="{a}" 超出 1 ~ {last}')
        if self.brief.is_file():
            out.append(f'{rel}：圖已畫好，刪掉 {self.name}{BRIEF}')
        return out, False


def glob_escape(s):
    return re.sub(r'([*?\[])', r'[\1]', s)


def diagram_refs(root):
    """<根目錄>/<主題>/*.html 裡每一處用到 <根目錄>/_diagram 的地方 → (頁面, 行號, 'static' | 'interactive', 圖名或檔名)"""
    out = []
    for page in sorted(root.glob('*/*.html')):
        if page.parent.name.startswith(('_', '.')):
            continue
        text = page.read_text(encoding='utf-8', errors='ignore')
        for m in EXFIG.finditer(text):
            of = dict(ATTR.findall(m.group(1))).get('of')
            if of:
                out.append((page, text.count('\n', 0, m.start()) + 1, 'static', of))
        for m in DIAGRAM_REF.finditer(text):
            out.append((page, text.count('\n', 0, m.start()) + 1, m.group(1), m.group(2)))
    return out


def diagram_orphans(root):
    """<根目錄>/_diagram/static 的檔與 interactive 的資料夾中，沒有頁面用到的"""
    used = {(k, n) for _, _, k, n in diagram_refs(root)}
    out = []
    d = root / '_diagram' / 'static'
    if d.is_dir():
        out += [f'_diagram/static/{e.name}' for e in sorted(d.iterdir()) if e.is_file() and not e.name.startswith('.')
                and ('static', e.name) not in used and ('static', figure_of(e.name)) not in used]
    d = root / '_diagram' / 'interactive'
    if d.is_dir():
        out += [f'_diagram/interactive/{e.name}' for e in sorted(d.iterdir()) if e.is_dir() and not e.name.startswith('.')
                and ('interactive', e.name) not in used]
    return out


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

    def refs(self):
        """正文裡每個 <ex-fig> → (行號, 屬性)"""
        body = '\n'.join(self.lines[self.md_start + 1:self.md_end])
        return [(self.md_start + 2 + body.count('\n', 0, m.start()), dict(ATTR.findall(m.group(1)))) for m in EXFIG.finditer(body)]

    def figures(self):
        """圖名 → (Figure, [(行號, 屬性)])，依正文第一次用到的順序"""
        out = {}
        for n, at in self.refs():
            name = at.get('of')
            if name:
                out.setdefault(name, (Figure(self.fig_dir, name), []))[1].append((n, at))
        return out

    def figure_check(self):
        """本頁的靜態圖 → (錯誤, 待補的圖名)"""
        errors, pending = [], []
        for name, (fig, uses) in self.figures().items():
            e, todo = fig.problems([at.get('at') or None for _, at in uses])
            errors += e
            if todo:
                pending.append(name)
        return errors, pending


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


def files_of(fig):
    if fig.steps:
        return f'{fig.name}.step{{1..{max(fig.steps)}}}.{{light,dark}}.svg'
    return f'{fig.name}.{{light,dark}}.svg' if fig.single else ''


def cmd_figs(p):
    for name, (fig, uses) in p.figures().items():
        errors, todo = fig.problems([at.get('at') or None for _, at in uses])
        if todo:
            state, where = '待補', fig.name + BRIEF
        elif fig.drawn:
            state, where = (f'{max(fig.steps)} 步' if fig.steps else '單步'), files_of(fig)
        else:
            state, where = '缺檔', fig.name
        print(f'{name}\t{state}\t../_diagram/static/{where}')
        for n, at in uses:
            extra = f' at={at["at"]}' if 'at' in at else ''
            print(f'    引用：行 {n}{extra}  {at.get("caption", "")}')
        for e in errors:
            print(f'    注意：{e}')
    for i in range(p.md_start, p.md_end):
        l = p.lines[i]
        if '<iframe' in l or '<img' in l:
            print(f'({"iframe" if "<iframe" in l else "img"} 行 {i + 1})  {l.strip()}')


def cmd_fig(p, names):
    figs = p.figures()
    for name in names:
        fig = figs[name][0] if name in figs else Figure(p.fig_dir, name)
        print(f'--- {name}')
        if fig.drawn:
            ats = sorted(fig.steps) or [None]
            for a in ats:
                for t in THEMES:
                    f = fig.file(a, t)
                    print(f'{f}{"" if f.is_file() else "  (缺)"}')
        if fig.brief.is_file():
            print(f'brief：{fig.brief}')
            for k, l in enumerate(fig.brief.read_text(encoding='utf-8').split('\n'), 1):
                print(f'{k:>6}\t{l}')
        if not fig.drawn and not fig.brief.is_file():
            print('(沒有圖檔，也沒有 brief)')


def cmd_text(p):
    shown = False
    for name, (fig, uses) in p.figures().items():
        for a in dict.fromkeys(at.get('at') or None for _, at in uses):
            f = fig.file(a, 'light')
            if not f.is_file():
                continue
            shown = True
            tag = f'{name}{" step" + a if a else ""}'
            print(f'--- {tag} ({f.name})')
            body = f.read_text(encoding='utf-8')
            for m in TEXT_EL.finditer(body):
                t = clean(m.group(1))
                if t:
                    print(f'{body.count(chr(10), 0, m.start()) + 1:>6}\t[{tag}] {t}')
    if shown:
        print(f'--- 正文 ({Path(p.path).name})')
    for n, at in p.refs():
        for k in ('caption', 'alt'):
            if at.get(k):
                print(f'{n:>6}\t[ex-fig {at.get("of")} {k}] {at[k]}')


BRIEF_TEMPLATE = """# 圖：{name}

- 頁面與位置：{page}「<節名>」
- 回答的問題：<一句>
- 讀者看完要懂：<一句結論>
- 步數：<1，或每一步新出現 / 改變什麼，一步一行>
- 內容：<要出現的元素、名稱、數字與它們的出處>
- 要區分的概念：<名稱；配色由畫圖的一方沿用同主題舊圖的登記>
"""


def cmd_brief(p, names):
    p.fig_dir.mkdir(parents=True, exist_ok=True)
    for name in names:
        f = p.fig_dir / f'{name}{BRIEF}'
        fig = Figure(p.fig_dir, name)
        if fig.drawn:
            print(f'page.py: {name} 已有圖檔，不寫 brief', file=sys.stderr)
            continue
        if not f.exists():
            f.write_text(BRIEF_TEMPLATE.format(name=name, page=Path(p.path).resolve()), encoding='utf-8')
        print(f)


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
    static = root / '_diagram' / 'static'
    for q in names:
        hits = [(pg, n, k, x) for pg, n, k, x in refs if q in (x, Path(x).stem)]
        exists = (root / '_diagram' / 'interactive' / q).is_dir() or (static.is_dir() and any(
            q in (f.name, figure_of(f.name)) for f in static.iterdir()))
        print(f'{q}{"" if exists else "  (注意：_diagram 底下沒有這個圖)"}')
        for pg, n, k, x in hits:
            print(f'    {pg.relative_to(root)}:{n}\t_diagram/{k}/{x}')
        if not hits:
            print('    (沒有頁面引用)')


def main():
    ap = argparse.ArgumentParser(description='explainer 頁面抽取：只印要讀的部分，每行帶檔案行號；見 references/page/writing.md「工具」')
    ap.add_argument('cmd', choices=['md', 'figs', 'fig', 'brief', 'text', 'terms', 'users'],
                    help='md 正文 Markdown；figs 靜態圖的清單 (狀態、圖檔、引用處) 與 iframe、img；fig 指定圖的檔案路徑與 brief；'
                         'brief 為還沒畫的圖建立 brief 檔 (<根目錄>/_diagram/static/<圖名>.brief.md)；text 圖內文字、caption 與 alt (非 explainer 頁面則為可見文字)；'
                         'terms 術語表；users 反查哪些頁面用到某張圖')
    ap.add_argument('args', nargs='+', help='頁面 .html (可多個)；fig、brief 另接圖名稱；users 只接圖名稱 (靜態圖名、圖片檔名或互動圖資料夾名)')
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
    if a.cmd in ('fig', 'brief') and not names:
        sys.exit(f'page.py: {a.cmd} 需要至少一個圖名稱')
    if a.cmd not in ('fig', 'brief') and names:
        sys.exit(f'page.py: {a.cmd} 不接圖名稱：{" ".join(names)}')
    rc = 0
    for path in pages:
        if len(pages) > 1:
            print(f'==> {path} <==')
        try:
            try:
                p = Page(path)
            except PageError:
                if a.cmd != 'text':
                    raise
                cmd_text_plain(path)
                continue
            {'md': cmd_md, 'figs': cmd_figs, 'text': cmd_text, 'terms': cmd_terms,
             'fig': lambda p: cmd_fig(p, names), 'brief': lambda p: cmd_brief(p, names)}[a.cmd](p)
        except (PageError, OSError) as e:
            print(f'page.py: {path}: {e}', file=sys.stderr)
            rc = 1
    sys.exit(rc)


if __name__ == '__main__':
    main()

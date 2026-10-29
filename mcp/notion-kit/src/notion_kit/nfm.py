"""Parser for a subset of Notion-flavored Markdown into Notion API block JSON.

Supported:
  <toggle> ... </toggle>                  toggle block
  <toggle heading="h1|h2|h3"> ...         toggleable heading (title = first line after the tag)
  - item                                  bulleted list item, nested by leading tabs
  1. item                                 numbered list item (any number; Notion numbers them), nested by tabs
                                          like bullets; bullets and numbered items may be mixed
  plain line                              paragraph
  $$expr$$ or $$ / expr / $$              equation block
  <table header-row="true" header-column="true">   table (header-* optional), one line each:
    <tr>, <td>inline text</td>, </tr>, closing </table>; the first row is the column header
    when header-row is true. Rows are created together with the table (a table is never split).
  ```lang ... ```                          code block, content verbatim (no lang = plain text)
  <image source="url-or-path">caption</image>   image block: http(s) URL -> external; a local
    file (relative paths against base_dir) -> file_upload, uploaded by the writer before sending
  inline: <span color="c">, <b>, **, <u>, `code`, $math$, [text](url) (http(s):// or mailto:, incl. links to
    Notion pages / blocks such as https://app.notion.com/p/<page id>#<block id>), \\ escapes

Anything else raises ParseError with a line number; nothing is guessed.

Extending (the parse loops never change):
  - a block that is one self-contained unit: write `_name(lines, i, base_dir)` returning
    (block, next index) and register it in LEAF_BLOCKS
  - a block with nested children closed by </tag>: write `_name(doc, raw, ln)` returning the
    block with an empty children list and register it in CONTAINERS
  - an inline tag: register `handler(name, attrs, closing, ln) -> format overrides` in INLINE_TAGS;
    a new annotation also goes in FLAGS
  - other inline syntax: register `handler(p, i) -> next index, or None for a literal character`
    in INLINE under its first character
"""

import os
import re

from .errors import ParseError

MAX_TEXT = 2000  # characters per rich_text text item
MAX_EQUATION = 1000  # characters per inline equation
MAX_RICH_TEXT = 100  # items per rich_text array
MAX_URL = 2000  # characters per link / external file url

COLORS = {"default", "gray", "brown", "orange", "yellow", "green", "blue", "purple", "pink", "red"}
COLORS |= {c + "_background" for c in COLORS if c != "default"}
MAX_TABLE_ROWS = 99  # a table and all its rows go in one request of at most 100 blocks

_TOGGLE_OPEN = re.compile(r'^<toggle(?: heading="(h[123])")?>$')
_TAG = re.compile(r'<(/?)([A-Za-z][A-Za-z0-9-]*)((?:\s+[a-z-]+="[^"]*")*)\s*/?>')
_LINK = re.compile(r"\[((?:[^\[\]\\]|\\.)*)\]\(((?:[^()\s]|\([^()\s]*\))+)\)")
_LIST_ITEM = re.compile(r"^(\t*)(?:(- )|\d+\. )(.*)$")  # group 2 set -> bullet, else numbered
_PUNCT = set("!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~")


# ------------------------------------------------------------------ inline

FLAGS = ("bold", "underline", "code")  # boolean annotations, in output order


def _base():
    return {**dict.fromkeys(FLAGS, False), "color": "default", "link": None}


def _state(stack, link):
    f = _base()
    f["link"] = link
    for _, over in stack:
        f.update(over)
    return f


class _Inline:
    """State of one inline parse; INLINE handlers read and advance it."""

    def __init__(self, s, ln, link, stack):
        self.s, self.ln, self.link = s, ln, link
        self.stack = stack  # open formats: (name, format overrides)
        self.base_len = len(stack)
        self.runs, self.buf = [], []

    def emit(self, kind, content, **over):
        f = _state(self.stack, self.link)
        f.update(over)
        self.runs.append({"kind": kind, "content": content, **f})

    def flush(self):
        if self.buf:
            self.emit("text", "".join(self.buf))
            self.buf.clear()

    def pop(self, name):
        if len(self.stack) <= self.base_len or self.stack[-1][0] != name:
            raise ParseError(self.ln, f"unmatched </{name}>")
        self.stack.pop()


def parse_inline(s, ln, link=None, inherit=None):
    """Return list of runs: {'kind': 'text'|'equation', 'content', **format}."""
    p = _Inline(s, ln, link, list(inherit or []))
    i, n = 0, len(s)
    while i < n:
        handler = INLINE.get(s[i])
        nxt = handler(p, i) if handler else None
        if nxt is None:
            p.buf.append(s[i])
            i += 1
        else:
            i = nxt
    p.flush()
    if len(p.stack) != p.base_len:
        raise ParseError(ln, f"unclosed tag <{p.stack[-1][0]}>")
    return _merge(p.runs)


def _escape(p, i):
    s = p.s
    if i + 1 < len(s) and s[i + 1] in _PUNCT:
        p.buf.append(s[i + 1])
        return i + 2
    raise ParseError(p.ln, f"unsupported escape at column {i + 1}")


def _inline_code(p, i):
    j = p.s.find("`", i + 1)
    if j <= i + 1:
        raise ParseError(p.ln, "unclosed or empty inline code")
    p.flush()
    p.emit("text", p.s[i + 1 : j], code=True)
    return j + 1


def _inline_equation(p, i):
    s, n, ln = p.s, len(p.s), p.ln
    if s.startswith("$$", i):
        raise ParseError(ln, "'$$' inside a line; block equations must be on their own line")
    j = i + 1
    while j < n and s[j] != "$":
        j += 2 if s[j] == "\\" else 1
    if j >= n:
        raise ParseError(ln, "unclosed inline equation '$'")
    expr = s[i + 1 : j]
    if not expr.strip():
        raise ParseError(ln, "empty inline equation")
    if len(expr) > MAX_EQUATION:
        raise ParseError(ln, f"inline equation longer than {MAX_EQUATION} characters")
    p.flush()
    p.emit("equation", expr)
    return j + 1


def _asterisk(p, i):
    if not p.s.startswith("**", i):
        raise ParseError(p.ln, "unsupported '*' (italic / stray asterisk); escape as \\*")
    p.flush()
    if p.stack and p.stack[-1][0] == "**":
        p.stack.pop()
    else:
        p.stack.append(("**", {"bold": True}))
    return i + 2


def _tag(p, i):
    s = p.s
    m = _TAG.match(s, i)
    if not m:
        if i + 1 < len(s) and (s[i + 1].isalpha() or s[i + 1] == "/"):
            raise ParseError(p.ln, "malformed or unsupported tag")
        return None
    closing, name, attrs = m.group(1) == "/", m.group(2), m.group(3).strip()
    p.flush()
    handler = INLINE_TAGS.get(name)
    if not handler:
        raise ParseError(p.ln, f"unsupported tag <{'/' if closing else ''}{name}>")
    over = handler(name, attrs, closing, p.ln)
    if closing:
        p.pop(name)
    else:
        p.stack.append((name, over))
    return m.end()


def _link(p, i):
    m = _LINK.match(p.s, i)
    if not m:
        return None
    url = m.group(2)
    if not re.match(r"(https?://|mailto:)", url):
        raise ParseError(p.ln, f"link url must start with http(s):// or mailto: ({url[:40]})")
    if len(url) > MAX_URL:
        raise ParseError(p.ln, f"link url longer than {MAX_URL} characters")
    p.flush()
    p.runs.extend(parse_inline(m.group(1), p.ln, link=url, inherit=list(p.stack)))
    return m.end()


# first character -> handler(p, i) returning the next index, or None to keep the character literally
INLINE = {"\\": _escape, "`": _inline_code, "$": _inline_equation, "*": _asterisk, "<": _tag, "[": _link}


def _flag_tag(flag):
    def handler(name, attrs, closing, ln):
        if attrs:
            raise ParseError(ln, f"attributes on <{name}>")
        return {flag: True}

    return handler


def _span(name, attrs, closing, ln):
    if closing:
        if attrs:
            raise ParseError(ln, "attributes on closing </span>")
        return None
    am = re.fullmatch(r'color="([^"]*)"', attrs)
    if not am:
        raise ParseError(ln, "<span> supports only color=\"...\"")
    color = am.group(1)
    if color.endswith("_bg"):
        color = color[:-3] + "_background"
    if color not in COLORS:
        raise ParseError(ln, f"unknown color '{am.group(1)}'")
    return {"color": color}


# tag name -> handler(name, attrs, closing, ln) returning the format overrides of an opening tag
INLINE_TAGS = {"span": _span, "b": _flag_tag("bold"), "u": _flag_tag("underline")}


def _fmt(r):
    return tuple(r[k] for k in (*FLAGS, "color", "link"))


def _merge(runs):
    out = []
    for r in runs:
        if out and r["kind"] == "text" and out[-1]["kind"] == "text" and _fmt(out[-1]) == _fmt(r):
            out[-1] = {**out[-1], "content": out[-1]["content"] + r["content"]}
        else:
            out.append(r)
    return out


def to_rich_text(runs, ln):
    out = []
    for r in runs:
        ann = {k: True for k in FLAGS if r[k]}
        if r["color"] != "default":
            ann["color"] = r["color"]
        if r["kind"] == "equation":
            item = {"type": "equation", "equation": {"expression": r["content"]}}
            if r["link"]:
                item["href"] = r["link"]
            pieces = [item]
        else:
            pieces = []
            text = r["content"]
            for k in range(0, len(text), MAX_TEXT):
                t = {"content": text[k : k + MAX_TEXT]}
                if r["link"]:
                    t["link"] = {"url": r["link"]}
                pieces.append({"type": "text", "text": t})
        for p in pieces:
            if ann:
                p["annotations"] = dict(ann)
            out.append(p)
    if len(out) > MAX_RICH_TEXT:
        raise ParseError(ln, f"more than {MAX_RICH_TEXT} rich-text items in one block")
    return out


# ------------------------------------------------------------------ blocks


def _block(btype, rich, **extra):
    body = {"rich_text": rich, **extra}
    return {"object": "block", "type": btype, btype: body}


def _equation(lines, i, base_dir):
    raw, ln = lines[i], i + 1
    i += 1
    if raw.rstrip() == "$$":
        j, expr = i, []
        while j < len(lines) and lines[j].rstrip() != "$$":
            expr.append(lines[j])
            j += 1
        if j >= len(lines):
            raise ParseError(ln, "unclosed $$ block")
        i = j + 1
        e = "\n".join(expr)
    elif len(raw.rstrip()) > 4 and raw.rstrip().endswith("$$"):
        e = raw.rstrip()[2:-2]
    else:
        raise ParseError(ln, "malformed $$ equation")
    if not e.strip():
        raise ParseError(ln, "empty equation block")
    return {"object": "block", "type": "equation", "equation": {"expression": e.strip("\n")}}, i


_TABLE_OPEN = re.compile(r'<table((?:\s+[a-z-]+="[^"]*")*)>')
_CELL = re.compile(r"<td>(.*)</td>")


def _table(lines, i, base_dir):
    ln = i + 1
    m = _TABLE_OPEN.fullmatch(lines[i].rstrip())
    if not m:
        raise ParseError(ln, "malformed <table> tag")
    attrs = dict(re.findall(r'([a-z-]+)="([^"]*)"', m.group(1)))
    if set(attrs) - {"header-row", "header-column"} or not set(attrs.values()) <= {"true", "false"}:
        raise ParseError(ln, 'a <table> supports only header-row="true|false" and header-column="true|false"')
    rows, cells = [], None
    i += 1
    while True:
        if i >= len(lines):
            raise ParseError(ln, "<table> without closing </table>")
        s, cln = lines[i].strip(), i + 1
        i += 1
        if s == "</table>":
            break
        if not s:
            continue
        if s == "<tr>" and cells is None:
            cells = []
        elif s == "</tr>" and cells is not None:
            rows.append(cells)
            cells = None
        elif cells is not None and _CELL.fullmatch(s):
            cells.append(to_rich_text(parse_inline(_CELL.fullmatch(s).group(1), cln), cln))
        else:
            raise ParseError(cln, "inside <table> only <tr>, <td>...</td> (one line each) and </tr> are supported")
    if cells is not None:
        raise ParseError(ln, "<tr> without closing </tr>")
    if not rows or not rows[0]:
        raise ParseError(ln, "empty table")
    if any(len(r) != len(rows[0]) for r in rows):
        raise ParseError(ln, "table rows have different numbers of cells")
    if len(rows) > MAX_TABLE_ROWS:
        raise ParseError(ln, f"table has more than {MAX_TABLE_ROWS} rows")
    body = {
        "table_width": len(rows[0]),
        "has_column_header": attrs.get("header-row") == "true",
        "has_row_header": attrs.get("header-column") == "true",
        "children": [{"object": "block", "type": "table_row", "table_row": {"cells": r}} for r in rows],
    }
    return {"object": "block", "type": "table", "table": body}, i


_PLAIN_TEXT = {"", "text", "txt", "plaintext", "plain text"}
# languages the Notion API accepts; anything else would be rejected mid-append, so it is a parse error here
CODE_LANGUAGES = set(
    "abap,abc,agda,arduino,ascii art,assembly,bash,basic,bnf,c,c#,c++,clojure,coffeescript,coq,css,dart,dhall,"
    "diff,docker,ebnf,elixir,elm,erlang,f#,flow,fortran,gherkin,glsl,go,graphql,groovy,haskell,hcl,html,idris,"
    "java,javascript,json,julia,kotlin,latex,less,lisp,livescript,llvm ir,lua,makefile,markdown,markup,matlab,"
    "mathematica,mermaid,nix,notion formula,objective-c,ocaml,pascal,perl,php,plain text,powershell,prolog,"
    "protobuf,purescript,python,r,racket,reason,ruby,rust,sass,scala,scheme,scss,shell,smalltalk,solidity,sql,"
    "swift,toml,typescript,vb.net,verilog,vhdl,visual basic,webassembly,xml,yaml,java/c/c++/c#".split(",")
)


def _code(lines, i, base_dir):
    ln = i + 1
    info = lines[i].rstrip()[3:].strip().lower()
    if "`" in info:
        raise ParseError(ln, "malformed code fence")
    j = i + 1
    while j < len(lines) and lines[j].rstrip() != "```":
        j += 1
    if j >= len(lines):
        raise ParseError(ln, "unclosed code fence")
    content = "\n".join(lines[i + 1 : j])
    if not content.strip():
        raise ParseError(ln, "empty code block")
    lang = "plain text" if info in _PLAIN_TEXT else info
    if lang not in CODE_LANGUAGES:
        raise ParseError(ln, f"code language '{info}' is not one Notion accepts (use the full name, e.g. python, javascript)")
    run = {**_base(), "kind": "text", "content": content}
    body = {"rich_text": to_rich_text([run], ln), "language": lang}
    return {"object": "block", "type": "code", "code": body}, j + 1


_IMAGE = re.compile(r'<image source="([^"]+)">(.*)</image>')


def _image(lines, i, base_dir):
    ln = i + 1
    m = _IMAGE.fullmatch(lines[i].rstrip())
    if not m:
        raise ParseError(ln, '<image> must be one line: <image source="...">caption</image>')
    src, caption = m.groups()
    body = {"caption": to_rich_text(parse_inline(caption, ln), ln)} if caption else {}
    if re.match(r"https?://", src):
        if len(src) > MAX_URL:
            raise ParseError(ln, f"image url longer than {MAX_URL} characters")
        body.update(type="external", external={"url": src})
    else:
        if not os.path.isabs(src):
            if not base_dir:
                raise ParseError(ln, f"relative image path needs a base directory: {src}")
            src = os.path.join(base_dir, src)
        if not os.path.isfile(src):
            raise ParseError(ln, f"image file not found: {src}")
        # `_local_path` is replaced by the id of an upload just before the block is sent (writer.py)
        body.update(type="file_upload", file_upload={"id": None}, _local_path=os.path.abspath(src))
    return {"object": "block", "type": "image", "image": body}, i + 1


# (does the line start this block?, parser)
LEAF_BLOCKS = [
    (lambda raw: raw.startswith("$$"), _equation),
    (lambda raw: raw.startswith("<table"), _table),
    (lambda raw: raw.startswith("```"), _code),
    (lambda raw: raw.startswith("<image"), _image),
]




def _toggle(doc, raw, ln):
    m = _TOGGLE_OPEN.match(raw)
    if not m:
        raise ParseError(ln, "unsupported <toggle> tag (only <toggle> and <toggle heading=\"h1|h2|h3\"> at line start)")
    lines, n = doc.lines, len(doc.lines)
    # title = next non-blank line
    while doc.i < n and not lines[doc.i].strip():
        doc.i += 1
    if doc.i >= n:
        raise ParseError(ln, "<toggle> without title")
    tln, title = doc.i + 1, lines[doc.i]
    doc.i += 1
    if title.startswith(("<toggle", "</toggle", "- ", "\t", "$$")) or re.match(r"\d+\. ", title):
        raise ParseError(tln, "toggle title must be a single line of text")
    rich = to_rich_text(parse_inline(title, tln), tln)
    if m.group(1):
        return _block(f"heading_{m.group(1)[1]}", rich, is_toggleable=True, children=[])
    return _block("toggle", rich, children=[])


# tag -> opener(doc, raw, ln) returning a block with an empty children list; gets every line
# starting with <tag or </tag except the exact closing </tag>
CONTAINERS = {"toggle": _toggle}


class _Container:
    def __init__(self, blocks, tag):
        self.blocks = blocks  # children list being filled
        self.tag = tag  # None for the document root
        self.items = []  # open list items, by indent level


class _Doc:
    """State of one block parse; line handlers read lines from `i` and add blocks."""

    def __init__(self, text, base_dir):
        self.lines = text.replace("\r\n", "\n").split("\n")
        self.i = 0
        self.base_dir = base_dir
        self.root = []
        self.stack = [_Container(self.root, None)]

    @property
    def top(self):
        return self.stack[-1]

    def add(self, block):
        """Add a block to the innermost container; a list after it starts afresh."""
        self.top.blocks.append(block)
        self.top.items = []


def _container(tag):
    def handler(doc, raw, ln):
        if raw == f"</{tag}>":
            if len(doc.stack) == 1:
                raise ParseError(ln, f"</{tag}> without matching <{tag}>")
            if doc.top.tag != tag:
                raise ParseError(ln, f"</{tag}> while <{doc.top.tag}> is open")
            doc.stack.pop()
            return
        block = CONTAINERS[tag](doc, raw, ln)
        doc.add(block)
        doc.stack.append(_Container(children_of(block), tag))

    return handler


def _list_item(doc, raw, ln):
    m = _LIST_ITEM.match(raw)
    if not m:
        raise ParseError(ln, "indented line that is not a '- ' bullet or '1. ' numbered item")
    k, body = len(m.group(1)), m.group(3)
    btype = "bulleted_list_item" if m.group(2) else "numbered_list_item"
    if not body.strip():
        raise ParseError(ln, "empty list item")
    items = doc.top.items
    if k > len(items):
        raise ParseError(ln, f"list item indented {k} levels under a parent at depth {len(items)}")
    del items[k:]
    block = _block(btype, to_rich_text(parse_inline(body, ln), ln))
    if k == 0:
        doc.top.blocks.append(block)
    else:
        parent = items[k - 1]
        parent[parent["type"]].setdefault("children", []).append(block)
    items.append(block)


def _leaf(parser):
    def handler(doc, raw, ln):
        block, doc.i = parser(doc.lines, ln - 1, doc.base_dir)
        doc.add(block)

    return handler


def _leading_spaces(doc, raw, ln):
    raise ParseError(ln, "line starts with spaces (use tabs for bullet nesting)")


def _unsupported(doc, raw, ln):
    raise ParseError(ln, f"unsupported block syntax: {raw[:20]!r}")


def _paragraph(doc, raw, ln):
    doc.add(_block("paragraph", to_rich_text(parse_inline(raw, ln), ln)))


# (does the non-blank line start this syntax?, handler(doc, raw, ln)); the first match wins,
# a line nothing matches is a paragraph
LINE_SYNTAX = [
    *((lambda raw, t=tag: raw.startswith((f"<{t}", f"</{t}")), _container(tag)) for tag in CONTAINERS),
    (lambda raw: raw.startswith(("\t", "- ")) or raw == "-" or re.match(r"\d+\. ", raw), _list_item),
    (lambda raw: raw[0] == " ", _leading_spaces),
    *((starts, _leaf(parser)) for starts, parser in LEAF_BLOCKS),
    (lambda raw: raw.startswith(("#", ">", "|", "---")) or re.match(r"\d+\) ", raw), _unsupported),
]


def _prune(blocks):
    for b in blocks:
        body = b[b["type"]]
        if "children" in body:
            if body["children"]:
                _prune(body["children"])
            else:
                del body["children"]


def parse(text, base_dir=None):
    """Parse Notion-flavored Markdown text into a list of top-level Notion block dicts.

    base_dir: directory that relative image paths are resolved against."""
    doc = _Doc(text, base_dir)
    while doc.i < len(doc.lines):
        raw = doc.lines[doc.i]
        ln = doc.i + 1
        doc.i += 1
        if not raw.strip():
            continue
        handler = next((h for starts, h in LINE_SYNTAX if starts(raw)), _paragraph)
        handler(doc, raw, ln)
    if len(doc.stack) > 1:
        tag = doc.top.tag
        raise ParseError(len(doc.lines), f"<{tag}> without closing </{tag}>")
    _prune(doc.root)
    return doc.root


# ------------------------------------------------------------------ stats


def children_of(b):
    return b[b["type"]].get("children", [])


def depth(b):
    kids = children_of(b)
    return 1 + (max(depth(k) for k in kids) if kids else 0)


def count(b):
    return 1 + sum(count(k) for k in children_of(b))


def walk(blocks):
    for b in blocks:
        yield b
        yield from walk(children_of(b))

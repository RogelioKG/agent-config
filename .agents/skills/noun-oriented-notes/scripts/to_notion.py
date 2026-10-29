#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""noun-oriented Markdown 筆記 → Notion-flavored Markdown。

用法：
  uv run scripts/to_notion.py convert <notes.md> -o <輸出檔案>
  uv run scripts/to_notion.py verify <notes.md> <notion-fetch.txt | transcript.jsonl> [-o <快照路徑>]

convert：先驗證輸入 (縮排、$ 成對、<u> / == 成對、括號不放在標記內、不用全形括號 / 斜線、不用 `；` 串接)，
         錯了印行號並以非 0 結束；名詞的 **說明** 底下沒有 <u> 定義標記只警告。
         通過後輸出單一 Notion-flavored Markdown 檔 (可用 notionkit 的 notion-append 一次寫入)。
verify：convert 的結果與 Notion fetch 結果各自正規化成「每個可見字元 + 樣式 (toggle 層級 / heading、顏色、底線、粗體)」
        再逐字比；數學式當一個單位，空白、跳脫、拆開的 span、粗體與顏色的巢狀順序、fetch 外框都吸收。
        連結逐字比「有沒有連結、指向哪裡」：網址先正規化 (見 norm_url：Notion 連結比 page id + block id，其他網址比正規化後的 URL)。
        編號項目和 bullet 是不同種類的區塊，分得出來。
        表格逐列比 (儲存格用 | 隔開)、code block 逐字比 (含空白，行尾空白除外)、圖片比簡述與來源 (見 image_source：上傳的檔案比檔名，網址比正規化後的 URL)。
        來源是 transcript (第一行是 JSON 物件，副檔名不拘) 時取最後一次 notion-fetch；-o 把取出的 Notion 文字存成快照。
        目標原本就有內容時，筆記要剛好是 Notion 的最後一段；前面多的區塊不比對，但會印出塊數。

角色 (依 references/format.md，由所在位置決定)：
  頂層粗體         分類   toggle heading 3，orange
  分類底下的分組   分組   toggle，粗體 yellow   (子項全是名詞者；名詞位置的粗體項沒有 **說明** 就驗證報錯)
  名詞             名詞   (第一個子項是 **說明**，略過開頭的 🎞️ / 🖼️) toggle，粗體 blue，括號別名粗體 gray
  名詞底下的粗體   說明 / 子分類 toggle，粗體 gray
  🔗 🎞️ 🖼️         頂層是 toggle heading 3，其餘是 toggle，粗體、預設色

編號清單：標籤底下的並列內容有先後順序時，用 `1.` `2.` 取代 `-`，縮排與 bullet 相同，可以有子項、可與 bullet 混用；
  編號項目永遠只是內容 (不是分類 / 名詞 / 說明，也不算名詞開頭的影片、圖片)，輸出 `1. ` (序號由 Notion 自動編)。

整塊的元素 (縮排位置同 bullet 的子項，只能放在分類 / 分組 / 名詞 / 子分類底下，自己不能有子項)：
  表格             Markdown pipe table → Notion table，第一列是 column header
  樹狀圖           fenced code (```，不寫語言) → code block (plain text)，內容逐字保留
  圖片             `![簡述](來源)`：URL 或存在的本機檔 (相對路徑以筆記所在目錄為準) → image block，
                   連續的圖包進一個 🖼️ toggle；本機檔不存在 → 一行「待補：檔名」
新增一種元素：在 LEAF 加一筆 (start / read / emit)，在 verify 的 BLOCK_READERS 加一個 reader。
"""
import argparse
import difflib
import html
import json
import os
import re
import sys
from urllib.parse import parse_qs, unquote, urlsplit
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

MEDIA = ("🔗", "🎞️", "🖼️")


class Node:
    def __init__(self, text: str, level: int, lineno: int):
        self.text, self.level, self.lineno = text, level, lineno
        self.children: list["Node"] = []
        self.kind = "bullet"  # bullet，或 LEAF 的鍵 (table / code / image)
        self.data: dict = {}  # LEAF 元素讀進來的內容
        self.ordered = False  # 編號項目 (`1. `)：角色永遠是 bullet
        self.role = "bullet"  # category / group / name / gray / media / bullet / LEAF 的鍵

    @property
    def bold(self) -> bool:
        return not self.ordered and bool(re.fullmatch(r"\*\*(.+)\*\*", self.text))

    @property
    def title(self) -> str:
        m = re.fullmatch(r"\*\*(.+)\*\*", self.text)
        return m.group(1) if m else self.text


class ConvertError(Exception):
    pass


# ---------- 整塊的元素 (表格、樹狀圖、圖片) ----------

@dataclass
class Leaf:
    """一種整塊的元素。read 讀進 node.data 並回傳下一行的索引，emit 輸出 nfm 行。"""

    label: str
    start: re.Pattern  # 縮排之後的第一行
    read: Callable  # (node, lines, i, indent, errors, base) -> next i
    emit: Callable  # (node) -> list[str]
    group: str | None = None  # 非 None：連續同種的元素包進一個以此為標題的 toggle (頂層是 heading 3)


def split_row(s: str) -> list[str]:
    store: list[str] = []
    cells = re.split(r"(?<!\\)\|", protect(s, store))[1:-1]
    return [restore(c, store).strip().replace("\\|", "|") for c in cells]


def read_table(node: "Node", lines: list[str], i: int, indent: int, errors: list[str], base: Path) -> int:
    rows: list[tuple[int, list[str]]] = []
    j = i
    while j < len(lines) and lines[j].strip().startswith("|"):
        raw = lines[j]
        if len(raw) - len(raw.lstrip(" ")) != indent:
            errors.append(f"{j + 1}: 表格各列的縮排要一致")
        elif not raw.rstrip().endswith("|"):
            errors.append(f"{j + 1}: 表格列要以 | 結尾")
        else:
            rows.append((j + 1, split_row(raw.strip())))
        j += 1
    if len(rows) < 2 or not all(re.fullmatch(r":?-{3,}:?", c) for c in rows[1][1]):
        errors.append(f"{i + 1}: 表格第 2 列要是 `| --- | --- |` 分隔列")
        return j
    for ln, cells in rows:
        if len(cells) != len(rows[0][1]):
            errors.append(f"{ln}: 表格這一列有 {len(cells)} 欄，標題列有 {len(rows[0][1])} 欄")
    for ln, cells in rows[:1] + rows[2:]:
        for c in cells:
            validate_inline(c, ln, errors)
    node.data = {"rows": [r for k, (_, r) in enumerate(rows) if k != 1]}
    return j


def emit_table(n: "Node") -> list[str]:
    out = ['<table header-row="true">']
    for row in n.data["rows"]:
        out.append("\t<tr>")
        out.extend(f"\t\t<td>{inline(c)}</td>" for c in row)
        out.append("\t</tr>")
    return out + ["</table>"]


def read_code(node: "Node", lines: list[str], i: int, indent: int, errors: list[str], base: Path) -> int:
    info = lines[i].strip()[3:].strip()
    j = i + 1
    body: list[str] = []
    while j < len(lines) and lines[j].strip() != "```":
        line = lines[j]
        body.append(line[min(indent, len(line) - len(line.lstrip(" "))):])
        j += 1
    if j >= len(lines):
        errors.append(f"{i + 1}: code fence 沒有結尾的 ```")
    elif info or not "".join(body).strip():
        errors.append(f"{i + 1}: 樹狀圖的 code fence 不寫語言 (只寫三個反引號)，內容不能是空的")
    else:
        node.data = {"lang": info or "plain text", "code": "\n".join(body)}
    return j + 1


def emit_code(n: "Node") -> list[str]:
    return ["```" + n.data["lang"], *n.data["code"].split("\n"), "```"]


IMAGE = re.compile(r"!\[([^\]]*)\]\(([^)\s\"]+)\)")


def read_image(node: "Node", lines: list[str], i: int, indent: int, errors: list[str], base: Path) -> int:
    m = IMAGE.fullmatch(lines[i].strip())
    if not m:
        errors.append(f"{i + 1}: 圖片要單獨一行，寫成 `![簡述](來源)`")
        return i + 1
    alt, src = m.groups()
    validate_inline(alt, i + 1, errors)
    if not re.match(r"https?://", src):
        path = Path(os.path.abspath(Path(src) if os.path.isabs(src) else base / src))
        node.data = {"alt": alt, "name": path.name, "source": str(path) if path.is_file() else None}
        if not path.is_file():
            validate_inline(f"待補：{path.name}", i + 1, errors)  # 這一行會原樣寫進 Notion
    else:
        node.data = {"alt": alt, "name": src.rsplit("/", 1)[-1], "source": src}
    return i + 1


def emit_image(n: "Node") -> list[str]:
    d = n.data
    return [f'<image source="{d["source"]}">{d["alt"]}</image>'] if d["source"] else [f"待補：{d['name']}"]


LEAF: dict[str, Leaf] = {
    "table": Leaf("表格", re.compile(r"\|"), read_table, emit_table),
    "code": Leaf("樹狀圖 (code block)", re.compile(r"```"), read_code, emit_code),
    "image": Leaf("圖片", re.compile(r"!\["), read_image, emit_image, group="🖼️"),
}


# ---------- 解析與驗證 ----------

def parse(md: str, base: Path) -> tuple[list[Node], list[str]]:
    errors: list[str] = []
    roots: list[Node] = []
    stack: list[Node] = []
    prev_level = -1
    lines = md.split("\n")
    i = 0
    while i < len(lines):
        raw, lineno = lines[i], i + 1
        if not raw.strip():
            i += 1
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        kind = next((k for k, spec in LEAF.items() if spec.start.match(raw, indent)), None)
        if kind:
            node = Node("", indent // 4, lineno)
            node.kind = kind
            i = LEAF[kind].read(node, lines, i, indent, errors, base)
        else:
            i += 1
            m = re.match(r"^( *)(\t*)(- |\d+\. )(.*)$", raw)
            if not m or m.group(2) or (" " in raw[:indent] and raw.lstrip(" ").startswith("\t")):
                errors.append(f"{lineno}: 不是 `- ` / `1. ` 開頭的項目，或縮排含 tab：{raw[:60]}")
                continue
            node = Node(m.group(4).rstrip(), indent // 4, lineno)
            node.ordered = m.group(3) != "- "
        if indent % 4:
            errors.append(f"{lineno}: 縮排 {indent} 格不是 4 的倍數")
            continue
        level = indent // 4
        if level > prev_level + 1:
            errors.append(f"{lineno}: 縮排一次跳 {level - prev_level} 層 (上一行是第 {prev_level} 層)")
            continue
        prev_level = level
        while len(stack) > level:
            stack.pop()
        if stack and stack[-1].kind != "bullet":
            errors.append(f"{lineno}: {LEAF[stack[-1].kind].label}底下不能再放內容")
            continue
        (stack[-1].children if stack else roots).append(node)
        stack.append(node)
    return roots, errors


PH = "\x00{}\x00"


def protect(text: str, store: list[str]) -> str:
    """把 inline code、連結、網址、數學式換成佔位符。"""

    def put(m: re.Match) -> str:
        store.append(m.group(0))
        return PH.format(len(store) - 1)

    for pat in (r"`[^`]*`", r"\[[^\]]*\]\([^)]*\)", r"https?://[^\s)]+", r"\$\$.+?\$\$", r"\$[^$]+?\$"):
        text = re.sub(pat, put, text)
    return text


def restore(text: str, store: list[str]) -> str:
    # 佔位符之間不會巢狀，一次還原即可
    return re.sub(r"\x00(\d+)\x00", lambda m: store[int(m.group(1))], text)


def validate_inline(text: str, lineno: int, errors: list[str]) -> None:
    store: list[str] = []
    s = protect(text, store)
    for item in store:
        m = re.fullmatch(r"\[([^\]]*)\]\(([^)]*)\)", item)
        if m and (not m.group(1).strip() or not re.match(r"(https?://|mailto:)\S+$", m.group(2))):
            errors.append(f"{lineno}: 連結寫成 `[文字](網址)`，文字不能空、網址要 http(s):// 或 mailto: 開頭：{item[:60]}")
    if any(item.startswith("$$") for item in store):
        errors.append(f"{lineno}: 行內不能用 `$$`，改用 `$...$`")
    # 以下三項 Notion 寫入端 (nfm) 不接受，先在這裡擋
    if re.search(r"\\(?![!-/:-@\[-`{-~])", s):
        errors.append(f"{lineno}: 數學式與 code 以外的 `\\` 只能用來跳脫標點 (例：`\\*`)")
    if "*" in re.sub(r"\*\*|\\\*", "", s):
        errors.append(f"{lineno}: 單獨的 `*` 要寫成 `\\*` (粗體用成對的 `**`)")
    if re.search(r"<(?!/?u>)[A-Za-z/]", s):
        errors.append(f"{lineno}: `<` 後面接字母會被當成標籤，只能用 <u> / </u>；比較大小 (例：a<b) 寫在數學式裡")
    if "`" in s:
        errors.append(f"{lineno}: 反引號不成對")
    if "$" in s:
        errors.append(f"{lineno}: `$` 不成對")
    opens, closes = s.count("<u>"), s.count("</u>")
    if opens != closes or not re.fullmatch(r"(?:[^<]|<(?!/?u>))*(?:<u>(?:[^<]|<(?!/?u>))*</u>(?:[^<]|<(?!/?u>))*)*", s):
        errors.append(f"{lineno}: <u> / </u> 不成對")
    if s.count("==") % 2:
        errors.append(f"{lineno}: `==` 不成對")
    for pat, name in ((r"<u>(.*?)</u>", "<u>"), (r"==(.*?)==", "==")):
        for seg in re.findall(pat, s):
            if "(" in seg or ")" in seg:
                errors.append(f"{lineno}: 括號放在 {name} 標記內，應放標記外：{restore(seg, store)[:50]}")
    for ch, name in (("（", "（"), ("）", "）")):
        if ch in s:
            errors.append(f"{lineno}: 不用全形括號 `{name}`，改用半形 `()`")
    if "／" in s:
        errors.append(f"{lineno}: 不用全形斜線 `／`，改用半形 ` / `")
    if "；" in s:
        errors.append(f"{lineno}: 不用 `；` 串接並列內容，標籤那行只寫標籤，每件事各成一個子 bullet")
    depth = 0
    for ch in s:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth < 0:
                break
    if depth != 0:
        errors.append(f"{lineno}: 括號不成對")


def walk(nodes: list[Node]):
    for n in nodes:
        yield n
        yield from walk(n.children)


# ---------- 角色 ----------

def is_media(n: Node) -> bool:
    return not n.ordered and (n.text in MEDIA or (n.bold and n.title in MEDIA))


def is_aside(n: Node) -> bool:
    """名詞開頭可以先放影片、示意圖，不影響名詞的判斷。"""
    return is_media(n) or n.kind == "image"


def is_name(n: Node) -> bool:
    """名詞：粗體，且 (略過開頭的 🎞️ / 🖼️ / 圖片後) 第一個子項是 **說明**。"""
    if not n.bold or is_media(n):
        return False
    kids = [c for c in n.children if not is_aside(c)]
    return bool(kids) and not kids[0].ordered and kids[0].text == "**說明**"


def assign(n: Node, parent_role: str | None, errors: list[str], warns: list[str]) -> None:
    if n.kind != "bullet":
        n.role = n.kind
        if parent_role not in ("category", "group", "name", "gray") and not (parent_role is None and LEAF[n.kind].group):
            errors.append(f"{n.lineno}: {LEAF[n.kind].label}只能放在分類、分組、名詞、子分類底下 (頂層只有圖片可以)")
        return
    if is_media(n):
        n.role = "media"
    elif not n.bold:
        n.role = "bullet"
    elif parent_role is None:
        n.role = "category"
    elif parent_role == "name":
        n.role = "gray"
    else:  # category / group / gray 底下
        bold_kids = [c for c in n.children if c.bold and not is_media(c)]
        if is_name(n):
            n.role = "name"
        elif parent_role == "category" and bold_kids and all(is_name(c) for c in bold_kids):
            n.role = "group"
        else:
            n.role = "name"
            errors.append(f"{n.lineno}: 名詞 `{n.title}` 的第一個子項必須是 `**說明**`")
    if n.role == "name":
        t = re.sub(r"\$[^$]*\$|`[^`]*`", "", n.title)
        if "$" not in n.title and not re.search(r"[A-Za-z]", t):
            warns.append(f"{n.lineno}: 名詞 `{n.title}` 是純中文，名詞標題應用英文術語")
    elif n.role in ("category", "group", "gray"):
        t = re.sub(r"\$[^$]*\$|`[^`]*`", "", n.title)
        if re.search(r"[A-Za-z]", t):
            warns.append(f"{n.lineno}: {n.role} `{n.title}` 含英文字，分類 / 分組 / 子分類應用中文短詞")
    if n.role == "name":
        desc = next((c for c in n.children if not c.ordered and c.text == "**說明**"), None)
        if desc and not any("<u>" in d.text for d in walk([desc])):
            warns.append(f"{n.lineno}: 名詞 `{n.title}` 的說明底下沒有 <u> 定義標記")
    for c in n.children:
        assign(c, n.role, errors, warns)


# ---------- 輸出 ----------

def inline(text: str) -> str:
    store: list[str] = []
    s = protect(text, store)
    out, depth = [], 0
    for ch in s:
        if ch == "(":
            if depth == 0:
                out.append('<span color="gray">')
            depth += 1
        out.append(ch)
        if ch == ")":
            depth -= 1
            if depth == 0:
                out.append("</span>")
    s = "".join(out)
    s = s.replace("<u>", '<span color="red"><u>').replace("</u>", "</u></span>")
    s = re.sub(r"==(.*?)==", r'<span color="pink"><u>\1</u></span>', s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    return restore(s, store)


def bold_title(title: str, color: str | None, alias: bool) -> str:
    def wrap(t: str, c: str | None) -> str:
        return f'<span color="{c}"><b>{t}</b></span>' if c else f"<b>{t}</b>"

    if not alias:
        return wrap(title, color)
    store: list[str] = []
    s = protect(title, store)
    m = re.fullmatch(r"(.*?\S)\s+(\(.*\))", s)
    if not m:
        return wrap(title, color)
    return wrap(restore(m.group(1), store), color) + " " + wrap(restore(m.group(2), store), "gray")


def render_children(nodes: list[Node], top: bool = False) -> list[str]:
    """逐個輸出；連續同種、有 group 的元素 (圖片) 包進同一個 toggle，種類依兄弟規則 (頂層 heading 3，其餘 toggle)。"""
    lines: list[str] = []
    i = 0
    while i < len(nodes):
        spec = LEAF.get(nodes[i].kind)
        if spec and spec.group:
            j = i
            while j < len(nodes) and nodes[j].kind == nodes[i].kind:
                j += 1
            lines += ['<toggle heading="h3">' if top else "<toggle>", f"<b>{spec.group}</b>", ""]
            for x in nodes[i:j]:
                lines += spec.emit(x)
            lines.append("</toggle>")
            i = j
        else:
            lines.extend(render(nodes[i], top))
            i += 1
    return lines


def render(n: Node, top: bool = False) -> list[str]:
    if n.kind != "bullet":
        return LEAF[n.kind].emit(n)
    if n.role == "bullet":
        return [bullet(n, 0)]
    if n.role == "media":
        head = '<toggle heading="h3">' if top else "<toggle>"
        label = n.title if n.bold else n.text
        title = f"<b>{label}</b>"
    elif n.role == "category":
        head, title = '<toggle heading="h3">', bold_title(n.title, "orange", False)
    elif n.role == "group":
        head, title = "<toggle>", bold_title(n.title, "yellow", False)
    elif n.role == "name":
        head, title = "<toggle>", bold_title(n.title, "blue", True)
    else:
        head, title = "<toggle>", bold_title(n.title, "gray", False)
    return [head, title, "", *render_children(n.children), "</toggle>"]


def bullet(n: Node, depth: int) -> str:
    text = n.text
    if re.fullmatch(r"https?://\S+", text):
        text = f"[{text}]({text})"
    else:
        text = inline(text)
    out = "\t" * depth + ("1. " if n.ordered else "- ") + text
    for c in n.children:
        out += "\n" + bullet(c, depth + 1)
    return out


def analyze(md: str, base: Path) -> tuple[list[Node], list[str], list[str]]:
    """解析並驗證，回傳 (節點, 錯誤, 警告)；base 是筆記所在目錄 (圖片的相對路徑以它為準)。"""
    roots, errors = parse(md, base)
    for n in walk(roots):
        validate_inline(n.text, n.lineno, errors)
    warns: list[str] = []
    if not errors:
        for r in roots:
            assign(r, None, errors, warns)
            if r.role == "bullet":
                errors.append(f"{r.lineno}: 頂層必須是粗體分類或 🔗 / 🎞️ / 🖼️")
    return roots, errors, warns


def load_notes(path: str) -> tuple[list[Node], list[str]]:
    notes = Path(path)
    roots, errors, warns = analyze(notes.read_text(), notes.resolve().parent)
    for w in warns:
        print(f"警告 行 {w}", file=sys.stderr)
    return roots, errors


def to_text(roots: list[Node]) -> str:
    return "\n".join(render_children(roots, top=True)) + "\n"


def cmd_convert(args: argparse.Namespace) -> int:
    roots, errors = load_notes(args.notes)
    if errors:
        print(f"驗證失敗 ({len(errors)} 項)：", file=sys.stderr)
        for e in errors:
            print("  行", e, file=sys.stderr)
        return 1
    text = to_text(roots)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text)
    print(f"驗證通過，已輸出 {out} (toggle {len(re.findall(r'^<toggle', text, re.M))})")
    return 0


# ---------- verify ----------

def fetch_results(transcript: str) -> list[str]:
    """transcript 內所有 notion-fetch 結果文字 (結果太大只剩 tool-results 路徑時改讀該檔)。"""
    uses: dict[str, str] = {}
    out: list[str] = []
    for line in Path(transcript).read_text().splitlines():
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        content = d.get("message", {}).get("content")
        if not isinstance(content, list):
            continue
        for b in content:
            if b.get("type") == "tool_use":
                uses[b["id"]] = b["name"]
            elif b.get("type") == "tool_result" and "notion-fetch" in uses.get(b["tool_use_id"], ""):
                c = b["content"]
                s = "".join(x.get("text", "") for x in c) if isinstance(c, list) else c
                m = re.search(r"(/\S+tool-results/\S+\.txt)", s)
                if m and not s.lstrip().startswith("{"):
                    s = Path(m.group(1)).read_text()
                out.append(s)
    return out


def unwrap_text(s: str) -> str:
    """JSON {"text": …} 取出 text；其餘原樣。"""
    if s.lstrip().startswith("{"):
        try:
            return json.loads(s)["text"]
        except (json.JSONDecodeError, KeyError, TypeError):
            pass
    return s


def is_transcript(path: str) -> bool:
    """第一行是 JSON 物件、又不是 fetch 結果 ({"text": …}) 就是 transcript (副檔名不一定是 .jsonl)。"""
    with open(path) as f:
        first = f.readline()
    try:
        d = json.loads(first)
    except json.JSONDecodeError:
        return False
    return isinstance(d, dict) and "text" not in d


def load_source(path: str) -> str:
    if is_transcript(path):
        results = fetch_results(path)
        if not results:
            raise SystemExit("transcript 裡沒有 notion-fetch 結果")
        return unwrap_text(results[-1])
    return unwrap_text(Path(path).read_text())


def strip_frame(t: str) -> str:
    m = re.search(r"<content>\n?(.*)</content>", t, re.S)
    return m.group(1) if m else t


TOKEN = re.compile(
    r'(?P<open><span color="(?P<color>\w+)">|<b>|<u>)'
    r"|(?P<close></span>|</b>|</u>)"
    r"|(?P<math>\$\$.+?\$\$|\$[^$]+?\$)"
    r"|(?P<code>`[^`]*`)"
    r"|(?P<link>\[(?P<ltext>[^\]]*)\]\((?P<lurl>[^)]*)\))"
    r"|(?P<ignore></?code>)"
    r"|(?P<esc>\\[\\`*_{}\[\]()#+\-.!~|<>$^])"
)


# --- 連結網址的正規化：fetch 可能改寫網址 (host、/p/ 路徑、?pvs=、id 有無連字號)，比對前都經過這裡；校正集中改這一處 ---

NOTION_HOSTS = {"notion.so", "www.notion.so", "notion.com", "www.notion.com", "app.notion.com"}


def hex_id(s: str) -> str | None:
    """字串結尾的 32 位 hex id (連字號有無都算)，沒有就 None。"""
    m = re.search(r"[0-9a-f]{32}$", s.replace("-", "").strip().lower())
    return m.group(0) if m else None


def norm_url(url: str) -> str:
    """可比較的連結目標：Notion 連結 -> `notion:<page id>#<block id>`；其他 -> 小寫 scheme / host、去尾端 / 的 URL；相對的 `/<id>` 視為 Notion。"""
    url = url.strip()
    parts = urlsplit(url)
    host = (parts.hostname or "").lower()
    if host in NOTION_HOSTS or (not parts.scheme and url.startswith("/")):
        page, block = hex_id(parts.path.rstrip("/")), hex_id(parts.fragment)
        if page or block:
            return f"notion:{page or ''}#{block or ''}"
    if parts.scheme in ("http", "https"):
        port = f":{parts.port}" if parts.port else ""
        return f"{parts.scheme}://{host}{port}{parts.path.rstrip('/')}" + (f"?{parts.query}" if parts.query else "") + (f"#{parts.fragment}" if parts.fragment else "")
    return url


def scan_inline(s: str, stack: list[tuple[str, str | None]], out: list) -> None:
    """把一行行內文字攤成 [(可見單位, (顏色, 底線, 粗體, 連結目標))]；數學式是一個單位，空白略過，跳脫吸收，連結目標用 norm_url 正規化。"""

    def style() -> tuple:
        color = next((c for k, c in reversed(stack) if k == "span" and c), None)
        link = next((v for k, v in reversed(stack) if k == "a"), None)
        return (color, any(k == "u" for k, _ in stack), any(k == "b" for k, _ in stack), link)

    pos = 0
    while pos < len(s):
        m = TOKEN.match(s, pos)
        if not m:
            ch = s[pos]
            pos += 1
            if not ch.isspace():
                out.append((ch, style()))
            continue
        pos = m.end()
        if m.group("open"):
            tag = m.group("open")
            stack.append(("span", m.group("color")) if tag.startswith("<span") else (tag[1], None))
        elif m.group("close"):
            tag = m.group("close")
            want = "span" if tag == "</span>" else tag[2]
            for i in range(len(stack) - 1, -1, -1):
                if stack[i][0] == want:
                    del stack[i]
                    break
        elif m.group("ignore"):
            pass
        elif m.group("math"):
            out.append((re.sub(r"\s+", "", m.group("math")), style()))
        elif m.group("code"):
            for ch in m.group("code")[1:-1]:  # 反引號與 <code> 標籤都不算可見字元
                if not ch.isspace():
                    out.append((ch, style()))
        elif m.group("link"):
            stack.append(("a", norm_url(m.group("lurl"))))
            scan_inline(m.group("ltext"), stack, out)
            stack.pop()
        else:
            out.append((m.group("esc")[1], style()))


# --- 整塊元素的 reader：讀 fetch 的格式都集中在這裡 (表格、code、圖片的各種寫法)；新增一種元素加一筆 ---
# reader(lines, i) -> (下一行索引, [(種類, h, 單位序列), …])；一個元素可以拆成多塊 (表格一列一塊)

PLAIN = (None, False, False, None)
CELL_SEP = ("|", PLAIN)


def gather(lines: list[str], i: int, end: str) -> tuple[int, str]:
    """從第 i 行讀到含 end 的那一行 (沒有就讀到最後)，回傳 (下一行索引, 合併文字)。"""
    j = i
    while j < len(lines) - 1 and not re.search(end, lines[j]):
        j += 1
    return j + 1, "\n".join(lines[i:j + 1])


def inline_seq(s: str) -> list:
    seq: list = []
    scan_inline(re.sub(r"<br\s*/?>", " ", s), [], seq)
    return seq


def read_pipe_table_block(lines: list[str], i: int) -> tuple[int, list]:
    """fetch 也可能把表格寫成 Markdown pipe table (第一列是標題列)。"""
    j = i
    while j < len(lines) and lines[j].strip().startswith("|"):
        j += 1
    rows = [split_row(l.strip()) for l in lines[i:j]]
    out = []
    for k, row in enumerate(r for r in rows if not all(re.fullmatch(r":?-{3,}:?", c) for c in r)):
        seq: list = []
        for c, cell in enumerate(row):
            seq += ([CELL_SEP] if c else []) + inline_seq(cell)
        out.append(("row", "header" if k == 0 else "", seq))
    return j, out


def read_table_block(lines: list[str], i: int) -> tuple[int, list]:
    nxt, s = gather(lines, i, r"</table>")
    header = bool(re.search(r'<table\b[^>]*\bheader-row="?true', s))
    out = []
    for k, row in enumerate(re.findall(r"<tr\b[^>]*>(.*?)</tr>", s, re.S)):
        seq: list = []
        for c, cell in enumerate(re.findall(r"<t[dh]\b[^>]*>(.*?)</t[dh]>", row, re.S)):
            seq += ([CELL_SEP] if c else []) + inline_seq(cell)
        out.append(("row", "header" if header and k == 0 else "", seq))
    return nxt, out


def read_code_block(lines: list[str], i: int) -> tuple[int, list]:
    indent = lines[i][: len(lines[i]) - len(lines[i].lstrip())]
    lang = lines[i].strip()[3:].strip().lower()
    j, body = i + 1, []
    while j < len(lines) and lines[j].strip() != "```":
        body.append((lines[j][len(indent):] if lines[j].startswith(indent) else lines[j]).rstrip())
        j += 1
    code = "\n".join(body).rstrip("\n")
    return j + 1, [("code", "plain text" if lang in ("", "text", "txt", "plaintext") else lang, [(ch, PLAIN) for ch in code])]


def image_source(src: str) -> str:
    """可比較的圖片來源：上傳的檔案 (本機路徑、帶 `name=` 的 Notion 檔案網址) -> `檔案:<檔名>`；網址 -> norm_url。"""
    src = html.unescape(src.strip())
    parts = urlsplit(src)
    name = parse_qs(parts.query).get("name")
    if name:
        return f"檔案:{name[0]}"
    if parts.scheme in ("http", "https"):
        return norm_url(src)
    return f"檔案:{unquote(parts.path).rsplit('/', 1)[-1]}"


def read_image_block(lines: list[str], i: int) -> tuple[int, list]:
    nxt, s = gather(lines, i, r"</image>|/>" if lines[i].lstrip().startswith("<image") else r"\)")
    m = re.search(r"<image\b([^>]*?)(?:/>|>(.*?)</image>)", s, re.S)
    if m:
        src = re.search(r'source="([^"]*)"', m.group(1))
        alt, src = m.group(2) or "", src.group(1) if src else ""
    else:
        m = re.search(r"!\[(.*?)\]\(([^)\s]*)", s, re.S)
        alt, src = (m.group(1), m.group(2)) if m else ("", "")
    return nxt, [("image", image_source(src), inline_seq(alt))]


BLOCK_READERS = [
    (re.compile(r"\s*<table\b"), read_table_block),
    (re.compile(r"\s*\|"), read_pipe_table_block),
    (re.compile(r"\s*```"), read_code_block),
    (re.compile(r"\s*(<image\b|!\[)"), read_image_block),
]


def normalize(text: str) -> list[dict]:
    """攤平成區塊序列：toggle 標題、bullet、表格列、code、圖片各一塊，帶 (種類、toggle 層級、heading、bullet 縮排、單位序列)。"""
    text = strip_frame(text)
    blocks: list[dict] = []
    stack: list[dict] = []
    expect = False

    def add(kind: str, seq: list, bdepth: int = 0, h: str = "") -> None:
        path = " > ".join(x["raw"] or "?" for x in stack) if stack else "(最外層)"
        h = stack[-1]["h"] if stack and kind == "title" else h
        blocks.append({"kind": kind, "tdepth": len(stack), "h": h, "bdepth": bdepth, "seq": seq, "path": path})

    lines = text.split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]
        i += 1
        s = line.strip()
        if not s:
            continue
        m = re.fullmatch(r'<toggle(?: heading="(\w+)")?>', s)
        if m:
            stack.append({"h": m.group(1) or "toggle", "seq": [], "raw": ""})
            expect = True
        elif s == "</toggle>":
            if not stack:
                add("error", [(c, PLAIN) for c in "多餘的 </toggle>" if not c.isspace()])
            else:
                stack.pop()
            expect = False
        elif expect:
            seq: list = []
            scan_inline(s, [], seq)
            stack[-1]["seq"] = seq
            stack[-1]["raw"] = re.sub(r"\s+", " ", re.sub(r"</?(?:b|u|span)(?: [^>]*)?>", "", s)).strip()
            add("title", seq)
            expect = False
        elif reader := next((r for pat, r in BLOCK_READERS if pat.match(line)), None):
            i, parts = reader(lines, i - 1)
            for kind, h, seq in parts:
                add(kind, seq, h=h)
        else:
            m = re.match(r"^([ \t]*)(?:(- ?)|\d+\. )(.*)$", line)
            body, depth = (m.group(3), line[: len(m.group(1))].count("\t") + line[: len(m.group(1))].count(" ") // 2) if m else (s, 0)
            seq = []
            scan_inline(body, [], seq)
            add(("bullet" if m.group(2) else "number") if m else "para", seq, depth)
    if stack:
        add("error", [(c, PLAIN) for c in f"缺少{len(stack)}個</toggle>"])
    return blocks


def bkey(b: dict) -> tuple:
    return (b["kind"], b["tdepth"], b["h"], b["bdepth"], tuple(b["seq"]))


def show(seq: list) -> str:
    """連續同樣式的單位合成一段：[顏色 底線 粗體]「文字」。"""
    if not seq:
        return "(沒有)"
    parts, cur, last = [], "", None
    for u, st in seq:
        if st != last and cur:
            parts.append((last, cur))
            cur = ""
        cur, last = cur + u, st
    parts.append((last, cur))

    def lab(st):
        tags = [t for t, on in ((st[0], st[0]), ("u", st[1]), ("b", st[2]), (f"連結→{st[3]}", st[3])) if on]
        return "[" + " ".join(tags) + "]" if tags else ""

    return "".join(f"{lab(st)}「{t}」" for st, t in parts)


def where(b: dict) -> str:
    kind = {"title": f"toggle 標題 (層 {b['tdepth']}, {b['h']})", "bullet": f"bullet (縮排 {b['bdepth']})", "number": f"編號項目 (縮排 {b['bdepth']})",
            "row": "表格列" + (" (標題列)" if b["h"] else ""), "code": f"code block ({b['h']})", "image": f"圖片 ({b['h']})"}.get(b["kind"], b["kind"])
    return f"{b['path']}  / {kind}"


def diff_blocks(mine: list[dict], theirs: list[dict]) -> list[tuple[str, str, str]]:
    """回傳 [(所在, notes 片段, Notion 片段)]。"""
    diffs: list[tuple[str, str, str]] = []
    sm = difflib.SequenceMatcher(None, [bkey(b) for b in mine], [bkey(b) for b in theirs], autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        pairs = list(zip(range(i1, i2), range(j1, j2)))
        for i, j in pairs:
            a, b = mine[i], theirs[j]
            meta_a, meta_b = (a["kind"], a["tdepth"], a["h"], a["bdepth"]), (b["kind"], b["tdepth"], b["h"], b["bdepth"])
            if meta_a != meta_b:
                diffs.append((where(a), f"{meta_a[0]} 層{meta_a[1]} {meta_a[2]} 縮排{meta_a[3]} {show(a['seq'])}",
                              f"{meta_b[0]} 層{meta_b[1]} {meta_b[2]} 縮排{meta_b[3]} {show(b['seq'])}"))
                continue
            cs = difflib.SequenceMatcher(None, a["seq"], b["seq"], autojunk=False)
            for t, a1, a2, b1, b2 in cs.get_opcodes():
                if t == "equal":
                    continue
                ctx = a["seq"][max(0, a1 - 3):a1]
                diffs.append((where(a), show(ctx + a["seq"][a1:a2]) + ("" if a2 > a1 else " (此處缺少)"),
                              show(ctx + b["seq"][b1:b2]) + ("" if b2 > b1 else " (此處缺少)")))
        for i in range(i1 + len(pairs), i2):
            diffs.append((where(mine[i]), show(mine[i]["seq"]), "(Notion 沒有這一塊)"))
        for j in range(j1 + len(pairs), j2):
            diffs.append((where(theirs[j]), "(notes 沒有這一塊)", show(theirs[j]["seq"])))
    return diffs


def cmd_verify(args: argparse.Namespace) -> int:
    roots, errors = load_notes(args.notes)
    if errors:
        print("notes 驗證失敗：", *errors[:5], sep="\n  行 ")
        return 1
    notion = load_source(args.source)
    if args.output:
        Path(args.output).write_text(notion)
    mine, theirs = normalize(to_text(roots)), normalize(notion)
    stats = f"區塊 {len(mine)}、字元 {sum(len(b['seq']) for b in mine)}"
    extra = len(theirs) - len(mine)
    # append 接在目標的既有內容之後：筆記剛好是 Notion 的最後一段時，前面的視為原有內容，但一定要講出來 (重複寫入也長這樣)
    keys = [bkey(b) for b in mine]
    if extra > 0 and [bkey(b) for b in theirs[extra:]] == keys:
        if extra >= len(mine) and [bkey(b) for b in theirs[extra - len(mine):extra]] == keys:
            print(f"重複寫入：筆記在 Notion 出現了兩次以上 (最後一份之前另有 {extra} 塊)")
            return 1
        print(f"一致 ({stats})，但 Notion 前面另有 {extra} 塊沒比對：確認是目標原有的內容，不是重複寫入")
        return 0
    diffs = diff_blocks(mine, theirs)
    if not diffs:
        print(f"一致 ({stats})")
        return 0
    print(f"不一致，共 {len(diffs)} 處差異" + ("，列前 20 處：" if len(diffs) > 20 else "："))
    for n, (path, a, b) in enumerate(diffs[:20], 1):
        print(f"[{n}] {path}\n    notes ：{a}\n    Notion：{b}")
    return 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("convert")
    c.add_argument("notes")
    c.add_argument("-o", "--output", required=True, help="輸出檔案路徑")
    p = sub.add_parser("verify")
    p.add_argument("notes")
    p.add_argument("source")
    p.add_argument("-o", "--output")
    args = ap.parse_args()
    return cmd_convert(args) if args.cmd == "convert" else cmd_verify(args)


if __name__ == "__main__":
    sys.exit(main())

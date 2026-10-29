"""One-line text for blocks: titles clipped to TITLE_LEN, and outline lines.

Titles come from a table per block shape (type -> function of the type's body);
a type not in the table uses its rich_text. Adding a block type is one entry.
"""

import urllib.parse

TITLE_LEN = 60


def clip(s):
    s = " ".join(s.split())
    return s[:TITLE_LEN] + "…" if len(s) > TITLE_LEN else s


def plain(items):
    """Plain text of a rich_text array, from an API response or built by nfm."""
    out = []
    for r in items or []:
        if "plain_text" in r:
            out.append(r["plain_text"])
        elif r.get("type") == "text":
            out.append(r["text"]["content"])
        elif r.get("type") == "equation":
            out.append(r["equation"]["expression"])
    return "".join(out)


def _rich_text(d):
    return plain(d.get("rich_text"))


def _file_name(d):
    if d.get("name"):
        return d["name"]
    kind = d.get("type")
    url = (d.get(kind) or {}).get("url", "") if kind else ""
    return urllib.parse.unquote(urllib.parse.urlparse(url).path.rsplit("/", 1)[-1])


def _synced(d):
    src = (d.get("synced_from") or {}).get("block_id")
    return f"synced from {src}" if src else "original"


# blocks read from the API
BLOCK_TITLES = {
    **dict.fromkeys(("child_page", "child_database"), lambda d: d.get("title", "")),
    **dict.fromkeys(("image", "file", "pdf", "video", "audio"), lambda d: plain(d.get("caption")) or _file_name(d)),
    **dict.fromkeys(("bookmark", "embed", "link_preview"), lambda d: plain(d.get("caption")) or d.get("url", "")),
    "equation": lambda d: d.get("expression", ""),
    "table_row": lambda d: " / ".join(plain(c) for c in d.get("cells", [])),
    "table": lambda d: f"{d.get('table_width', '?')} columns",
    "link_to_page": lambda d: "-> " + str(d.get(d.get("type", ""), "")),
    "synced_block": _synced,
    "to_do": lambda d: ("[x] " if d.get("checked") else "[ ] ") + _rich_text(d),
    "code": lambda d: f"({d.get('language', '')}) " + _rich_text(d),
}

# blocks built by nfm, not yet written
DRAFT_TITLES = {
    "equation": lambda d: d["expression"],
    "table": lambda d: f"(table, {d['table_width']} columns)",
    "image": lambda d: plain(d.get("caption")) or "(image)",
}


def block_title(b):
    t = b.get("type", "")
    return clip(BLOCK_TITLES.get(t, _rich_text)(b.get(t) or {}))


def draft_title(b):
    t = b["type"]
    return clip(DRAFT_TITLES.get(t, _rich_text)(b[t]))


def page_title(p):
    for prop in (p.get("properties") or {}).values():
        if prop.get("type") == "title":
            return clip(plain(prop.get("title")))
    return ""


def line(b, indent=0, mark=""):
    kids = "has children" if b.get("has_children") else "leaf"
    return f"{'  ' * indent}{mark}{b.get('type', '?')} | {block_title(b)} | {b.get('id')} | {kids}"


def more(n, exact, indent):
    plus = "" if exact else "+"
    return f"{'  ' * indent}… {n}{plus} more sibling(s) omitted"

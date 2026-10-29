from typing import Annotated

from pydantic import Field

from ..client import Client
from ..render import line, more
from .common import BlockId, parse_id


def tree(
    block_id: BlockId,
    depth: Annotated[int, Field(ge=1, le=4, description="Levels below the block to list (default 2, max 4).")] = 2,
    max_children: Annotated[int, Field(ge=1, description="Max children listed per block (default 50).")] = 50,
) -> str:
    """Read-only structure scan of a Notion block or page: an indented outline
    (type | title or first 60 chars | block id | has children/leaf), limited by
    depth and children per level; no full text. Use it first on large blocks,
    then notion-fetch only the subtrees you need. Sub-pages are listed, not expanded.
    """
    bid = parse_id(block_id)
    c = Client()
    root = c.block(bid)
    out = [line(root)]

    def walk(b, level):
        if not b.get("has_children"):
            return
        if level > depth:
            out[-1] += "  (not expanded: depth limit)"
            return
        if level > 1 and b.get("type") in ("child_page", "child_database"):
            out[-1] += "  (sub-page, not expanded)"
            return
        if not c.reads_left():
            out[-1] += "  (not expanded: request budget reached)"
            return
        kids, total, exact = c.children(b["id"], max_children)
        for k in kids:
            out.append(line(k, level))
            walk(k, level + 1)
        if total > len(kids) or not exact:
            out.append(more(total - len(kids), exact, level))

    walk(root, 1)
    return "\n".join(out)

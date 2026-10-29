from typing import Annotated

from pydantic import Field

from ..client import COUNT_CAP, Client
from ..render import block_title, line, page_title
from .common import BlockId, parse_id


def locate(
    block_id: BlockId,
    window: Annotated[int, Field(ge=0, description="Siblings shown before and after the target (default 10).")] = 10,
) -> str:
    """Read-only location of a Notion block: its ancestor chain up to the containing
    page (type | title | id per level) and its sibling list with the target marked
    >>. Use it before editing to see where a block sits; then notion-fetch what you need.
    """
    bid = parse_id(block_id)
    c = Client()
    target = c.block(bid)

    # ancestor chain, nearest first, up to the containing page
    chain = []
    parent = target.get("parent") or {}
    note = ""
    while True:
        ptype = parent.get("type")
        if ptype == "block_id":
            b = c.block(parent["block_id"])
            chain.append(f"{b.get('type')} | {block_title(b)} | {b.get('id')}")
            parent = b.get("parent") or {}
        elif ptype == "page_id":
            p = c.page(parent["page_id"])
            chain.append(f"page | {page_title(p)} | {p.get('id')}")
            break
        else:
            pid = parent.get(ptype) if ptype else None
            note = f"(parent is {ptype or 'unknown'}{' ' + str(pid) if pid else ''})"
            break

    out = ["Ancestors (page first):"]
    for i, a in enumerate(reversed(chain)):
        out.append(f"{'  ' * i}{a}")
    if note:
        out.append(note)
    out.append(f"{'  ' * len(chain)}>> {line(target)}")

    sib_parent = target.get("parent") or {}
    sp_id = sib_parent.get("block_id") or sib_parent.get("page_id")
    out.append("")
    if not sp_id:
        out.append("Siblings: not listed (parent is not a page or block).")
        return "\n".join(out)

    sibs, total, exact = c.children(sp_id, COUNT_CAP)
    idx = next((i for i, s in enumerate(sibs) if s.get("id") == target.get("id")), None)
    plus = "" if exact else "+"
    if idx is None:
        out.append(f"Siblings: {total}{plus} total; target not found in the first {len(sibs)}.")
        return "\n".join(out)
    lo, hi = max(0, idx - window), min(len(sibs), idx + window + 1)
    out.append(f"Siblings: target is #{idx + 1} of {total}{plus}")
    if lo > 0:
        out.append(f"… {lo} earlier sibling(s) omitted")
    for i in range(lo, hi):
        out.append(line(sibs[i], 0, ">> " if i == idx else "   "))
    rest = len(sibs) - hi
    if rest > 0 or not exact:
        out.append(f"… {rest}{plus} later sibling(s) omitted")
    return "\n".join(out)

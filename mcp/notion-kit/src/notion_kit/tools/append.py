import os
from typing import Annotated

from pydantic import Field

from .. import nfm
from ..client import Client
from ..errors import ParseError, ToolError
from ..writer import Writer, local_images, plan_requests
from .common import ID_DESC, parse_id

SHOW_TOP = 50  # new top-level blocks listed in the result


def append(
    block_id: Annotated[str, Field(description=ID_DESC + " Content is appended after this block's last child.")],
    path: Annotated[str, Field(description="Absolute path of the local Markdown file.")],
    dry_run: Annotated[bool, Field(description="Only parse and report counts; do not contact Notion (default false).")] = False,
) -> str:
    """Append a local Notion-flavored Markdown file under a Notion block (after its existing
    children) using the official API. Pass only the file path and block id: the program reads
    the file and writes it itself, so the content never passes through you and is never
    returned; do not read or retype the file. Supported syntax: <toggle> and
    <toggle heading="h1|h2|h3"> ... </toggle> (title on the line after the tag, blank line,
    then children), tab-indented '- ' bullets and '1. ' numbered items, paragraphs, $$ equations, and inline
    <span color>, <b>, <u>, `code`, $math$, [text](url); tables (<table header-row="true"> with one-line
    <tr> / <td>...</td> / </tr>), fenced code blocks, and <image source="url-or-path">caption</image>
    (a local file is uploaded with the File Upload API; relative paths resolve against the file's
    directory). Unsupported syntax fails at parse time with a line number, before anything is written.
    Splits into batches and levels automatically. Returns a summary only: blocks written, requests,
    ids and titles of the new top-level blocks; on failure, the error and the top-level ids already
    created (a retry would duplicate them). Use dry_run=true first to check the file: it only parses
    and reports block counts, max depth and estimated requests, without contacting Notion.
    """
    bid = parse_id(block_id)
    blocks = _load_blocks(path)
    if dry_run:
        return _dry_run_report(blocks)
    c = Client()
    w = Writer(c.append_children, upload=c.upload_file)
    try:
        w.write(bid, blocks, is_top=True)
    except Exception as e:  # any failure must still report what was already written
        msg = e if isinstance(e, ToolError) else f"{type(e).__name__}: {e}"
        out = [f"append FAILED: {msg}", f"stopped while {w.where}"]
        out.append(f"written before failure: {w.blocks} block(s) in {w.requests} request(s); retry would duplicate these")
        out.append(f"top-level blocks already created under {bid}: {len(w.top)}")
        raise ToolError("\n".join(out + _top_lines(w.top)))
    out = [f"OK: wrote {w.blocks} block(s) in {w.requests} request(s) under {bid}", f"top-level new blocks: {len(w.top)}"]
    return "\n".join(out + _top_lines(w.top))


def _top_lines(top):
    out = [f"  {i} | {t}" for i, t in top[:SHOW_TOP]]
    if len(top) > SHOW_TOP:
        out.append(f"  … {len(top) - SHOW_TOP} more")
    return out


def _load_blocks(path):
    if not os.path.isabs(path):
        raise ToolError("path must be an absolute path to a local file")
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except (OSError, UnicodeDecodeError) as e:
        raise ToolError(f"Cannot read {path}: {getattr(e, 'strerror', None) or e}")
    try:
        blocks = nfm.parse(text, base_dir=os.path.dirname(path))
    except ParseError as e:
        raise ToolError(f"{path}:{e.line}: {e.msg}. Nothing was written.")
    if not blocks:
        raise ToolError(f"{path} contains no blocks. Nothing was written.")
    return blocks


def _dry_run_report(blocks):
    types = {}
    for b in nfm.walk(blocks):
        types[b["type"]] = types.get(b["type"], 0) + 1
    inline_eq = sum(
        1
        for b in nfm.walk(blocks)
        for r in b[b["type"]].get("rich_text", [])
        if r["type"] == "equation"
    )
    total = sum(types.values())
    lines = ["Dry run: parsed OK, nothing written (API not contacted).", f"top-level blocks: {len(blocks)}", f"total blocks: {total}"]
    lines.append("by type: " + ", ".join(f"{k}={v}" for k, v in sorted(types.items())))
    lines.append(f"inline equations: {inline_eq}")
    lines.append(f"local images to upload: {len(local_images(blocks))}")
    lines.append(f"max depth: {max(nfm.depth(b) for b in blocks)}")
    lines.append(f"estimated requests: {plan_requests(blocks)}")
    return "\n".join(lines)

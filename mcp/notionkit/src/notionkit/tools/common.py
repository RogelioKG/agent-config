"""Parameter types and input parsing shared by the tools."""

import re
import urllib.parse
from typing import Annotated

from pydantic import Field

from ..errors import ToolError

ID_DESC = "Block or page id: bare id (with or without hyphens) or a Notion URL; a #anchor in the URL is used as the id."

BlockId = Annotated[str, Field(description=ID_DESC)]

_HEX32 = re.compile(r"[0-9a-fA-F]{32}")


def parse_id(raw):
    s = str(raw or "").strip()
    if not s:
        raise ToolError("block_id is required")
    path, _, frag = s.partition("#")
    path, _, query = path.partition("?")
    candidates = []
    if frag:
        candidates.append(frag)
    peek = urllib.parse.parse_qs(query).get("p")
    if peek:
        candidates.append(peek[0])
    candidates.append(path)
    for c in candidates:
        found = _HEX32.findall(c.replace("-", ""))
        if found:
            h = found[-1].lower()
            return f"{h[:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:]}"
    raise ToolError(f"No Notion id found in: {s}")

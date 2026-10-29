"""Plan and perform appends of parsed blocks under a Notion block.

A block whose whole subtree fits in one request (MAX_BATCH, MAX_INLINE_DEPTH) is sent inline;
otherwise it is sent without children and its children are written in later
requests, using the id returned for it as the new target. Blocks of an ATOMIC
type are never split from their children. Local images (nfm marks them with
`_local_path`) are uploaded just before the request that carries them.
"""

import copy

from .errors import AppendError
from .nfm import children_of, count, depth, walk
from .render import draft_title

# limits of one PATCH /blocks/{id}/children request
MAX_BATCH = 100  # blocks
MAX_INLINE_DEPTH = 2  # levels of nesting
# types that must be created together with all their children (a table and its rows)
ATOMIC = {"table"}


def _stripped(b):
    body = {k: v for k, v in b[b["type"]].items() if k != "children"}
    return {**b, b["type"]: body}


def _fits(b):
    return depth(b) <= MAX_INLINE_DEPTH and count(b) <= MAX_BATCH


def local_images(blocks):
    return [b for b in walk(blocks) if b["type"] == "image" and "_local_path" in b["image"]]


def resolve_uploads(payload, upload):
    """Copy of payload with every local image turned into a file_upload reference."""
    payload = copy.deepcopy(payload)
    for b in local_images(payload):
        path = b["image"].pop("_local_path")
        b["image"]["file_upload"] = {"id": upload(path)}
    return payload


class Writer:
    """sender(parent_id, payload) -> list of ids of the created first-level blocks.

    upload(path) -> file upload id, needed only if there are local images."""

    def __init__(self, sender, upload=None):
        self.sender = sender
        self.upload = upload
        self.requests = 0
        self.blocks = 0
        self.top = []  # (id, title) of new blocks directly under the target
        self.where = ""

    def write(self, parent, blocks, is_top=False):
        i = 0
        while i < len(blocks):
            payload, titles, deferred, cost = [], [], [], 0
            while i < len(blocks):
                b = blocks[i]
                whole = _fits(b)
                if not whole and b["type"] in ATOMIC:
                    raise AppendError(f"a {b['type']} block cannot be split across requests ({count(b)} blocks)")
                c = count(b) if whole else 1
                if payload and cost + c > MAX_BATCH:
                    break
                payload.append(b if whole else _stripped(b))
                titles.append(draft_title(b))
                deferred.append(None if whole else b)
                cost += c
                i += 1
            if local_images(payload):
                if not self.upload:
                    raise AppendError("local images need an uploader")
                self.where = f"uploading local image(s) for {len(payload)} block(s) under {parent}"
                payload = resolve_uploads(payload, self.upload)
            self.where = f"appending {len(payload)} block(s) under {parent}"
            ids = self.sender(parent, payload)
            self.requests += 1
            if len(ids) < len(payload):
                raise AppendError(f"Notion returned {len(ids)} ids for {len(payload)} blocks")
            ids = ids[-len(payload):]
            self.blocks += cost
            if is_top:
                self.top.extend(zip(ids, titles))
            for nid, b in zip(ids, deferred):
                if b is not None:
                    self.write(nid, children_of(b))


def plan_requests(blocks):
    """Number of requests needed, without touching the API."""
    counter = iter(range(10**9))

    def fake(parent, payload):
        return [str(next(counter)) for _ in payload]

    w = Writer(fake, upload=lambda path: "planned")
    w.write("root", blocks, is_top=True)
    return w.requests

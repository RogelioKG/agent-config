"""Notion REST API over the stdlib: one generic request with retries, plus the endpoints the tools use."""

import http.client
import json
import mimetypes
import os
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

from . import auth
from .errors import ToolError

API = "https://api.notion.com/v1"
NOTION_VERSION = "2026-03-11"
MAX_READS = 120  # GET requests per client (= per tool call); writes are not limited
COUNT_CAP = 1000  # stop paginating a child list after this many entries
MAX_UPLOAD = 20 * 1024 * 1024  # single-part file upload limit


class Client:
    def __init__(self):
        self.token = auth.token()
        self.reads = 0

    def reads_left(self):
        return self.reads < MAX_READS

    def request(self, method, path, params=None, body=None, *, data=None, content_type=None,
                attempts=3, timeout=30, max_wait=10):
        """One Notion API call returning parsed JSON.

        body is sent as JSON; data as raw bytes with content_type. Retries on 429
        (honoring Retry-After); any other error stops at once. GET requests count
        against MAX_READS."""
        if method == "GET":
            if not self.reads_left():
                raise ToolError("request budget exhausted")
            self.reads += 1
        if body is not None:
            data = json.dumps(body, ensure_ascii=False).encode("utf-8")
            content_type = "application/json"
        url = API + path
        if params:
            url += "?" + urllib.parse.urlencode(params)
        headers = {"Authorization": "Bearer " + self.token, "Notion-Version": NOTION_VERSION}
        if content_type:
            headers["Content-Type"] = content_type
        for attempt in range(attempts):
            req = urllib.request.Request(url, data=data, method=method, headers=headers)
            try:
                with urllib.request.urlopen(req, timeout=timeout) as r:
                    return json.load(r)
            except urllib.error.HTTPError as e:
                if e.code == 429 and attempt < attempts - 1:
                    try:
                        wait = float(e.headers.get("Retry-After", "1"))
                    except ValueError:
                        wait = 1.0
                    time.sleep(min(max(wait, 0.5), max_wait))
                    continue
                try:
                    err = json.load(e)
                    detail = f"{err.get('code', '')}: {err.get('message', '')}"
                except Exception:
                    detail = str(e.reason)
                raise ToolError(f"Notion API {e.code} on {method} {path}: {detail}")
            except urllib.error.URLError as e:
                raise ToolError(f"Network error on {method} {path}: {e.reason}")
            except (OSError, http.client.HTTPException, ValueError) as e:
                # timeout / dropped connection / unreadable body: Notion may or may not have applied the request
                raise ToolError(f"Network error on {method} {path}: {type(e).__name__} {e} (the request may have been applied)")
        raise ToolError(f"Notion API rate limited on {method} {path}")

    def block(self, bid):
        return self.request("GET", f"/blocks/{bid}")

    def page(self, pid):
        return self.request("GET", f"/pages/{pid}")

    def children(self, bid, limit):
        """Return (first `limit` children, total count, count_is_exact)."""
        items, total, cursor = [], 0, None
        while True:
            params = {"page_size": 100}
            if cursor:
                params["start_cursor"] = cursor
            data = self.request("GET", f"/blocks/{bid}/children", params)
            res = data.get("results", [])
            total += len(res)
            room = limit - len(items)
            if room > 0:
                items.extend(res[:room])
            if not data.get("has_more"):
                return items, total, True
            cursor = data.get("next_cursor")
            if total >= COUNT_CAP or not self.reads_left():
                return items, total, False

    def append_children(self, bid, children):
        """Append blocks under bid; return ids of the created first-level blocks."""
        res = self.request("PATCH", f"/blocks/{bid}/children", body={"children": children},
                           attempts=8, timeout=60, max_wait=60)
        return [b["id"] for b in res.get("results", [])]

    def upload_file(self, path):
        """Upload a local image with the File Upload API (single part, up to 20 MB); return the file upload id."""
        name = os.path.basename(path)
        ctype = mimetypes.guess_type(name)[0]
        if not ctype or not ctype.startswith("image/"):
            raise ToolError(f"Cannot upload {name}: not a recognized image type")
        try:
            with open(path, "rb") as f:
                content = f.read()
        except OSError as e:
            raise ToolError(f"Cannot read {path}: {e.strerror}")
        if len(content) > MAX_UPLOAD:
            raise ToolError(f"Cannot upload {name}: {len(content)} bytes exceeds the {MAX_UPLOAD}-byte single-part limit")
        fid = self.request("POST", "/file_uploads", body={"mode": "single_part", "filename": name, "content_type": ctype})["id"]
        boundary = uuid.uuid4().hex
        head = f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{fid}"\r\nContent-Type: {ctype}\r\n\r\n'
        data = head.encode("utf-8") + content + f"\r\n--{boundary}--\r\n".encode("utf-8")
        sent = self.request("POST", f"/file_uploads/{fid}/send", data=data,
                            content_type=f"multipart/form-data; boundary={boundary}", timeout=120)
        if sent.get("status") != "uploaded":
            raise ToolError(f"Upload of {name} did not complete (status {sent.get('status')})")
        return fid

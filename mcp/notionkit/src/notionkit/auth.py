"""The Notion integration token.

Read from the file named by NOTION_TOKEN_FILE if set, otherwise from the OS
keyring: Secret Service on Linux (`secret-tool lookup service notion`), the
Windows Credential Manager generic credential "notion" on Windows. Looked up once
per process. Never written to stdout, stderr, or any tool result.
"""

import functools
import os
import subprocess
import sys

from .errors import ToolError

if sys.platform == "win32":
    STORE_HINT = "store it with: cmdkey /generic:notion /user:notion /pass"
else:
    STORE_HINT = 'store it with: secret-tool store --label="Notion API" service notion'


def _from_file(path):
    path = os.path.expanduser(path)
    try:
        with open(path, encoding="utf-8") as f:
            tok = f.read().strip()
    except OSError as e:
        raise ToolError(f"Cannot read NOTION_TOKEN_FILE {path}: {e.strerror}")
    if not tok:
        raise ToolError(f"NOTION_TOKEN_FILE is empty: {path}")
    return tok


def _from_secret_tool():
    try:
        r = subprocess.run(
            ["secret-tool", "lookup", "service", "notion"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=30,
        )
    except FileNotFoundError:
        raise ToolError(f"Notion token not found: secret-tool is not installed; {STORE_HINT}")
    except subprocess.TimeoutExpired:
        raise ToolError("Notion token not found: secret-tool timed out (keyring locked?)")
    return r.stdout.strip() if r.returncode == 0 else ""


def _from_wincred(target="notion"):
    import ctypes
    from ctypes import wintypes

    class CREDENTIALW(ctypes.Structure):
        _fields_ = [
            ("Flags", wintypes.DWORD),
            ("Type", wintypes.DWORD),
            ("TargetName", wintypes.LPWSTR),
            ("Comment", wintypes.LPWSTR),
            ("LastWritten", wintypes.FILETIME),
            ("CredentialBlobSize", wintypes.DWORD),
            ("CredentialBlob", ctypes.POINTER(ctypes.c_ubyte)),
            ("Persist", wintypes.DWORD),
            ("AttributeCount", wintypes.DWORD),
            ("Attributes", ctypes.c_void_p),
            ("TargetAlias", wintypes.LPWSTR),
            ("UserName", wintypes.LPWSTR),
        ]

    advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
    cred_read = advapi32.CredReadW
    cred_read.argtypes = [
        wintypes.LPCWSTR,
        wintypes.DWORD,
        wintypes.DWORD,
        ctypes.POINTER(ctypes.POINTER(CREDENTIALW)),
    ]
    cred_read.restype = wintypes.BOOL
    cred_free = advapi32.CredFree
    cred_free.argtypes = [ctypes.c_void_p]
    cred_free.restype = None

    CRED_TYPE_GENERIC = 1
    pcred = ctypes.POINTER(CREDENTIALW)()
    if not cred_read(target, CRED_TYPE_GENERIC, 0, ctypes.byref(pcred)):
        return ""  # ERROR_NOT_FOUND or similar
    try:
        cred = pcred.contents
        blob = ctypes.string_at(cred.CredentialBlob, cred.CredentialBlobSize)
    finally:
        cred_free(pcred)
    # cmdkey stores the password as UTF-16-LE
    return blob.decode("utf-16-le", errors="replace").strip("\x00").strip()


@functools.cache  # failures raise and are not cached, so a later call retries
def token():
    path = os.environ.get("NOTION_TOKEN_FILE")
    if path:
        return _from_file(path)
    if sys.platform == "win32":
        tok = _from_wincred()
        where = "Windows Credential Manager (generic credential 'notion')"
    else:
        tok = _from_secret_tool()
        where = "the keyring (secret-tool, service=notion)"
    if not tok:
        raise ToolError(f"Notion token not found in {where}; {STORE_HINT}")
    return tok

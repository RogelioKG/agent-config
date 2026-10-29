#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""更新底座：重新產生 base.css 的 token 段，再把底座換進貼了它的檔案。

用法：uv run scripts/sync_base.py [檔案 ...] [--check] [--css css.py]

- token 段：assets/base.css 裡 `/* tokens:begin */` 到 `/* tokens:end */` 之間，
  由 design-principles/scripts/css.py 產生 (預設路徑：與本 skill 同層的 design-principles)。
- 貼了底座的檔案：`/* base.css:begin */` ~ `/* base.css:end */` 換成 assets/base.css，
  `// base.js:begin` ~ `// base.js:end` 換成 assets/base.js。
  沒給檔案時處理 assets/skeleton.html 與 references/examples/ 底下的檔案。
- --check：只檢查，有過期的就列出並結束碼 1。
"""

import argparse
import re
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
BASE_CSS = SKILL / "assets/base.css"
BASE_JS = SKILL / "assets/base.js"
CSS_PY = SKILL.parent / "design-principles/scripts/css.py"
SELECTORS = [
    "--light", ":where(:root)",
    "--dark", ':where(:root[data-theme="dark"])',
    "--media", "--media-selector", ':where(:root:not([data-theme="light"]))',
    "--rem", "--numbered",
]
TOKENS = re.compile(r"(/\* tokens:begin[^*]*\*/\n).*?(/\* tokens:end \*/)", re.S)
CSS_BLOCK = re.compile(r"/\* base\.css:begin \*/\n.*?/\* base\.css:end \*/\n?", re.S)
JS_BLOCK = re.compile(r"// base\.js:begin\n.*?// base\.js:end\n?", re.S)


def tokens(css_py):
    out = subprocess.run([sys.executable, str(css_py), *SELECTORS], capture_output=True, text=True, check=True)
    return out.stdout.strip() + "\n"


def targets(paths):
    if paths:
        return [Path(p) for p in paths]
    found = [SKILL / "assets/skeleton.html"]
    found += sorted(p for p in (SKILL / "references/examples").rglob("*") if p.suffix in (".html", ".css", ".js"))
    return found


def main():
    ap = argparse.ArgumentParser(description="重新產生 base.css 的 token 段，並把底座換進貼了它的檔案")
    ap.add_argument("files", nargs="*", help="貼了底座的檔案 (預設：skeleton.html 與 examples)")
    ap.add_argument("--check", action="store_true", help="只檢查是否過期")
    ap.add_argument("--css", default=CSS_PY, help="design-principles/scripts/css.py")
    a = ap.parse_args()

    stale = []
    css = BASE_CSS.read_text(encoding="utf-8")
    if not TOKENS.search(css):
        sys.exit("sync_base.py: base.css 沒有 tokens:begin / tokens:end 標記")
    new_css = TOKENS.sub(lambda m: m.group(1) + tokens(a.css) + m.group(2), css, count=1)
    if new_css != css:
        stale.append(BASE_CSS)
        if not a.check:
            BASE_CSS.write_text(new_css, encoding="utf-8")
    js = BASE_JS.read_text(encoding="utf-8")

    for path in targets(a.files):
        text = path.read_text(encoding="utf-8")
        out = CSS_BLOCK.sub(lambda _: new_css, text)
        out = JS_BLOCK.sub(lambda _: js, out)
        if out != text:
            stale.append(path)
            if not a.check:
                path.write_text(out, encoding="utf-8")

    for p in stale:
        print(("過期：" if a.check else "已更新：") + str(p))
    if a.check and stale:
        sys.exit(1)


if __name__ == "__main__":
    main()

# /// script
# requires-python = ">=3.10"
# ///
"""Start Blender.

uv run run.py check|fix|restore|shots ARGS...  run the script of that name in the background; see its header for the arguments
uv run run.py show REPORT MODEL:ISSUE[@N,N]    open a copy in a window with the user's settings, laid out around the issue
uv run run.py show BLEND [SCRIPT.py]           the same without a layout: run SCRIPT.py and stay open

Blender is taken from the environment variable BLENDER, else from PATH.

Background runs use --factory-startup so the user's settings cannot change the result. That makes Blender believe no
extension is enabled and delete the Python packages extensions share, which breaks a Blender that is already open.
So the extension directory is replaced with an empty temporary one.
A window gets its own temporary directory, so closing it does not overwrite the user's quit.blend.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

NOISE = re.compile(r"^\s*$|^FBX (import|export)|^export finished|^\(bpy\.data|Read blend|Saved: |Info: Saved|^Blender |^\d\d:\d\d\.\d+ +(blend|render)\b")
SHOW_TIMEOUT = 60
HERE = Path(__file__).resolve().parent


def show(blender, args, env):
    tmp = Path(tempfile.mkdtemp(prefix="asset-show-"))
    env["TEMP"] = env["TMP"] = env["TMPDIR"] = str(tmp)
    ready_made = args[0].lower().endswith(".json")
    if ready_made:
        if len(args) < 2:
            sys.exit(__doc__)
        report = Path(args[0]).resolve()
        model, _, what = args[1].rpartition(":")
        issue, _, parts = what.partition("@")
        found = {m["name"]: m for m in json.loads(report.read_text(encoding="utf-8"))["models"]}
        located = [i["id"] for i in found.get(model, {"issues": []})["issues"] if i.get("parts")]
        if issue not in located:
            sys.exit(f"{args[1]} has no position in the report; models: {', '.join(found)}; issues of {model} with a position: {', '.join(located) or 'none'}")
        blend = found[model]["blend"]
        extra = ["--python", str(HERE / "show.py"), "--", str(report), model, issue, parts or "-", str(report.parent / f"{model}_{issue}_show.png")]
    else:
        blend = args[0]
        extra = ["--python", os.path.abspath(args[1])] if len(args) > 1 else []
    copy, log = shutil.copy2(blend, tmp), tmp / "blender.log"
    env["PYTHONUNBUFFERED"], env["PYTHONIOENCODING"] = "1", "utf-8"
    with open(log, "w") as f:
        p = subprocess.Popen([blender, str(copy), *extra], env=env, stdout=f, stderr=f, stdin=subprocess.DEVNULL)
    print(f"opened copy {copy}  pid {p.pid}  log {log}", flush=True)
    if not ready_made:
        return
    end = time.monotonic() + SHOW_TIMEOUT
    while time.monotonic() < end:
        lines = log.read_text(encoding="utf-8", errors="replace").splitlines()
        if "ready" in lines:
            print("\n".join(l for l in lines if l.startswith(("view: ", "image ")) or "more places" in l))
            return
        if "failed" in lines or p.poll() is not None:
            break
        time.sleep(0.1)
    p.kill()
    sys.exit("the window did not get ready\n" + log.read_text(encoding="utf-8", errors="replace")[-2000:])


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 3 or sys.argv[1] not in ("check", "fix", "restore", "shots", "show"):
        sys.exit(__doc__)
    blender = os.environ.get("BLENDER") or shutil.which("blender")
    if not blender:
        sys.exit("Blender not found; set the environment variable BLENDER to the executable")
    what, args, env = sys.argv[1], sys.argv[2:], dict(os.environ)
    if what == "show":
        return show(blender, args, env)

    with tempfile.TemporaryDirectory() as empty:
        env["BLENDER_USER_EXTENSIONS"] = empty
        p = subprocess.Popen([blender, "-b", "-q", "--factory-startup", "--python-exit-code", "1", "--python", str(HERE / f"{what}.py"), "--", *args],
                             env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", errors="replace")
        for line in p.stdout:
            if not NOISE.search(line):
                print(line, end="", flush=True)
        sys.exit(p.wait())


main()

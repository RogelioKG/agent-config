"""Put back the texture paths that fix made absolute. Overwrites the files; nothing else in them changes.

uv run run.py restore DIR
"""
import os
import sys

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pixpal  # noqa: E402


def main():
    folder = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
    bpy.context.preferences.filepaths.save_version = 0  # no .blend1 next to the file
    for f in sorted(os.listdir(folder)):
        if not f.lower().endswith(".blend"):
            continue
        path = os.path.join(folder, f)
        with open(path, "rb") as h:
            packed = h.read(7) != b"BLENDER"
        bpy.ops.wm.open_mainfile(filepath=path, load_ui=True, use_scripts=False)
        if done := pixpal.restore_paths():
            bpy.ops.wm.save_as_mainfile(filepath=path, relative_remap=False, compress=packed)
        print(f"{f}  {', '.join(done) or 'nothing to restore'}")


main()
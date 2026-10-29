#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
import argparse
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from placeholder import FILES, is_placeholder


def main():
    ap = argparse.ArgumentParser(description='把一張互動圖打包成只含 index.html、style.css、script.js 的 zip：見 references/embed.md「託管」')
    ap.add_argument('folder', help='圖的資料夾')
    ap.add_argument('out', nargs='?', help='輸出路徑 (預設：目前目錄的 <圖名>.zip)')
    args = ap.parse_args()
    folder = Path(args.folder).resolve()
    if not folder.is_dir():
        sys.exit(f'pack.py: {folder} 不是資料夾')
    if is_placeholder(folder):
        sys.exit('pack.py: 這還是佔位圖，不打包')
    have = sorted(p.name for p in folder.iterdir())
    missing = [n for n in FILES if n not in have]
    extra = [n for n in have if n not in FILES]
    if missing or extra:
        sys.exit('pack.py: ' + '；'.join(([f'缺少 {"、".join(missing)}'] if missing else []) + ([f'多出 {"、".join(extra)}'] if extra else [])))
    out = Path(args.out).resolve() if args.out else Path.cwd() / f'{folder.name}.zip'
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for n in FILES:
            z.write(folder / n, n)
    print(out)


if __name__ == '__main__':
    main()

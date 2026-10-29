#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""互動圖的機械檢查，檢查項目見 references/build.md「驗收」。

用法：uv run scripts/check.py <圖>/index.html [...] [--shot out.png] [--run JS] [--host 嵌入的文件 ...]
需要 Chromium 系的瀏覽器 (brave、chromium、google-chrome、microsoft-edge 任一)。
--host：檢查這些文件裡指向這張圖的 iframe，高度 (style 的 height 或 height 屬性) 不能小於嵌入高度。
"""
import argparse
import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from placeholder import FILES, is_placeholder

BROWSERS = ('brave', 'chromium', 'chromium-browser', 'google-chrome', 'google-chrome-stable', 'microsoft-edge')

PUMP = ('<script>(() => { const q = new Map(); let id = 0;'
        ' window.requestAnimationFrame = (cb) => { q.set(++id, cb); return id; };'
        ' window.cancelAnimationFrame = (i) => { q.delete(i); };'
        ' setInterval(() => { const now = performance.now(), cbs = [...q.values()]; q.clear();'
        ' cbs.forEach((cb) => { try { cb(now); } catch (e) { console.error(e); } }); }, 16); })();</script>')

HARNESS = r'''<!doctype html>
<html><head><meta charset="utf-8">
<style>body{margin:0;padding:24px;background:#888;font:13px sans-serif;display:flex;flex-direction:column;gap:24px}
.row{display:flex;gap:24px;align-items:flex-start}figure{margin:0}figcaption{margin-bottom:6px}iframe{display:block;border:0;background:#fff}</style>
</head><body><script>
const CFG = __CFG__;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const THEMES = ['dark', 'light'];
const PLOT_SHARE = 0.4, PLOT_MIN = 48, TARGET = 24;
const RUNERR = new Set();
function row() { const r = document.createElement('div'); r.className = 'row'; document.body.appendChild(r); return r; }
function frame(w, h, theme, parent) {
  return new Promise((resolve) => {
    const fig = document.createElement('figure');
    fig.innerHTML = `<figcaption>${w} × ${h}${theme ? ' ' + theme : ''}</figcaption>`;
    const f = document.createElement('iframe');
    f.width = w; f.height = h; f.srcdoc = CFG.doc;
    f.onload = () => {
      if (CFG.run) { try { f.contentWindow.eval(CFG.run); } catch (e) { RUNERR.add('--run 執行失敗：' + e); } }
      if (theme) post(f, theme);
      resolve(f);
    };
    fig.appendChild(f);
    (parent || document.body).appendChild(fig);
  });
}
function post(f, theme) { f.contentWindow.postMessage({ type: 'theme', theme }, '*'); }
function rgba(s) {
  let m = s.match(/^rgba?\(([\d.]+),\s*([\d.]+),\s*([\d.]+)(?:,\s*([\d.]+))?\)$/);
  if (m) return [+m[1], +m[2], +m[3], m[4] === undefined ? 1 : +m[4]];
  m = s.match(/^color\(srgb ([\d.]+) ([\d.]+) ([\d.]+)(?: \/ ([\d.]+))?\)$/);
  if (m) return [m[1] * 255, m[2] * 255, m[3] * 255, m[4] === undefined ? 1 : +m[4]];
  return null;
}
function over(top, under) { const a = top[3]; return [0, 1, 2].map((i) => top[i] * a + under[i] * (1 - a)).concat(1); }
function lum(c) { return [0, 1, 2].map((i) => { const x = c[i] / 255; return x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4; }).reduce((s, x, i) => s + x * [0.2126, 0.7152, 0.0722][i], 0); }
function ratio(a, b) { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); }
function backdrop(el, win) {
  const layers = [];
  for (let e = el; e; e = e.parentElement) {
    const cs = win.getComputedStyle(e);
    if (cs.backgroundImage !== 'none') return null;
    const c = rgba(cs.backgroundColor);
    if (!c) return null;
    if (c[3] > 0) layers.push(c);
    if (c[3] >= 1) break;
  }
  return layers.reverse().reduce((under, top) => over(top, under), [255, 255, 255, 1]);
}
function contrast(f) {
  const out = [], doc = f.contentDocument, win = f.contentWindow;
  for (const el of doc.body.querySelectorAll('*')) {
    if (out.length >= 12) break;
    if (!own(el) || el.closest('svg, [aria-hidden="true"], :disabled') || !el.getClientRects().length) continue;
    const cs = win.getComputedStyle(el);
    if (cs.visibility === 'hidden') continue;
    const fg = rgba(cs.color), bg = backdrop(el, win);
    if (!fg || !bg) continue;
    const size = parseFloat(cs.fontSize), bold = parseInt(cs.fontWeight, 10) >= 700;
    const need = size >= 24 || (bold && size >= 18.66) ? 3 : 4.5;
    const r = ratio(over(fg, bg), bg);
    if (r < need) out.push(`${name(el)} 文字對比 ${r.toFixed(2)} (< ${need})`);
  }
  return out;
}
function fontScale(f) {
  const doc = f.contentDocument, win = f.contentWindow, seen = new Map();
  const probe = doc.createElement('span');
  doc.body.appendChild(probe);
  const scale = [1, 2, 3, 4].map((n) => { probe.style.fontSize = `var(--fs-${n})`; return parseFloat(win.getComputedStyle(probe).fontSize); });
  probe.remove();
  for (const el of doc.body.querySelectorAll('*')) {
    if (!own(el) || el.closest('svg, [aria-hidden="true"]') || !el.getClientRects().length) continue;
    const cs = win.getComputedStyle(el);
    if (cs.visibility === 'hidden') continue;
    const px = parseFloat(cs.fontSize);
    if (scale.every((s) => Math.abs(s - px) > 0.6) && !seen.has(Math.round(px * 2) / 2)) seen.set(Math.round(px * 2) / 2, name(el));
  }
  return [...seen].map(([px, n]) => `${px}px 不在 --fs-1 ~ --fs-4 的換算值上：${n}`);
}
function merge(byTheme) {
  const out = [], all = THEMES.map((t) => byTheme[t] || []);
  const seen = new Set();
  all.forEach((list, i) => list.forEach((p) => {
    if (seen.has(p)) return;
    seen.add(p);
    out.push(all.every((l) => l.includes(p)) ? p : `${THEMES[i]}：${p}`);
  }));
  return out;
}
function own(el) { return [...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim()); }
function name(el) {
  const t = (el.getAttribute('aria-label') || el.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 24);
  const c = typeof el.className === 'string' && el.className ? '.' + el.className.trim().split(/\s+/).join('.') : '';
  return `<${el.tagName.toLowerCase()}${el.id ? '#' + el.id : ''}${c}>${t ? ' 「' + t + '」' : ''}`;
}
function inspect(f, w, h) {
  const out = [], doc = f.contentDocument, win = f.contentWindow;
  const de = doc.documentElement, b = doc.body;
  const sh = Math.max(de.scrollHeight, b.scrollHeight), sw = Math.max(de.scrollWidth, b.scrollWidth);
  if (sh > h + 1) out.push(`內容高 ${sh}px，超出 iframe 高 ${h}px`);
  if (sw > w + 1) out.push(`內容寬 ${sw}px，超出 iframe 寬 ${w}px`);
  const LEAF = /^(CANVAS|svg|INPUT|BUTTON|SELECT|OUTPUT|IMG|TEXTAREA)$/;
  let n = 0;
  const leaves = [];
  for (const el of b.querySelectorAll('*')) {
    if (n >= 12) break;
    if (el.closest('svg') && el.tagName !== 'svg') continue;
    if (!el.getClientRects().length) continue;
    const cs = win.getComputedStyle(el);
    if (cs.visibility === 'hidden') continue;
    const leaf = LEAF.test(el.tagName) || own(el);
    if (!leaf) continue;
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) continue;
    if (!el.closest('[data-overlay]')) leaves.push({ el, rs: cs.display === 'inline' ? [...el.getClientRects()] : [r], text: own(el) });
    if (r.left < -1 || r.top < -1 || r.right > w + 1 || r.bottom > h + 1) {
      out.push(`${name(el)} 超出畫面 (${Math.round(r.left)}, ${Math.round(r.top)}, ${Math.round(r.right)}, ${Math.round(r.bottom)})`);
      n++;
      continue;
    }
    if (own(el) && cs.overflowX !== 'visible' && el.scrollWidth > el.clientWidth + 1) {
      out.push(`${name(el)} 文字被截斷 (${el.scrollWidth} > ${el.clientWidth}px)`);
      n++;
    }
  }
  const hit = (a, b) => a.left + 2 < b.right && b.left + 2 < a.right && a.top + 2 < b.bottom && b.top + 2 < a.bottom;
  for (let i = 0; i < leaves.length && n < 12; i++) {
    for (let j = i + 1; j < leaves.length && n < 12; j++) {
      const a = leaves[i], c = leaves[j];
      if (!(a.text || c.text) || a.el.contains(c.el) || c.el.contains(a.el)) continue;
      if (a.rs.some((x) => c.rs.some((y) => hit(x, y)))) { out.push(`${name(a.el)} 和 ${name(c.el)} 重疊`); n++; }
    }
  }
  return out;
}
function plots(f, h) {
  const doc = f.contentDocument, found = [];
  for (const el of doc.body.querySelectorAll('canvas, [data-plot]')) {
    if (el.closest('[data-overlay], [aria-hidden="true"]') || (el.tagName === 'CANVAS' && el.parentElement.closest('[data-plot]'))) continue;
    const r = el.getBoundingClientRect();
    if (r.width && r.height) found.push({ el, r });
  }
  if (!found.length) return { none: true, out: [] };
  const out = found.filter((p) => p.r.height + 0.5 < PLOT_MIN).map((p) => `主體圖 ${name(p.el)} 高 ${Math.round(p.r.height)}px (至少 ${PLOT_MIN}px)`);
  const top = Math.min(...found.map((p) => p.r.top)), bottom = Math.max(...found.map((p) => p.r.bottom));
  const share = (bottom - top) / h;
  if (share < PLOT_SHARE) out.push(`主體圖 (canvas、data-plot) 從上緣到下緣 ${Math.round(bottom - top)}px，只佔 iframe 高的 ${Math.floor(share * 100)}% (至少 ${PLOT_SHARE * 100}%)`);
  return { out };
}
function targets(f) {
  const out = [], doc = f.contentDocument;
  for (const el of doc.body.querySelectorAll('button, input:not([type="hidden"]), select, textarea, summary, a[href], [role="button"], [role="tab"]')) {
    if (out.length >= 12) break;
    if (!el.getClientRects().length || el.closest('[aria-hidden="true"]')) continue;
    const box = /^(checkbox|radio)$/.test(el.type) && el.labels && el.labels.length ? el.labels[0] : el;
    const r = box.getBoundingClientRect();
    if (r.width + 0.5 < TARGET || r.height + 0.5 < TARGET) out.push(`${name(el)} 可點範圍 ${Math.round(r.width)}×${Math.round(r.height)}px (至少 ${TARGET}×${TARGET})`);
  }
  return out;
}
function tabs(f) {
  return [...f.contentDocument.querySelectorAll('[role="tab"]')].filter((t) => t.getAttribute('aria-selected') !== 'true' && t.getClientRects().length && !t.disabled);
}
function initialTabs(f) {
  return [...f.contentDocument.querySelectorAll('[role="tab"][aria-selected="true"]')];
}
function a11y(f) {
  const out = [], doc = f.contentDocument;
  if (!doc.documentElement.getAttribute('lang')) out.push('<html> 沒有 lang');
  if (!doc.title.trim()) out.push('沒有 <title>');
  const named = (el) => el.getAttribute('aria-label') || el.getAttribute('aria-labelledby') || el.getAttribute('title');
  const hidden = (el) => el.closest('[aria-hidden="true"]');
  doc.querySelectorAll('input:not([type="hidden"]), select, textarea').forEach((el) => {
    if (!named(el) && !(el.labels && el.labels.length)) out.push(`${name(el)} 沒有 label 或 aria-label`);
  });
  doc.querySelectorAll('button').forEach((el) => { if (!el.textContent.trim() && !named(el)) out.push(`${name(el)} 沒有文字或 aria-label`); });
  doc.querySelectorAll('canvas').forEach((el) => { if (!named(el) && !hidden(el)) out.push(`${name(el)} 沒有 aria-label (或 aria-hidden)`); });
  doc.querySelectorAll('svg').forEach((el) => {
    if (el.parentElement && el.parentElement.closest('svg')) return;
    if (!named(el) && !hidden(el) && !el.querySelector(':scope > title')) out.push(`${name(el)} 沒有 aria-label、<title> (或 aria-hidden)`);
  });
  return out;
}
function snapshot(f) {
  const doc = f.contentDocument;
  return [...doc.querySelectorAll('canvas')].map((c) => { try { return c.toDataURL(); } catch (e) { return ''; } }).join('|')
    + [...doc.querySelectorAll('svg')].map((s) => s.outerHTML).join('|');
}
async function main() {
  const report = { problems: [], hints: [], height: 0 };
  if (CFG.mode === 'check') {
    const probe = await frame(CFG.widths[0], 600);
    await sleep(CFG.wait);
    const mh = parseFloat(probe.contentWindow.getComputedStyle(probe.contentDocument.body).minHeight) || 0;
    report.height = CFG.height || mh;
    if (!mh) report.problems.push('body 沒有設 min-height (嵌入高度以它為準)');
    if (!report.height) report.height = 480;
    report.problems.push(...a11y(probe));
    probe.parentElement.remove();
    const H = report.height;
    const sizes = CFG.widths.map((w) => [w, H]).concat([[CFG.widths[0], Math.round(H * 1.5)]]);
    let plotted = false;
    const state = (f, w, h) => {
      const p = plots(f, h);
      if (!p.none) plotted = true;
      return inspect(f, w, h).concat(contrast(f), p.out, targets(f));
    };
    for (const [w, h] of sizes) {
      const f = await frame(w, h);
      await sleep(CFG.wait);
      const byTheme = {}, bgs = {};
      for (const t of THEMES) {
        post(f, t);
        await sleep(400);
        const doc = f.contentDocument;
        bgs[t] = f.contentWindow.getComputedStyle(doc.body).backgroundColor;
        byTheme[t] = state(f, w, h);
        fontScale(f).forEach((p) => report.hints.push(`字級提示 ${p}`));
        if (doc.documentElement.dataset.theme !== t) report.problems.push(`收到主題訊息 ${t} 後，<html data-theme> 沒有跟著設定`);
        const start = initialTabs(f), seen = new Set(byTheme[t]);
        for (const tab of tabs(f)) {
          const label = (tab.getAttribute('aria-label') || tab.textContent).trim();
          tab.click();
          await sleep(300);
          byTheme[t].push(...state(f, w, h).filter((p) => !seen.has(p)).map((p) => `分頁「${label}」：${p}`));
          fontScale(f).forEach((p) => report.hints.push(`字級提示 ${p}`));
        }
        start.forEach((tab) => tab.click());
        await sleep(300);
      }
      if (bgs.dark === bgs.light) report.problems.push('亮暗主題的 body 底色相同 (主題沒有切換)');
      merge(byTheme).forEach((p) => report.problems.push(`${w}×${h}：${p}`));
    }
    if (!plotted) report.hints.push('沒有主體圖 (canvas 或 data-plot)，沒有檢查主體高度');
  } else if (CFG.mode === 'motion') {
    const f = await frame(CFG.widths[0], CFG.height);
    await sleep(CFG.wait);
    const a = snapshot(f);
    await sleep(1200);
    if (a !== snapshot(f)) report.problems.push('prefers-reduced-motion 時畫面仍在自己動 (預設應暫停)');
  } else {
    for (const t of THEMES) { const r = row(); for (const w of CFG.widths) await frame(w, CFG.height, t, r); }
    await sleep(CFG.wait);
  }
  report.problems = [...RUNERR, ...new Set(report.problems)];
  report.hints = [...new Set(report.hints)];
  document.documentElement.setAttribute('data-report', JSON.stringify(report));
}
main().catch((e) => document.documentElement.setAttribute('data-report', JSON.stringify({ problems: ['檢查頁失敗：' + e], height: 0 })));
</script></body></html>
'''


def harness_doc(path):
    src = path.read_text(encoding='utf-8')
    inject = f'<base href="{path.parent.as_uri()}/">' + PUMP
    m = re.search(r'<head[^>]*>', src, re.I)
    return src[:m.end()] + inject + src[m.end():] if m else inject + src


def run(exe, tmp, cfg, extra=(), size=None, budget=30000):
    page = Path(tmp) / f'harness-{cfg["mode"]}.html'
    page.write_text(HARNESS.replace('__CFG__', json.dumps(cfg).replace('</', '<\\/')), encoding='utf-8')
    cmd = [exe, '--headless=new', '--disable-gpu', '--allow-file-access-from-files', '--hide-scrollbars',
           f'--virtual-time-budget={budget}', '--enable-logging=stderr', '--v=0', *extra]
    cmd.append(f'--window-size={size[0]},{size[1]}' if size else '--dump-dom')
    p = subprocess.run(cmd + [page.as_uri()], capture_output=True, text=True, timeout=180)
    m = re.search(r'data-report="([^"]*)"', p.stdout)
    return (json.loads(html.unescape(m.group(1))) if m else None), p.stderr


def console_errors(stderr, folder):
    out = []
    for line in stderr.splitlines():
        m = re.search(r'CONSOLE[^\]]*\] "(.*)", source: (\S*)', line)
        if not m:
            continue
        msg, src = m.groups()
        if 'Uncaught' in msg or (src.startswith(folder) and ('Failed to load' in msg or 'Error' in msg)):
            out.append(f'{msg} ({src.removeprefix(folder)})')
    return list(dict.fromkeys(out))


def local_refs(path):
    refs = re.findall(r'(?:src|href)="([^"]+)"', path.read_text(encoding='utf-8'))
    local = [r.split('#')[0].split('?')[0] for r in refs if not re.match(r'^([a-z][\w+.-]*:|#|//)', r, re.I)]
    return [r for r in dict.fromkeys(local) if r]


def missing_refs(path):
    return [f'  缺檔：{r} 不存在' for r in local_refs(path) if not (path.parent / r).exists()]


def folder_problems(path, skeleton):
    if path.name != 'index.html':
        return []
    want = ('index.html',) if skeleton else FILES
    have = sorted(p.name for p in path.parent.iterdir())
    out = [f'  資料夾：多出 {n} (只能有 {"、".join(want)})' for n in have if n not in want]
    out += [f'  資料夾：缺少 {n}' for n in want if n not in have]
    refs = [r.removeprefix('./') for r in local_refs(path)]
    out += [f'  引用：{r} 在資料夾外或不是 style.css、script.js' for r in refs if r not in FILES[1:]]
    if not skeleton:
        out += [f'  引用：index.html 沒有引用 ./{n}' for n in FILES[1:] if n not in refs]
    return out


IFRAME = re.compile(r'<iframe\b[^>]*>', re.I)


def host_problems(path, hosts, H):
    """嵌入的文件裡指向 path 的 iframe：高度要 ≥ 嵌入高度 H。"""
    out, found = [], False
    for host in hosts:
        hp = Path(host).resolve()
        text = hp.read_text(encoding='utf-8')
        for m in IFRAME.finditer(text):
            tag = m.group()
            src = re.search(r'\bsrc="([^"]+)"', tag)
            if not src or re.match(r'^[a-z][\w+.-]*:', src.group(1), re.I):
                continue
            target = (hp.parent / src.group(1).split('#')[0].split('?')[0]).resolve()
            if target.is_dir():
                target = target / 'index.html'
            if target != path:
                continue
            found = True
            line = text.count('\n', 0, m.start()) + 1
            h = re.search(r'height\s*:\s*(\d+(?:\.\d+)?)px', tag) or re.search(r'\bheight="(\d+)"', tag)
            if not h:
                out.append(f'  嵌入處：{host}:{line} 的 iframe 沒有指定高度 (要 ≥ {H}px)')
            elif float(h.group(1)) < H:
                out.append(f'  嵌入處：{host}:{line} 的 iframe 高度 {h.group(1)}px 小於嵌入高度 {H}px，圖的底部會被切掉')
    if hosts and not found:
        out.append(f'  嵌入處：{"、".join(hosts)} 裡沒有指向這張圖的 iframe')
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('page', nargs='+', help='圖的 index.html')
    ap.add_argument('--widths', default='840,360', help='測試寬度 (px)，逗號分隔；第一個也用來測 1.5 倍高')
    ap.add_argument('--host', action='append', default=[], metavar='FILE', help='嵌入這張圖的文件 (可給多個)，檢查 iframe 高度')
    ap.add_argument('--height', type=int, default=0, help='嵌入高度 (px)；省略時讀 body 的 min-height')
    ap.add_argument('--shot', metavar='PNG', help='另存截圖：上排暗色、下排亮色，各寬度並排 (只在檢查一張圖時有效)')
    ap.add_argument('--run', metavar='JS', default='', help='每個畫面載入後先執行的 JS，用來檢查初始以外的狀態 (例："go(5)")')
    args = ap.parse_args()
    exe = next((p for p in map(shutil.which, BROWSERS) if p), None)
    if not exe:
        sys.exit('check.py: 找不到 Chromium 系的瀏覽器')
    widths = [int(w) for w in args.widths.split(',')]
    bad = False
    with tempfile.TemporaryDirectory() as tmp:
        for page in args.page:
            path = Path(page).resolve()
            folder = path.parent.as_uri() + '/'
            base = {'doc': harness_doc(path), 'widths': widths, 'height': args.height, 'wait': 1500, 'run': args.run}
            rep, err = run(exe, tmp, dict(base, mode='check'))
            if rep is None:
                print(f'{page}: 檢查頁沒有完成')
                bad = True
                continue
            skeleton = is_placeholder(path)
            lines = folder_problems(path, skeleton) + missing_refs(path) + [f'  錯誤：{e}' for e in console_errors(err, folder)] + [f'  {p}' for p in rep['problems']]
            H = int(rep['height'])
            mot, _ = run(exe, tmp, dict(base, mode='motion', height=H), extra=['--force-prefers-reduced-motion'])
            lines += [f'  {p}' for p in (mot or {'problems': ['reduced-motion 檢查沒有完成']})['problems']]
            lines += host_problems(path, args.host, H)
            lines = list(dict.fromkeys(lines))
            print(f'{page}: ' + ('OK' if not lines else f'{len(lines)} 項') + f' (嵌入高度 {H}px)')
            if lines:
                print('\n'.join(lines))
            for h in rep.get('hints', []):
                print(f'  提示：{h}')
            if skeleton:
                print('  提示：這還是佔位圖，正式的圖直接覆寫這個檔')
            bad = bad or bool(lines)
            if args.shot and len(args.page) == 1:
                size = (sum(widths) + 24 * (len(widths) + 1), 2 * (H + 30) + 72)
                run(exe, tmp, dict(base, mode='shot', height=H), extra=[f'--screenshot={Path(args.shot).resolve()}'], size=size, budget=7000)
                print(f'  截圖：{Path(args.shot).resolve()}')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()

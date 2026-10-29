// base.js:begin
const REDUCED = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

const theme = (() => {
  const query = window.matchMedia("(prefers-color-scheme: dark)");
  let fixed = false;
  const set = (t) => {
    if (document.documentElement.dataset.theme === t) return;
    document.documentElement.dataset.theme = t;
    document.dispatchEvent(new Event("themechange"));
  };
  set(query.matches ? "dark" : "light");
  query.addEventListener("change", (e) => { if (!fixed) set(e.matches ? "dark" : "light"); });
  window.addEventListener("message", (e) => {
    const d = e.data;
    if (e.source !== window.parent || !d || d.type !== "theme" || (d.theme !== "light" && d.theme !== "dark")) return;
    fixed = true;
    set(d.theme);
  });
  return () => document.documentElement.dataset.theme;
})();

function token(name) {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
}

function stroke(role) {
  return parseFloat(token(`--stroke-${role}`));
}

function fitCanvas(canvas) {
  const r = canvas.getBoundingClientRect();
  if (r.width === 0 || r.height === 0) return null;
  const dpr = window.devicePixelRatio || 1;
  const pw = Math.round(r.width * dpr), ph = Math.round(r.height * dpr);
  if (canvas.width !== pw || canvas.height !== ph) {
    canvas.width = pw;
    canvas.height = ph;
  }
  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  return { ctx, w: r.width, h: r.height };
}

function onRedraw(fn) {
  let queued = false;
  const run = () => {
    if (queued) return;
    queued = true;
    requestAnimationFrame(() => { queued = false; fn(); });
  };
  new ResizeObserver(run).observe(document.body);
  document.addEventListener("themechange", run);
  if (document.fonts) document.fonts.ready.then(run);
}

const ICONS = {
  play: '<path d="M5.5 3.5v9l7-4.5z"/>',
  pause: '<path d="M5.5 3.5v9M10.5 3.5v9"/>',
  prev: '<path d="M10 3.5 5.5 8l4.5 4.5"/>',
  next: '<path d="M6 3.5 10.5 8 6 12.5"/>',
  reset: '<path d="M3.5 8a4.5 4.5 0 1 0 1.5-3.4"/><path d="M4.5 2.5v2.5H7"/>',
  sound: '<path d="M2.5 6v4h2.5l3.5 3V3L5 6z"/><path d="M11 5.5a3.5 3.5 0 0 1 0 5M12.8 3.5a6 6 0 0 1 0 9"/>',
  mute: '<path d="M2.5 6v4h2.5l3.5 3V3L5 6z"/><path d="M10.5 5.5l4 5M14.5 5.5l-4 5"/>',
};

function icon(el, name, label) {
  el.dataset.icon = name;
  el.innerHTML = `<svg viewBox="0 0 16 16" aria-hidden="true" focusable="false">${ICONS[name]}</svg>`;
  if (label) el.setAttribute("aria-label", label);
}

document.querySelectorAll("[data-icon]").forEach((el) => icon(el, el.dataset.icon));

function animate(frame, { playing = !REDUCED, onChange = () => {}, button = null } = {}) {
  let visible = true, last = 0, id = 0, t = 0;
  const tick = (now) => {
    const dt = last ? Math.min(0.05, (now - last) / 1000) : 0;
    last = now;
    t += dt;
    frame(dt, t);
    id = requestAnimationFrame(tick);
  };
  const sync = () => {
    const run = ctl.playing && visible && !document.hidden;
    if (run && !id) { last = 0; id = requestAnimationFrame(tick); }
    if (!run && id) { cancelAnimationFrame(id); id = 0; }
  };
  const show = () => { if (button) icon(button, ctl.playing ? "pause" : "play", ctl.playing ? "暫停" : "播放"); };
  const ctl = {
    playing,
    play() { ctl.playing = true; sync(); show(); onChange(true); },
    pause() { ctl.playing = false; sync(); show(); onChange(false); },
    toggle() { ctl.playing ? ctl.pause() : ctl.play(); },
  };
  if (button) button.addEventListener("click", () => ctl.toggle());
  new IntersectionObserver(([e]) => { visible = e.isIntersecting; sync(); }).observe(document.body);
  document.addEventListener("visibilitychange", sync);
  show();
  sync();
  return ctl;
}
// base.js:end

const FS = (n) => parseFloat(token('--fs-' + n)) * parseFloat(getComputedStyle(document.documentElement).fontSize);

// ===== 狀態 =====
const state = { fm: 2, A: 0.7, fc: 30, noise: 0, tau: 0, m: 0, dev: 0, beta: 0 };

// 調變器本身的靈敏度（固定）：m 與 β 都由「訊息振幅」決定，不能單獨調
const KA = 1;   // AM：m  = KA·A
const KF = 10;  // FM：Δf = KF·A（Hz/V），β = Δf / fm
function derive() {
  state.m = KA * state.A;
  state.dev = KF * state.A;
  state.beta = state.dev / state.fm;
}

// 顏色每次重畫時從 CSS 變數讀，主題切換後自動換色
function colors() {
  return {
    msg: token("--msg"), car: token("--car"), am: token("--am"), fm: token("--fm"),
    line: token("--line"), muted: token("--muted"),
  };
}
const TAU = Math.PI * 2;
// 畫面寬度代表的真實時間（秒）
const T = 1;
// 聲音：整體音高升高 PITCH 倍（載波與頻偏一起升），訊息的節奏照實際速度
// 20–40 Hz 的載波人耳幾乎聽不到、喇叭也播不出來，所以要升高
const PITCH = 10;
// 載波至少要比訊息快這麼多倍，調變才看得清楚
const MIN_RATIO = 5;

// ===== 控制項 =====
const fmt = {
  fm: (v) => v.toFixed(1) + " Hz",
  fc: (v) => v.toFixed(0) + " Hz",
  A: (v) => v.toFixed(2) + " V",                              // 載波振幅固定 1 V
  noise: (v) => (v === 0 ? "無" : Math.round(v * 100) + "%"), // 相對載波振幅
};

function bindControls() {
  document.querySelectorAll("input[data-key]").forEach((input) => {
    const key = input.dataset.key;
    const out = document.getElementById("o-" + key);
    const read = () => {
      state[key] = parseFloat(input.value);
      out.textContent = fmt[key](state[key]);
    };
    input.addEventListener("input", () => {
      read();
      if (key === "noise") makeNoise();
      onParamsChange();
    });
    read();
  });
}

// ===== 雜訊（固定一段，隨波形一起捲動，不會閃爍） =====
const NOISE_LEN = 4096;
let noiseBuf = new Float32Array(NOISE_LEN);
function makeNoise() {
  for (let i = 0; i < NOISE_LEN; i++) noiseBuf[i] = Math.random() * 2 - 1;
}
function noiseAt(t) {
  if (state.noise === 0) return 0;
  const i = Math.floor(t * 900) % NOISE_LEN;
  return state.noise * noiseBuf[(i + NOISE_LEN) % NOISE_LEN];
}

// ===== 訊號定義（t 為畫面上的位置，0~1 是一個畫面寬，換成秒要乘 T） =====
const msg = (t) => Math.sin(TAU * state.fm * T * t);
const carrier = (t) => Math.cos(TAU * state.fc * T * t);
const amEnv = (t) => 1 + state.m * msg(t);
const amSig = (t) => amEnv(t) * carrier(t);
// 相位 = 載波 + 訊息的積分 → 訊息越高，瞬時頻率越高（波越密）
const fmSig = (t) => Math.cos(TAU * state.fc * T * t - state.beta * Math.cos(TAU * state.fm * T * t));

// ===== Canvas =====
const el = (id) => document.getElementById(id);

function axis(c, C) {
  const { ctx, w, h } = c;
  ctx.clearRect(0, 0, w, h);
  ctx.strokeStyle = C.line;
  ctx.lineWidth = stroke('hairline');
  ctx.beginPath();
  ctx.moveTo(0, h / 2);
  ctx.lineTo(w, h / 2);
  ctx.stroke();
}

function trace(c, fn, color, { width = stroke('line'), dash = null, alpha = 1, scale = 0.8 } = {}) {
  const { ctx, w, h } = c;
  const amp = (h / 2) * scale;
  const n = Math.max(200, Math.floor(w * 2));
  ctx.save();
  ctx.globalAlpha = alpha;
  ctx.strokeStyle = color;
  ctx.lineWidth = width;
  ctx.lineJoin = "round";
  if (dash) ctx.setLineDash(dash);
  ctx.beginPath();
  for (let i = 0; i <= n; i++) {
    const x = (i / n) * w;
    const t = i / n + state.tau;
    const y = h / 2 - fn(t) * amp;
    i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
  }
  ctx.stroke();
  ctx.restore();
}

// ===== 分頁：波形 / 頻譜 =====
const tabs = { wave: el("tab-wave"), spec: el("tab-spec") };
function showView(name) {
  Object.entries(tabs).forEach(([k, btn]) => {
    btn.setAttribute("aria-selected", String(k === name));
    el("view-" + k).hidden = k !== name;
  });
  drawAll();
}
tabs.wave.addEventListener("click", () => showView("wave"));
tabs.spec.addEventListener("click", () => showView("spec"));

// ===== 波形 =====
function drawWaves() {
  const cm = fitCanvas(el("c-msg")), cc = fitCanvas(el("c-car"));
  const ca = fitCanvas(el("c-am")), cf = fitCanvas(el("c-fm"));
  if (!cm || !cc || !ca || !cf) return;
  const C = colors();

  axis(cm, C);
  // 時間軸：畫面寬度 = 1 秒，所以頻率單位是 Hz
  cm.ctx.fillStyle = C.muted;
  cm.ctx.font = `500 ${FS(4)}px ${token('--num')}`;
  cm.ctx.textAlign = "right";
  cm.ctx.fillText("畫面寬 = 1 秒", cm.w - 6, 14);
  trace(cm, (t) => state.A * msg(t), C.msg, { width: stroke('emphasis'), scale: 0.6 });

  axis(cc, C);
  trace(cc, carrier, C.car, { width: stroke('line') });

  // AM：縮放到能放下最大振幅 1+m
  const s = 0.9 / Math.max(2, 1 + state.m);
  axis(ca, C);
  trace(ca, (t) => amSig(t) + noiseAt(t), C.am, { width: stroke('line'), scale: s });
  trace(ca, amEnv, C.msg, { width: stroke('line'), dash: [5, 5], scale: s });
  trace(ca, (t) => -amEnv(t), C.msg, { width: stroke('line'), dash: [5, 5], scale: s });

  // FM：振幅固定，背景淡淡疊上訊息方便對照疏密
  axis(cf, C);
  trace(cf, (t) => state.A * msg(t), C.msg, { width: stroke('emphasis'), alpha: 0.35, dash: [5, 5], scale: 0.6 });
  trace(cf, (t) => fmSig(t) + noiseAt(t), C.fm, { width: stroke('line'), scale: 0.7 });
}

// ===== 頻譜 =====
// 第一類貝索函數 J_n(x)，級數展開
function besselJ(n, x) {
  n = Math.abs(n);
  let fact = 1;
  for (let i = 2; i <= n; i++) fact *= i;
  let term = Math.pow(x / 2, n) / fact;
  let sum = term;
  for (let k = 0; k < 40; k++) {
    term *= -(x * x) / 4 / ((k + 1) * (k + 1 + n));
    sum += term;
    if (Math.abs(term) < 1e-12) break;
  }
  return sum;
}

function drawSpectrum() {
  const c = fitCanvas(el("c-spec"));
  if (!c) return;
  const C = colors();
  const { ctx, w, h } = c;
  ctx.clearRect(0, 0, w, h);

  const padL = 36, padR = 10;
  const fMax = 100;
  const xOf = (f) => padL + (f / fMax) * (w - padL - padR);
  const rowH = h / 2;
  const { fm, fc, m, beta } = state;

  const rows = [
    { label: "AM", color: C.am, base: rowH - 26 },
    { label: "FM", color: C.fm, base: h - 40 },
  ];

  // 底線、標籤
  ctx.font = `600 ${FS(3)}px ${token('--num')}`;
  rows.forEach((r) => {
    ctx.strokeStyle = C.line;
    ctx.lineWidth = stroke('hairline');
    ctx.beginPath();
    ctx.moveTo(padL, r.base);
    ctx.lineTo(w - padR, r.base);
    ctx.stroke();
    ctx.fillStyle = r.color;
    ctx.textAlign = "left";
    ctx.fillText(r.label, 6, r.base - 4);
  });

  const barH = rowH - 50;
  // 線條寬度跟著間距縮放，訊息頻率很低時旁波帶才不會黏成一片
  const bw = Math.max(1.5, Math.min(5, (fm / fMax) * (w - padL - padR) * 0.55));
  const bar = (f, a, r) => {
    if (f < 0 || f > fMax) return;
    const x = xOf(f);
    const hh = Math.max(1, a * barH);
    ctx.fillStyle = r.color;
    ctx.fillRect(x - bw / 2, r.base - hh, bw, hh);
  };

  // AM：載波 + 上下兩條旁波帶（各 m/2）
  bar(fc, 1, rows[0]);
  bar(fc - fm, m / 2, rows[0]);
  bar(fc + fm, m / 2, rows[0]);

  // FM：載波兩側每隔 fm 一條，高度 |J_n(β)|
  for (let n = -15; n <= 15; n++) {
    const a = Math.abs(besselJ(n, beta));
    if (a > 0.01) bar(fc + n * fm, a, rows[1]);
  }

  // 頻寬括號
  const bracket = (half, r) => {
    const x1 = xOf(Math.max(0, fc - half)), x2 = xOf(Math.min(fMax, fc + half));
    const y = r.base + 12;
    ctx.strokeStyle = r.color;
    ctx.lineWidth = stroke('line');
    ctx.beginPath();
    ctx.moveTo(x1, y - 5); ctx.lineTo(x1, y); ctx.lineTo(x2, y); ctx.lineTo(x2, y - 5);
    ctx.stroke();
  };
  const bwAM = 2 * fm;
  const bwFM = 2 * (state.dev + fm);
  bracket(bwAM / 2, rows[0]);
  bracket(bwFM / 2, rows[1]);

  // 載波位置標記
  ctx.fillStyle = C.car;
  ctx.textAlign = "center";
  ctx.font = `500 ${FS(4)}px ${token('--num')}`;
  rows.forEach((r) => ctx.fillText("fc", xOf(fc), r.base + 24));

  ctx.fillStyle = C.muted;
  ctx.textAlign = "right";
  ctx.font = `500 ${FS(4)}px ${token('--num')}`;
  ctx.fillText("頻率按比例縮小（真實電台在 kHz~MHz）", w - 6, 14);

  // 頻率刻度（Hz）
  ctx.fillStyle = C.muted;
  for (let f = 0; f <= fMax; f += 20) {
    ctx.textAlign = f === 0 ? "left" : f === fMax ? "right" : "center";
    ctx.fillText(f === fMax ? f + " Hz" : String(f), xOf(f), h - 4);
  }

  el("bw-am").textContent = bwAM.toFixed(0);
  el("bw-fm").textContent = bwFM.toFixed(0);
}

function drawAll() {
  drawWaves();
  drawSpectrum();
}

// ===== 參數變更 =====
function onParamsChange() {
  derive();
  el("r-m").textContent = "m " + state.m.toFixed(2);
  el("r-beta").textContent = "β " + state.beta.toFixed(1);
  el("badge-over").hidden = state.m <= 1;
  el("badge-slow").hidden = state.fc >= MIN_RATIO * state.fm;
  drawAll();
  updateAudio();
}

// ===== 動畫（reduced-motion 時預設暫停；捲出畫面時自動停） =====
const anim = animate((dt) => {
  state.tau = (state.tau + dt * 0.12) % 1000;
  drawWaves();
}, {
  button: el("btn-play"),
  onChange: (playing) => {
    // 暫停時聲音一起停住，播放時從原處接續
    if (actx) playing ? actx.resume() : actx.suspend();
  },
});

// ===== 聲音（比例放大到聽得出來：AM 像音量起伏，FM 像音高顫動） =====
let actx = null, audio = null, audioMode = null;
const btnAM = el("btn-am");
const btnFM = el("btn-fm");

function audioParams() {
  return {
    carrierHz: state.fc * PITCH,   // 200–800 Hz
    lfoHz: state.fm,               // 節奏不變：1–10 Hz
    amDepth: 0.5 * state.m,
    fmDevHz: state.dev * PITCH,    // 頻偏跟著音高一起升
    // 雜訊：AM 全部聽得到；FM 接收端的限幅器會削掉振幅雜訊，只剩一小部分
    noiseGain: state.noise * 0.8 * (audioMode === "fm" ? 0.15 : 1),
  };
}

function startAudio(mode) {
  if (!actx) actx = new (window.AudioContext || window.webkitAudioContext)();
  stopAudio(true);
  actx.resume();
  // 在暫停中按下播放聲音，就一併恢復動畫
  if (!anim.playing) anim.play();
  audioMode = mode;
  const p = audioParams();
  const now = actx.currentTime;

  const osc = actx.createOscillator();
  osc.frequency.value = p.carrierHz;
  const lfo = actx.createOscillator();
  lfo.frequency.value = p.lfoHz;
  const lfoGain = actx.createGain();
  const amGain = actx.createGain();
  const master = actx.createGain();
  master.gain.setValueAtTime(0, now);
  master.gain.linearRampToValueAtTime(0.18, now + 0.08);

  osc.connect(amGain).connect(master).connect(actx.destination);
  lfo.connect(lfoGain);

  if (mode === "am") {
    amGain.gain.value = 0.5;
    lfoGain.gain.value = p.amDepth;
    lfoGain.connect(amGain.gain);
  } else {
    amGain.gain.value = 0.6;
    lfoGain.gain.value = p.fmDevHz;
    lfoGain.connect(osc.frequency);
  }

  // 雜訊：一段循環的白噪音，經低通濾掉刺耳高頻後混入
  const len = actx.sampleRate * 2;
  const buf = actx.createBuffer(1, len, actx.sampleRate);
  const data = buf.getChannelData(0);
  for (let i = 0; i < len; i++) data[i] = Math.random() * 2 - 1;
  const noiseSrc = actx.createBufferSource();
  noiseSrc.buffer = buf;
  noiseSrc.loop = true;
  const noiseLP = actx.createBiquadFilter();
  noiseLP.type = "lowpass";
  noiseLP.frequency.value = 3500;
  const noiseGain = actx.createGain();
  noiseGain.gain.value = p.noiseGain;
  noiseSrc.connect(noiseLP).connect(noiseGain).connect(master);

  osc.start(); lfo.start(); noiseSrc.start();
  audio = { osc, lfo, lfoGain, master, noiseSrc, noiseGain };
  syncAudioButtons();
}

function stopAudio(immediate = false) {
  if (!audio) return;
  const { osc, lfo, master, noiseSrc } = audio;
  if (actx.state !== "running") {
    // 暫停中時間是凍結的，淡出排不上去，直接斷開
    master.disconnect();
    osc.stop(); lfo.stop(); noiseSrc.stop();
  } else {
    const now = actx.currentTime;
    const end = immediate ? now + 0.02 : now + 0.1;
    master.gain.cancelScheduledValues(now);
    master.gain.setValueAtTime(master.gain.value, now);
    master.gain.linearRampToValueAtTime(0, end);
    osc.stop(end + 0.01); lfo.stop(end + 0.01); noiseSrc.stop(end + 0.01);
  }
  audio = null;
  audioMode = null;
  syncAudioButtons();
}

function updateAudio() {
  if (!audio) return;
  const p = audioParams();
  const now = actx.currentTime;
  audio.osc.frequency.setTargetAtTime(p.carrierHz, now, 0.03);
  audio.lfo.frequency.setTargetAtTime(p.lfoHz, now, 0.03);
  audio.lfoGain.gain.setTargetAtTime(audioMode === "am" ? p.amDepth : p.fmDevHz, now, 0.03);
  audio.noiseGain.gain.setTargetAtTime(p.noiseGain, now, 0.03);
  syncPlayInfo();
}

function syncPlayInfo() {
  const info = el("play-info");
  info.hidden = !audioMode;
  if (audioMode) info.textContent = `播放音高 ×${PITCH}（${Math.round(state.fc * PITCH)} Hz）`;
}

function syncAudioButtons() {
  syncPlayInfo();
  btnAM.setAttribute("aria-pressed", String(audioMode === "am"));
  btnFM.setAttribute("aria-pressed", String(audioMode === "fm"));
  btnAM.textContent = audioMode === "am" ? "停止 AM" : "AM 的感覺";
  btnFM.textContent = audioMode === "fm" ? "停止 FM" : "FM 的感覺";
}

btnAM.addEventListener("click", () => (audioMode === "am" ? stopAudio() : startAudio("am")));
btnFM.addEventListener("click", () => (audioMode === "fm" ? stopAudio() : startAudio("fm")));

// ===== 啟動 =====
bindControls();
makeNoise();
onParamsChange();
// 大小改變、字型載入、主題切換時重畫
onRedraw(drawAll);

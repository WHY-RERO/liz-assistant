import { CoreScene, PALETTE } from "./scene.js";

const $ = (id) => document.getElementById(id);
const params = new URLSearchParams(location.search);
const PORT = params.get("port") || "8765";
const HAS_SFX = params.get("sfx") === "1";
const host = window.chrome && window.chrome.webview;
const toHost = (msg) => host && host.postMessage(msg);

const LABELS = {
  LISTENING: "DİNLİYORUM", SPEAKING: "KONUŞUYORUM", THINKING: "İŞLENİYOR", ERROR: "HATA",
  INITIALISING: "BAŞLATILIYOR", NO_KEY: "API ANAHTARI GEREKLİ", PAUSED: "BEKLEMEDE",
  MUTED: "MİKROFON KAPALI", OFFLINE: "ÇEKİRDEK BAĞLANTISI BEKLENİYOR",
};

const S = { connected: false, ever: false, state: "OFFLINE", visual: "", muted: false, paused: false, cam: false, sfx: true, mic: 0, out: 0 };

let scene = null;
try {
  scene = new CoreScene($("scene"));
} catch (e) {
  toHost({ cmd: "log", text: "WebGL baslatilamadi: " + e.message });
}

const sounds = {};
function sfx(name, vol = 0.35, loop = false) {
  if (!HAS_SFX || !S.sfx) return null;
  let a = sounds[name];
  if (!a) {
    a = new Audio(`https://liz.sfx/${name}.mp3`);
    sounds[name] = a;
  }
  a.loop = loop;
  a.volume = vol;
  try { a.currentTime = 0; } catch {}
  a.play().catch(() => {});
  return a;
}
function stopSfx(name) { const a = sounds[name]; if (a) { a.pause(); } }

function setStateVars(visual) {
  const col = (PALETTE[visual] || PALETTE.OFFLINE)[0];
  document.documentElement.style.setProperty("--state", col);
}

function applyVisual() {
  const visual = !S.connected ? "OFFLINE" : S.paused ? "PAUSED" : S.state;
  const label = S.muted && visual === "LISTENING" ? LABELS.MUTED : (LABELS[visual] || visual);
  $("state").textContent = label;
  setStateVars(S.muted && visual === "LISTENING" ? "PAUSED" : visual);
  if (scene) scene.setState(S.muted && visual === "LISTENING" ? "PAUSED" : visual);
  if (visual !== S.visual) {
    if (visual === "THINKING") sfx("Think", 0.18, true);
    else if (S.visual === "THINKING") stopSfx("Think");
    if (visual === "ERROR") sfx("Error", 0.35);
    if (scene && (visual === "SPEAKING" || visual === "LISTENING")) scene.pulse(0.5);
    S.visual = visual;
  }
  $("btn-mic").innerHTML = S.muted ? "&#xEC54;" : "&#xE720;";
  $("btn-mic").classList.toggle("active", S.muted);
  $("btn-pause").innerHTML = S.paused ? "&#xE768;" : "&#xE769;";
  $("btn-pause").classList.toggle("warn", S.paused);
  $("btn-cam").classList.toggle("active", S.cam);
  $("btn-sfx").innerHTML = S.sfx ? "&#xE767;" : "&#xE74F;";
}

let ws = null;
function connect() {
  try {
    ws = new WebSocket(`ws://127.0.0.1:${PORT}/`);
  } catch {
    setTimeout(connect, 1000);
    return;
  }
  ws.onopen = () => {
    S.connected = true;
    $("link-text").textContent = "ÇEKİRDEK ÇEVRİMİÇİ";
    document.querySelector(".link").classList.add("on");
    log("SYS", "Çekirdek bağlantısı kuruldu.");
    if (!S.ever) {
      S.ever = true;
      sfx("Done", 0.3);
      sfx("HUD", 0.08, true);
    }
    applyVisual();
  };
  ws.onclose = () => {
    if (S.connected) log("ERR", "Çekirdek bağlantısı koptu, yeniden deneniyor.");
    S.connected = false;
    $("link-text").textContent = "ÇEKİRDEK ARANIYOR";
    document.querySelector(".link").classList.remove("on");
    S.mic = S.out = 0;
    applyVisual();
    setTimeout(connect, 1000);
  };
  ws.onmessage = (ev) => {
    let m;
    try { m = JSON.parse(ev.data); } catch { return; }
    onMessage(m);
  };
}
const send = (obj) => { if (ws && ws.readyState === 1) ws.send(JSON.stringify(obj)); };

function onMessage(m) {
  switch (m.t) {
    case "hello":
      S.state = m.state || S.state; S.muted = !!m.muted; S.paused = !!m.paused; setCam(!!m.cam);
      if (m.brief) applyBrief(m.brief);
      applyVisual();
      break;
    case "state": S.state = m.v; applyVisual(); break;
    case "flags": S.muted = !!m.muted; S.paused = !!m.paused; applyVisual(); break;
    case "level": S.mic = S.muted || S.paused ? 0 : m.mic || 0; S.out = m.out || 0; break;
    case "activity": if (scene) scene.pulse(0.35); break;
    case "caption": caption(m.who, m.text); break;
    case "log": log(m.level || "SYS", m.text); break;
    case "focus": focusPanel(m.panel, m.ms || 4200); break;
    case "brief": applyBrief(m); break;
    case "sfx":
      if (m.name === "done") { sfx("Done", 0.3); if (scene) scene.pulse(1); }
      else if (m.name === "error") sfx("Error", 0.35);
      break;
    case "cam": setCam(!!m.active); break;
    case "yield": setCompact(true); break;
    case "front": if (compact) setCompact(false); toHost({ cmd: "front", hwnd: m.hwnd }); break;
    case "expand": setCompact(false); break;
    case "frame": if (S.cam && m.jpg) $("cam-img").src = "data:image/jpeg;base64," + m.jpg; break;
  }
}

let capTimer = 0;
function caption(who, text) {
  if (!text || !text.trim()) return;
  const el = $("caption");
  const user = who === "user";
  el.textContent = user ? `“${text.trim()}”` : text.trim();
  el.classList.toggle("user", user);
  el.classList.add("show");
  clearTimeout(capTimer);
  capTimer = setTimeout(() => el.classList.remove("show"), 7000);
}

const TAGS = { ERR: ["HATA", "err"], ERROR: ["HATA", "err"], WARN: ["UYARI", "warn"], TOOL: ["ARAÇ", "tool"], USER: ["SEN", "user"], AI: ["LİZ", ""], SYS: ["SİS", ""] };
const typing = [];
function log(level, text) {
  if (!text) return;
  const [tag, cls] = TAGS[(level || "SYS").toUpperCase()] || TAGS.SYS;
  const li = document.createElement("li");
  const now = new Date();
  li.innerHTML = `<time>${now.toTimeString().slice(0, 8)}</time><span class="tag ${cls}">${tag}</span><span class="msg"></span>`;
  $("log").appendChild(li);
  while ($("log").children.length > 6) $("log").firstChild.remove();
  typing.push({ el: li.querySelector(".msg"), text: String(text).replace(/\n/g, " "), i: 0 });
}
function typeStep() {
  const job = typing[0];
  if (!job) return;
  job.i = Math.min(job.text.length, job.i + 3);
  job.el.textContent = job.text.slice(0, job.i) + (job.i < job.text.length ? "▌" : "");
  if (job.i >= job.text.length) typing.shift();
}

function applyBrief(b) {
  if (b.weather) {
    $("w-temp").textContent = b.weather.primary || "--";
    $("w-city").textContent = (b.weather.city || "KONUM").toLocaleUpperCase("tr-TR");
    $("w-details").innerHTML = (b.weather.details || []).map((d) => `<li>${escapeHtml(d)}</li>`).join("");
  }
  if ("agenda" in b) $("agenda").textContent = b.agenda && b.agenda.trim() ? b.agenda : "Bugün için kayıtlı etkinlik yok.";
}
const escapeHtml = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

function focusPanel(name, ms) {
  const id = { system: "p-system", time: "p-time", weather: "p-weather", agenda: "p-agenda", calendar: "p-agenda", network: "p-net" }[name];
  const el = id && $(id);
  if (!el) return;
  el.classList.add("focus");
  setTimeout(() => el.classList.remove("focus"), ms);
}

let compact = false;
function setCompact(on) {
  if (on === compact) return;
  compact = on;
  document.body.classList.toggle("compact", on);
  toHost({ cmd: on ? "compact" : "expand" });
  if (scene) scene.setCompact(on);
}
addEventListener("dblclick", (e) => { if (compact) setCompact(false); });

function setCam(on) {
  S.cam = on;
  $("cam").classList.toggle("hidden", !on);
  if (!on) $("cam-img").removeAttribute("src");
  applyVisual();
}

class Spark {
  constructor(canvas, cap = 60, auto = false, colors = ["#00e5ff", "#ff9f1c"]) {
    this.c = canvas; this.cap = cap; this.auto = auto; this.colors = colors; this.a = []; this.b = [];
  }
  push(a, b) {
    this.a.push(a); if (this.a.length > this.cap) this.a.shift();
    if (b !== undefined) { this.b.push(b); if (this.b.length > this.cap) this.b.shift(); }
    this.draw();
  }
  draw() {
    const c = this.c, dpr = devicePixelRatio || 1, w = c.clientWidth, h = c.clientHeight;
    if (c.width !== w * dpr) { c.width = w * dpr; c.height = h * dpr; }
    const g = c.getContext("2d");
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.clearRect(0, 0, w, h);
    g.strokeStyle = "rgba(0,229,255,.1)"; g.lineWidth = 1;
    for (let i = 1; i < 4; i++) { g.beginPath(); g.moveTo(0, h * i / 4); g.lineTo(w, h * i / 4); g.stroke(); }
    let max = 1;
    if (this.auto) max = Math.max(1e-6, ...this.a, ...this.b) * 1.15;
    [[this.a, this.colors[0], true], [this.b, this.colors[1], false]].forEach(([d, col, fill]) => {
      if (d.length < 2) return;
      const step = w / (this.cap - 1), x0 = w - (d.length - 1) * step;
      g.beginPath();
      d.forEach((v, i) => { const x = x0 + i * step, y = h - Math.min(1, v / max) * (h - 2) - 1; i ? g.lineTo(x, y) : g.moveTo(x, y); });
      g.strokeStyle = col; g.lineWidth = 1.5; g.shadowColor = col; g.shadowBlur = 6; g.stroke(); g.shadowBlur = 0;
      if (fill) {
        g.lineTo(w, h); g.lineTo(x0, h); g.closePath();
        const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, col + "66"); gr.addColorStop(1, col + "00");
        g.fillStyle = gr; g.fill();
      }
    });
  }
}
const cpuSpark = new Spark($("cpu-spark"));
const netSpark = new Spark($("net-spark"), 60, true);

function setBar(id, v, mode = "load") {
  const el = $(id);
  v = Math.max(0, Math.min(1, v));
  let col = "var(--c1)";
  if (mode === "load") col = v > 0.85 ? "var(--danger)" : v > 0.65 ? "var(--amber)" : "var(--c1)";
  if (mode === "reserve") col = v < 0.15 ? "var(--danger)" : v < 0.3 ? "var(--amber)" : "var(--ok)";
  el.style.setProperty("--bc", col);
  el.querySelector("i").style.width = (v * 100).toFixed(1) + "%";
}
const rate = (k) => (k >= 1024 ? (k / 1024).toFixed(1) + " MB/s" : Math.round(k) + " KB/s");

function onStats(s) {
  const cpu = s.cpu || 0;
  $("cpu-text").textContent = Math.round(cpu * 100) + "%";
  const arc = $("cpu-arc");
  arc.style.strokeDashoffset = (264 * (1 - cpu)).toFixed(1);
  arc.style.setProperty("--gc", cpu > 0.85 ? "var(--danger)" : cpu > 0.65 ? "var(--amber)" : "var(--c1)");
  cpuSpark.push(cpu);
  setBar("ram-bar", s.ram);
  $("ram-text").textContent = `${(s.ramUsed || 0).toFixed(1)} / ${Math.round(s.ramTotal || 0)} GB`;
  setBar("disk-bar", s.disk);
  $("disk-text").textContent = `${Math.round((s.disk || 0) * 100)}% · ${Math.round(s.diskFree || 0)} GB BOŞ`;
  $("net-down").textContent = "▼ " + rate(s.down || 0);
  $("net-up").textContent = "▲ " + rate(s.up || 0);
  netSpark.push(s.down || 0, s.up || 0);
  if (s.battery >= 0) {
    setBar("bat-bar", s.battery / 100, "reserve");
    $("bat-text").textContent = s.battery + "%" + (s.charging ? " · ŞARJDA" : "");
  } else {
    setBar("bat-bar", 1, "reserve");
    $("bat-text").textContent = "AC GÜÇ";
  }
  const u = s.uptime || 0;
  $("uptime").textContent = `${String(Math.floor(u / 3600)).padStart(2, "0")}:${String(Math.floor(u / 60) % 60).padStart(2, "0")}:${String(u % 60).padStart(2, "0")}`;
}
if (host) host.addEventListener("message", (e) => { if (e.data && e.data.t === "stats") onStats(e.data); });

function clock() {
  const d = new Date();
  $("clock").textContent = d.toLocaleTimeString("tr-TR", { hour: "2-digit", minute: "2-digit" });
  $("secs").textContent = String(d.getSeconds()).padStart(2, "0");
  $("date").textContent = d.toLocaleDateString("tr-TR", { day: "2-digit", month: "long", year: "numeric", weekday: "long" }).toLocaleUpperCase("tr-TR").replace(/ (\S+)$/, " · $1");
  setBar("day-bar", (d.getHours() * 3600 + d.getMinutes() * 60 + d.getSeconds()) / 86400, "plain");
}
setInterval(clock, 250);
clock();

const scope = $("scope");
const sbuf = new Float32Array(180);
let shead = 0, sphase = 0;
function drawScope(dt, level) {
  sphase += dt * (6 + level * 18);
  sbuf[shead] = level; shead = (shead + 1) % sbuf.length;
  const dpr = devicePixelRatio || 1, w = scope.clientWidth, h = scope.clientHeight;
  if (scope.width !== w * dpr) { scope.width = w * dpr; scope.height = h * dpr; }
  const g = scope.getContext("2d");
  g.setTransform(dpr, 0, 0, dpr, 0, 0);
  g.clearRect(0, 0, w, h);
  const col = getComputedStyle(document.documentElement).getPropertyValue("--state").trim() || "#00e5ff";
  const n = sbuf.length, mid = h / 2;
  for (let layer = 2; layer >= 0; layer--) {
    g.beginPath();
    for (let i = 0; i < n; i++) {
      const lv = sbuf[(shead + i) % n], x = i / (n - 1) * w, edge = Math.sin(Math.PI * i / (n - 1));
      const amp = (0.05 + lv * 0.95) * (1 - layer * 0.28) * edge * (mid - 2);
      const y = mid + Math.sin(i * (0.17 + layer * 0.07) + sphase * (1 + layer * 0.4) + layer) * amp;
      i ? g.lineTo(x, y) : g.moveTo(x, y);
    }
    g.strokeStyle = layer === 0 ? "#ffffff" : col;
    g.globalAlpha = layer === 0 ? 0.95 : 0.55 - layer * 0.15;
    g.lineWidth = layer === 0 ? 1.6 : 1.2;
    g.shadowColor = col; g.shadowBlur = 10;
    g.stroke();
  }
  g.globalAlpha = 1; g.shadowBlur = 0;
}

let last = performance.now(), frames = 0, fpsT = 0, fpsReports = 0;
function frame(now) {
  const dt = Math.min(0.1, (now - last) / 1000);
  last = now;
  if (scene) {
    scene.setLevels(S.mic, S.out);
    scene.update(dt);
  }
  const lv = scene ? scene.activity : Math.max(S.mic, S.out);
  $("m-in").style.width = Math.min(100, S.mic * 110).toFixed(0) + "%";
  $("m-out").style.width = Math.min(100, S.out * 110).toFixed(0) + "%";
  drawScope(dt, lv);
  typeStep();
  frames++; fpsT += dt;
  if (fpsT >= 5) {
    const fps = frames / fpsT;
    if (fpsReports < 6) { toHost({ cmd: "log", text: `fps=${fps.toFixed(1)} ${innerWidth}x${innerHeight} dpr=${devicePixelRatio}` }); fpsReports++; }
    frames = 0; fpsT = 0;
  }
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);

const actions = {
  mic: () => send({ t: "toggle", what: "mute" }),
  pause: () => send({ t: "toggle", what: "pause" }),
  cam: () => send({ t: "toggle", what: "cam" }),
  sfx: () => {
    S.sfx = !S.sfx;
    if (!S.sfx) Object.values(sounds).forEach((a) => a.pause()); else sfx("HUD", 0.08, true);
    log("SYS", S.sfx ? "Efekt sesleri açık." : "Efekt sesleri kapalı.");
    send({ t: "toggle", what: "sfx", value: S.sfx });
    applyVisual();
  },
  full: () => toHost({ cmd: "fullscreen" }),
  min: () => toHost({ cmd: "minimize" }),
  power: () => { send({ t: "quit" }); setTimeout(() => toHost({ cmd: "close" }), 150); },
};
for (const [k, fn] of Object.entries(actions)) $("btn-" + k).addEventListener("click", fn);
$("topbar").addEventListener("mousedown", (e) => { if (e.button === 0 && !e.target.closest("button")) toHost({ cmd: "drag" }); });
$("topbar").addEventListener("dblclick", (e) => { if (!compact && !e.target.closest("button")) toHost({ cmd: "fullscreen" }); });
addEventListener("keydown", (e) => {
  const map = { F4: "mic", F5: "pause", F6: "cam", F7: "sfx", F11: "full" };
  if (map[e.key]) { e.preventDefault(); actions[map[e.key]](); }
  else if (e.key === "Escape") toHost({ cmd: "exitfullscreen" });
});
addEventListener("contextmenu", (e) => e.preventDefault());

[["topbar", 0], ["left", 250], ["right", 350], ["p-log", 500], ["center", 650]].forEach(([id, d]) => {
  const el = $(id);
  el.style.animationDelay = d + "ms";
  el.classList.add("intro");
});

log("SYS", "Arayüz başlatıldı. Çekirdek bekleniyor.");
applyVisual();
connect();

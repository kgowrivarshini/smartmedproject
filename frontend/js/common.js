/* Shared helpers used by every page: API calls, toast, voice, alarm sound, reminder polling. */
/* Storage that still works when the browser blocks site data (some college/managed PCs do).
   Falls back to window.name, which survives page changes inside the same tab. */
const store = (() => {
  try { localStorage.setItem("__t", "1"); localStorage.removeItem("__t"); return localStorage; } catch (e) { /* blocked */ }
  const read = () => { try { return JSON.parse(window.name || "{}") || {}; } catch (e) { return {}; } };
  return {
    getItem: k => (read()[k] ?? null),
    setItem: (k, v) => { const o = read(); o[k] = String(v); window.name = JSON.stringify(o); },
    removeItem: k => { const o = read(); delete o[k]; window.name = JSON.stringify(o); },
  };
})();
const LS = { token: "smartmed_token", lang: "smartmed_lang" };
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
// Escape text before putting it into HTML (prevents script injection)
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

/* ---- talking to the backend (REST + Bearer token) ---- */
async function api(path, method = "GET", body = null, auth = true) {
  const headers = { "Content-Type": "application/json" };
  if (auth) headers.Authorization = "Bearer " + store.getItem(LS.token);
  let res;
  try { res = await fetch(API_BASE + path, { method, headers, body: body ? JSON.stringify(body) : undefined }); }
  catch (e) { throw new Error("Cannot reach the server. Is the backend running at " + API_BASE + " ?"); }
  if (res.status === 401 && auth) { store.removeItem(LS.token); location.href = "login.html"; throw new Error("Please log in again"); }
  const data = res.status === 204 ? null : await res.json().catch(() => null);
  if (!res.ok) {
    let msg = data && data.detail;
    if (Array.isArray(msg)) msg = msg.map(m => (m.loc || []).slice(-1)[0] + ": " + m.msg.replace("Value error, ", "")).join("; ");
    throw new Error(msg || "Request failed (" + res.status + ")");
  }
  return data;
}

/* ---- small UI helpers ---- */
function toast(msg, isError = false) {
  let t = $("#toast"); if (!t) { t = document.createElement("div"); t.id = "toast"; document.body.appendChild(t); }
  t.textContent = msg; t.className = isError ? "err" : ""; t.style.display = "block";
  clearTimeout(t._h); t._h = setTimeout(() => t.style.display = "none", 3500);
}
function confirmBox(message, yes = "Yes", no = "Cancel") {   // returns a Promise<boolean>
  return new Promise(resolve => {
    const m = document.createElement("div"); m.className = "modal";
    m.innerHTML = `<div><p>${esc(message)}</p><button class="btn red" data-y>${esc(yes)}</button><button class="btn ghost" data-n>${esc(no)}</button></div>`;
    m.onclick = e => { if (e.target.dataset.y !== undefined) { m.remove(); resolve(true); } else if (e.target.dataset.n !== undefined || e.target === m) { m.remove(); resolve(false); } };
    document.body.appendChild(m);
  });
}
function infoBox(html) { const m = document.createElement("div"); m.className = "modal"; m.innerHTML = `<div>${html}<button class="btn">OK</button></div>`; m.onclick = e => { if (e.target.tagName === "BUTTON" || e.target === m) m.remove(); }; document.body.appendChild(m); }
function fmtTime(t) { const [h, m] = t.split(":").map(Number); return `${h % 12 || 12}:${String(m).padStart(2, "0")} ${h < 12 ? "AM" : "PM"}`; }
const qs = new URLSearchParams(location.search);
function logout() { store.removeItem(LS.token); location.href = "login.html"; }

/* ---- voice (browser text-to-speech) ---- */
const LANGS = { te: { code: "te-IN", label: "తెలుగు" }, en: { code: "en-IN", label: "English" }, hi: { code: "hi-IN", label: "हिंदी" } };
function reminderText(lang, name, dose, time) {
  const t = fmtTime(time);
  if (lang === "te") return `ఇప్పుడు ${name} వేసుకునే సమయం. మోతాదు ${dose}. సమయం ${t}.`;
  if (lang === "hi") return `अब ${name} लेने का समय है। खुराक ${dose}। समय ${t}।`;
  return `It is time to take ${name}. Dosage: ${dose}. Scheduled time: ${t}.`;
}
function speak(text, lang) {
  if (!("speechSynthesis" in window)) { toast("Voice is not supported in this browser", true); return false; }
  const code = LANGS[lang].code, voices = speechSynthesis.getVoices();
  const v = voices.find(v => v.lang.replace("_", "-").toLowerCase() === code.toLowerCase()) || voices.find(v => v.lang.toLowerCase().startsWith(lang));
  const u = new SpeechSynthesisUtterance(text); u.lang = code; u.rate = 0.9;
  if (v) u.voice = v; else if (lang !== "en" && voices.length) toast("No " + LANGS[lang].label + " voice found on this device. Install one in system settings.", true);
  speechSynthesis.cancel(); speechSynthesis.speak(u); return true;
}
if ("speechSynthesis" in window) speechSynthesis.getVoices();   // warm up the voice list
function beep(n = 3) {                                           // simple alarm sound
  try { const ctx = new (window.AudioContext || window.webkitAudioContext)();
    for (let i = 0; i < n; i++) { const o = ctx.createOscillator(), g = ctx.createGain(); o.connect(g); g.connect(ctx.destination); o.frequency.value = 880; g.gain.value = .2; o.start(ctx.currentTime + i * .4); o.stop(ctx.currentTime + i * .4 + .2); } } catch (e) {}
}

/* ---- reminder polling: asks the server every 15 s whether a medicine is due ---- */
function startReminderPoller() {
  const check = async () => {
    try {
      for (const c of await api("/reminders/due")) {
        const key = "alerted_" + c.id + "_" + (c.snoozed_until || "");
        if (store.getItem(key)) continue;
        store.setItem(key, "1");
        if ("Notification" in window && Notification.permission === "granted") new Notification("SmartMed", { body: "Time to take " + c.medicine_name });
        location.href = "reminder_alert.html?id=" + c.id; return;
      }
    } catch (e) { /* ignore temporary network errors */ }
  };
  if ("Notification" in window && Notification.permission === "default") Notification.requestPermission();
  check(); setInterval(check, 15000);
}

document.addEventListener("DOMContentLoaded", () => {
  const b = document.body, token = store.getItem(LS.token);
  if (b.dataset.protected === "1" && !token) { location.href = "login.html"; return; }
  $$("[data-logout]").forEach(a => a.onclick = e => { e.preventDefault(); logout(); });
  const mb = $("#menuBtn"); if (mb) mb.onclick = () => $("#menu").classList.toggle("hidden");
  if (b.dataset.poll === "1" && token) startReminderPoller();
  const fn = (typeof Pages !== "undefined") && Pages[b.dataset.page];
  if (fn) fn().catch(e => toast(e.message, true));
});

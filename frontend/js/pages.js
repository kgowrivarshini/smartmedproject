/* One function per screen. common.js calls Pages[<data-page>]() when the page loads. */
const STATUS = { confirmed: "Taken ✓", confirmed_late: "Taken ✓", pending: "Waiting", snoozed: "Snoozed", not_confirmed: "Not Confirmed", upcoming: "Upcoming" };
const ICONS = ["💊", "☀️", "🦴", "🧴", "💉"];
const DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const val = id => $("#" + id).value.trim();

const Pages = {
  /* Screen 1 - Login */
  async login() {
    $("#togglePw").onclick = () => { const p = $("#password"); p.type = p.type === "password" ? "text" : "password"; };
    $("#forgot").onclick = e => { e.preventDefault(); toast("Password reset is not part of this demo. Use the sample login or register again."); };
    $("#loginForm").onsubmit = async e => {
      e.preventDefault();
      try {
        const r = await api("/auth/login", "POST", { identifier: val("identifier"), password: $("#password").value }, false);
        store.setItem(LS.token, r.access_token); store.setItem(LS.lang, r.language);
        location.href = "dashboard.html";
      } catch (err) { toast(err.message, true); }
    };
  },

  /* Screen 2 - Registration */
  async register() {
    $("#regForm").onsubmit = async e => {
      e.preventDefault();
      const body = {
        full_name: val("full_name"), age: parseInt(val("age")), gender: (document.querySelector("input[name=gender]:checked") || {}).value,
        blood_group: val("blood_group") || null, mobile: val("mobile"), email: val("email") || null, password: $("#password").value,
        language: val("language"), guardian_name: val("g_name"), relationship: val("g_rel"), guardian_mobile: val("g_mobile"),
        guardian_email: val("g_email") || null, notify_guardian: $("#notify_guardian").checked,
        voice_enabled: $("#voice_enabled").checked, alarm_enabled: $("#alarm_enabled").checked, family_alerts: $("#family_alerts").checked,
      };
      if (!body.gender) return toast("Please choose a gender", true);
      try {
        const r = await api("/auth/register", "POST", body, false);
        store.setItem(LS.token, r.access_token); store.setItem(LS.lang, r.language);
        location.href = "dashboard.html";
      } catch (err) { toast(err.message, true); }
    };
  },

  /* Screen 3 - Dashboard */
  async dashboard() {
    const d = await api("/reminders/dashboard");
    store.setItem(LS.lang, d.patient.language);
    $("#welcome").textContent = "Hello, " + d.patient.full_name + "!";
    const s = d.summary;
    $("#sTaken").textContent = s.taken; $("#sPending").textContent = s.total - s.taken - s.missed; $("#sMissed").textContent = s.missed;
    const n = d.next;
    $("#nextBox").innerHTML = n ? `<b>${esc(n.medicine_name)}</b> · ${esc(n.dosage)}<br><span class="muted">at ${fmtTime(n.time)}</span>` : "No more medicines today 🎉";
    $("#schedule").innerHTML = d.schedule.length ? d.schedule.map((i, k) => `
      <div class="row"><span class="ico">${ICONS[k % ICONS.length]}</span>
      <div class="info"><b>${esc(i.medicine_name)}</b><small>${fmtTime(i.time)} · ${esc(i.dosage)}</small></div>
      <span class="badge ${esc(i.status)}">${STATUS[i.status] || i.status}</span></div>`).join("") : `<p class="muted">No medicines scheduled today. Add one from My Medicines.</p>`;
    const g = d.guardian;
    $("#guardian").innerHTML = g ? `<b>${esc(g.name)}</b> (${esc(g.relationship)})<br><a class="link" href="tel:${esc(g.mobile)}">📞 ${esc(g.mobile)}</a>` : "No guardian saved";
    const left = s.total - s.taken;
    $("#banner").innerHTML = s.missed ? `<b>⚠️</b><div><b>${s.missed} medicine(s) not confirmed</b><br><span class="muted">Please check with your guardian</span></div>`
      : left ? `<b>⏰</b><div><b>${left} medicine(s) left today</b><br><span class="muted">Stay on schedule</span></div>`
      : `<b>✅</b><div><b>You're all set!</b><br><span class="muted">Stay healthy always ❤️</span></div>`;
  },

  /* Screen 4 - My Medicines */
  async medicines() {
    const load = async () => {
      const list = await api("/medicines");
      $("#list").innerHTML = list.length ? list.map((m, k) => `
        <div class="row"><span class="ico">${ICONS[k % ICONS.length]}</span>
        <div class="info"><b>${esc(m.name)}</b><small>${fmtTime(m.time)} · ${esc(m.dosage)}${m.repeat === "weekly" ? " · " + m.weekdays.map(d => DAYS[d]).join(",") : ""}</small></div>
        <div class="acts"><a class="iconbtn" href="add_medicine.html?id=${m.id}" title="Edit">✏️</a><button class="iconbtn" data-del="${m.id}" title="Delete">🗑️</button></div></div>`).join("")
        : `<p class="muted center">No medicines yet. Tap "Add Medicine".</p>`;
    };
    $("#list").onclick = async e => {
      const id = e.target.closest("[data-del]")?.dataset.del; if (!id) return;
      if (await confirmBox("Delete this medicine and its reminders?", "Delete")) { await api("/medicines/" + id, "DELETE"); toast("Medicine deleted"); load(); }
    };
    await load();
  },

  /* Screen 5 - Add / Edit Medicine */
  async add_medicine() {
    const id = qs.get("id");
    $("#days").innerHTML = DAYS.map((d, i) => `<button type="button" class="chip" data-d="${i}">${d}</button>`).join("");
    $("#days").onclick = e => e.target.dataset.d !== undefined && e.target.classList.toggle("active");
    const sync = () => $("#days").classList.toggle("hidden", val("repeat") !== "weekly");
    $("#repeat").onchange = sync;
    if (id) {
      $("#title").textContent = "Edit Medicine";
      const m = await api("/medicines/" + id);
      $("#name").value = m.name; $("#dosage").value = m.dosage; $("#time").value = m.time; $("#repeat").value = m.repeat;
      $("#food").value = m.food_timing; $("#notes").value = m.notes || "";
      $$("#days .chip").forEach(c => c.classList.toggle("active", m.weekdays.includes(+c.dataset.d)));
    }
    sync();
    $("#medForm").onsubmit = async e => {
      e.preventDefault();
      const body = { name: val("name"), dosage: val("dosage"), time: val("time"), repeat: val("repeat"), food_timing: val("food"),
        notes: val("notes") || null, weekdays: $$("#days .chip.active").map(c => +c.dataset.d) };
      try { await api(id ? "/medicines/" + id : "/medicines", id ? "PUT" : "POST", body); toast("Reminder saved"); setTimeout(() => location.href = "medicines.html", 600); }
      catch (err) { toast(err.message, true); }
    };
  },

  /* Screen 6 - Voice Assistant */
  async voice_reminder() {
    let lang = store.getItem(LS.lang) || "en";
    const paint = () => $$(".langs .chip").forEach(c => c.classList.toggle("active", c.dataset.l === lang));
    paint();
    $(".langs").onclick = async e => {
      const l = e.target.dataset.l; if (!l) return;
      lang = l; store.setItem(LS.lang, l); paint();
      speak(reminderText(l, "Paracetamol", "1", "09:00"), l);      // quick voice preview
      api("/profile", "PUT", { language: l }).catch(() => {});      // remember the choice on the server
    };
    const nextMed = async () => (await api("/reminders/dashboard")).next || { medicine_name: "Paracetamol", dosage: "1 Tablet", time: "09:00" };
    $("#play").onclick = async () => { const n = await nextMed(); speak(reminderText(lang, n.medicine_name, n.dosage, n.time), lang); };
    $("#test").onclick = async () => { try { const c = await api("/reminders/demo-trigger", "POST", {}); location.href = "reminder_alert.html?id=" + c.id; } catch (e) { toast(e.message, true); } };
    $("#micBtn").onclick = () => {                                  // voice commands: "next medicine", "SOS"
      const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (!SR) return toast("Speech recognition is not supported in this browser (try Chrome)", true);
      const r = new SR(); r.lang = LANGS[lang].code; $("#micBtn").classList.add("listening");
      r.onresult = async ev => {
        const t = ev.results[0][0].transcript.toLowerCase(); toast("Heard: " + t);
        if (/sos|emergency|help/.test(t)) location.href = "sos.html";
        else if (/medicine|next|tablet|మందు|दवा|दवाई/.test(t)) { const n = await nextMed(); speak(reminderText(lang, n.medicine_name, n.dosage, n.time), lang); }
      };
      r.onend = () => $("#micBtn").classList.remove("listening"); r.onerror = () => toast("Could not hear you. Allow microphone access.", true); r.start();
    };
  },

  /* Screen 7 - Reminder Alert */
  async reminder_alert() {
    const id = qs.get("id"); let c = await api("/reminders/" + id);
    $("#medName").textContent = c.medicine_name; $("#medTime").textContent = "at " + fmtTime(c.time); $("#medDose").textContent = c.dosage;
    const say = () => { beep(); speak(reminderText(c.language, c.medicine_name, c.dosage, c.time), c.language); };
    say(); $("#again").onclick = say;                               // browsers may block sound until the first tap
    const ring = setInterval(say, 30000);
    const tick = setInterval(async () => {
      c = await api("/reminders/" + id).catch(() => c);
      const left = Math.max(0, Math.round((new Date(c.deadline_at) - new Date()) / 1000));
      $("#timer").textContent = c.status === "snoozed" ? "Snoozed - will ring again soon" : `Please confirm within ${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")}`;
      if (c.status === "not_confirmed") location.href = "family_alert.html?id=" + id;
      if (c.status === "confirmed") location.href = "dashboard.html";
    }, 3000);
    $("#took").onclick = async () => { clearInterval(ring); clearInterval(tick); speechSynthesis.cancel(); await api(`/reminders/${id}/confirm`, "POST"); toast("Great! Recorded as taken ✓"); setTimeout(() => location.href = "dashboard.html", 800); };
    $("#snooze").onclick = async () => { clearInterval(ring); clearInterval(tick); speechSynthesis.cancel(); await api(`/reminders/${id}/snooze`, "POST", {}); toast("Snoozed. I will remind you again."); setTimeout(() => location.href = "dashboard.html", 800); };
  },

  /* Screen 8 - Family / Guardian Alert */
  async family_alert() {
    const id = qs.get("id"); const c = await api("/reminders/" + id);
    $("#patient").textContent = "Patient: " + c.patient_name; $("#fTime").textContent = `${c.medicine_name} · ${fmtTime(c.time)}`;
    $("#fStatus").textContent = c.status === "confirmed" ? "Taken late ✓" : "Status: Not Confirmed";
    const g = c.guardian; if (g) { $("#call").href = "tel:" + g.mobile; $("#gName").textContent = "Guardian: " + g.name; }
    const show = async () => {
      const list = await api("/notifications?confirmation_id=" + id);
      $("#log").innerHTML = list.map(n => `<div class="row"><span class="ico">${n.channel === "sms" ? "💬" : "✉️"}</span><div class="info"><b>${n.channel.toUpperCase()} to ${esc(n.recipient)}</b><small>${n.status === "demo_logged" ? "DEMO MODE - saved only, not really sent" : esc(n.status)}</small></div></div>`).join("") || `<p class="muted">No alert sent yet.</p>`;
    };
    const send = ch => async () => { try { await api("/notifications/guardian", "POST", { confirmation_id: +id, channel: ch }); toast("Guardian alert recorded"); show(); } catch (e) { toast(e.message, true); } };
    $("#notify").onclick = send("email"); $("#sms").onclick = send("sms");
    $("#late").onclick = async () => { await api(`/reminders/${id}/confirm`, "POST"); toast("Marked as taken"); setTimeout(() => location.href = "dashboard.html", 700); };
    show();
  },

  /* Screen 9 - Doctors & Appointments */
  async doctors() {
    let doctors = [], doc = null, day = null, slot = null;
    const iso = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
    const drawDocs = () => $("#docList").innerHTML = doctors.map(d => `<div class="card doc"><span class="ico">🩺</span>
      <div class="info"><b>${esc(d.name)}</b><span class="demo-tag">DEMO</span><br><small>${esc(d.specialization)}</small><br><small>⭐ ${d.rating} · Available</small></div></div>
      <button class="btn small" data-pick="${d.id}">Book Appointment</button>`).join("") || `<p class="muted">No doctors found.</p>`;
    const loadDocs = async () => { doctors = await api("/doctors?search=" + encodeURIComponent(val("search"))); drawDocs(); };
    const drawAppts = async () => {
      const a = await api("/appointments");
      $("#appts").innerHTML = a.map(x => `<div class="row"><span class="ico">📅</span><div class="info"><b>${esc(x.doctor)}</b><small>${x.date} · ${fmtTime(x.slot)} · ${esc(x.specialization)}</small></div><button class="iconbtn" data-cancel="${x.id}">✖</button></div>`).join("") || `<p class="muted">No appointments booked yet.</p>`;
    };
    const loadSlots = async () => {
      slot = null; const r = await api(`/doctors/${doc.id}/availability?date=${day}`);
      $("#slots").innerHTML = r.slots.length ? r.slots.map(s => `<button class="chip" data-slot="${s.slot}" ${s.available ? "" : "disabled"}>${fmtTime(s.slot)}</button>`).join("") : `<p class="muted">Doctor is not available on this day.</p>`;
    };
    $("#search").oninput = loadDocs;
    $("#docList").onclick = e => {
      const id = e.target.dataset.pick; if (!id) return;
      doc = doctors.find(d => d.id == id); $("#booking").classList.remove("hidden"); $("#selDoc").textContent = doc.name + " - " + doc.specialization;
      $("#dates").innerHTML = [...Array(7)].map((_, i) => { const d = new Date(); d.setDate(d.getDate() + i); return `<button class="chip ${i ? "" : "active"}" data-date="${iso(d)}">${d.toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short" })}</button>`; }).join("");
      day = iso(new Date()); loadSlots(); $("#booking").scrollIntoView({ behavior: "smooth" });
    };
    $("#dates").onclick = e => { if (!e.target.dataset.date) return; day = e.target.dataset.date; $$("#dates .chip").forEach(c => c.classList.toggle("active", c === e.target)); loadSlots(); };
    $("#slots").onclick = e => { if (!e.target.dataset.slot) return; slot = e.target.dataset.slot; $$("#slots .chip").forEach(c => c.classList.toggle("active", c === e.target)); };
    $("#book").onclick = async () => {
      if (!slot) return toast("Please choose a time slot", true);
      try {
        const a = await api("/appointments", "POST", { doctor_id: doc.id, date: day, slot });
        infoBox(`<p style="font-size:44px;margin:0">✅</p><p><b>Appointment confirmed</b></p><p>${esc(a.doctor)}<br>${a.date} at ${fmtTime(a.slot)}</p><p class="muted">Demo booking - not a real clinic appointment</p>`);
        $("#booking").classList.add("hidden"); drawAppts();
      } catch (err) { toast(err.message, true); loadSlots(); }
    };
    $("#appts").onclick = async e => { const id = e.target.dataset.cancel; if (id && await confirmBox("Cancel this appointment?", "Cancel appointment", "Keep it")) { await api("/appointments/" + id, "DELETE"); drawAppts(); } };
    await loadDocs(); await drawAppts();
  },

  /* Screen 10 - SOS / Emergency */
  async sos() {
    const p = await api("/profile"); const g = p.guardian;
    if (g) $("#call").href = "tel:" + g.mobile; else $("#call").classList.add("hidden");
    const draw = async () => {
      const cs = await api("/emergency-contacts");
      $("#contacts").innerHTML = (g ? `<div class="row"><span class="ico">👤</span><div class="info"><b>${esc(g.name)} (Guardian)</b><small>${esc(g.mobile)}</small></div><a class="iconbtn" href="tel:${esc(g.mobile)}">📞</a></div>` : "") +
        cs.map(c => `<div class="row"><span class="ico">☎️</span><div class="info"><b>${esc(c.name)}</b><small>${esc(c.mobile)}</small></div><a class="iconbtn" href="tel:${esc(c.mobile)}">📞</a><button class="iconbtn" data-del="${c.id}">🗑️</button></div>`).join("");
    };
    $("#contacts").onclick = async e => { const id = e.target.dataset.del; if (id) { await api("/emergency-contacts/" + id, "DELETE"); draw(); } };
    $("#addContact").onsubmit = async e => {
      e.preventDefault();
      try { await api("/emergency-contacts", "POST", { name: val("cName"), mobile: val("cMobile") }); e.target.reset(); draw(); toast("Contact added"); } catch (err) { toast(err.message, true); }
    };
    $("#sosBtn").onclick = async () => {
      if (!(await confirmBox("Send an emergency alert to your guardian and emergency contacts now?", "Yes, send SOS", "No, cancel"))) return;
      try { const r = await api("/sos/trigger", "POST", { confirm: true }); infoBox(`<p style="font-size:44px;margin:0">🚨</p><p><b>SOS sent to ${r.alerted} contact(s)</b></p><p class="muted">${r.notifications.some(n => n.status === "demo_logged") ? "DEMO MODE: messages were saved, not really sent. Call your guardian now." : "Call your guardian now."}</p>`); }
      catch (err) { toast(err.message, true); }
    };
    draw();
  },
};

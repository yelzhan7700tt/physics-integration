// Accounts (Supabase Auth) + cloud sync of reading progress and test results.
import { createClient } from "https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2/+esm";

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const icon = id => `<svg class="icon" aria-hidden="true"><use href="#${id}"/></svg>`;
const cfg = window.PI_CONFIG || {};
const configured = /^https:\/\/.+/.test(cfg.supabaseUrl || "") && (cfg.supabaseAnonKey || "").length > 20;
const sb = configured ? createClient(cfg.supabaseUrl, cfg.supabaseAnonKey, { auth: { persistSession: true, detectSessionInUrl: true } }) : null;

const SUBJECTS = { bio: "Биология", math: "Математика", chem: "Химия", inf: "Информатика", hist: "Тарих", pe: "Дене шынықтыру" };
const ROLES = { student: "Студент", pupil: "Оқушы", teacher: "Мұғалім" };
const local = {
  get(k, d) { try { return JSON.parse(localStorage.getItem("pi:" + k)) ?? d; } catch { return d; } },
  set(k, v) { try { localStorage.setItem("pi:" + k, JSON.stringify(v)); } catch {} }
};

const ERR = [
  [/invalid login credentials/i, "Email немесе құпиясөз қате."],
  [/already registered|already been registered|user already exists/i, "Бұл email бұрын тіркелген. Кіріп көріңіз немесе құпиясөзді қалпына келтіріңіз."],
  [/email not confirmed/i, "Email әлі расталмаған. Поштаңызға келген хатты ашып, сілтемені басыңыз."],
  [/password should be at least|at least 6/i, "Құпиясөз кемінде 8 таңбадан тұруы керек."],
  [/rate limit|too many|security purposes/i, "Тым көп әрекет. Бір минуттан кейін қайталап көріңіз."],
  [/same password|different from the old/i, "Жаңа құпиясөз ескісінен өзгеше болуы керек."],
  [/invalid email|unable to validate email/i, "Email дұрыс емес."],
  [/failed to fetch|network/i, "Байланыс жоқ. Интернетті тексеріп, қайталаңыз."],
];
const human = e => { const m = e?.message || String(e); for (const [r, t] of ERR) if (r.test(m)) return t; return "Қате орын алды: " + m; };
const safeNext = () => { const n = new URLSearchParams(location.search).get("next"); return n && n.startsWith("/") && !n.startsWith("//") ? n : "/account/"; };

/* ---------------- header ---------------- */
function renderHeader(user, profile) {
  const slot = $("#authSlot"); if (!slot) return;
  if (!user) {
    slot.innerHTML = `<a class="btn btn-primary btn-sm" href="/login/?next=${encodeURIComponent(location.pathname)}">${icon("i-user")}<span>Кіру</span></a>`;
    return;
  }
  const name = profile?.full_name || user.email;
  const ini = (name.trim()[0] || "?").toUpperCase();
  slot.innerHTML = `<div class="user-menu"><button class="avatar-btn" id="userBtn" aria-expanded="false" aria-controls="userDd" aria-label="Аккаунт мәзірі: ${esc(name)}"><span class="avatar">${esc(ini)}</span></button>
  <div class="user-dd" id="userDd"><div class="who"><b>${esc(name)}</b><span>${esc(user.email)}</span></div>
  <a href="/account/">${icon("i-user")}Жеке кабинет</a><button type="button" id="logoutBtn">${icon("i-logout")}Шығу</button></div></div>`;
  const b = $("#userBtn"), dd = $("#userDd");
  b.addEventListener("click", e => { e.stopPropagation(); const o = dd.classList.toggle("open"); b.setAttribute("aria-expanded", o); });
  document.addEventListener("click", e => { if (!e.target.closest(".user-menu")) { dd.classList.remove("open"); b.setAttribute("aria-expanded", "false"); } });
  addEventListener("keydown", e => { if (e.key === "Escape" && dd.classList.contains("open")) { dd.classList.remove("open"); b.setAttribute("aria-expanded", "false"); b.focus(); } });
  $("#logoutBtn").addEventListener("click", logout);
}
async function logout() {
  await sb.auth.signOut();
  localStorage.removeItem("pi:read"); Object.keys(localStorage).filter(k => k.startsWith("pi:best:")).forEach(k => localStorage.removeItem(k));
  location.href = "/";
}

/* ---------------- form helpers ---------------- */
function setErr(input, msg) {
  const id = input.id + "-err"; let el = document.getElementById(id);
  if (!el) { el = document.createElement("p"); el.id = id; el.className = "f-err"; input.closest(".field").append(el); }
  el.textContent = msg || ""; el.hidden = !msg;
  input.setAttribute("aria-invalid", msg ? "true" : "false");
  const d = new Set((input.getAttribute("aria-describedby") || "").split(" ").filter(Boolean));
  msg ? d.add(id) : d.delete(id); input.setAttribute("aria-describedby", [...d].join(" "));
}
const RULES = {
  email: v => !v ? "Email енгізіңіз." : !/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v) ? "Email дұрыс емес, мысалы: name@mail.kz" : "",
  password: v => !v ? "Құпиясөзді енгізіңіз." : "",
  newpass: v => !v ? "Құпиясөз ойлап табыңыз." : v.length < 8 ? "Кемінде 8 таңба болуы керек." : "",
  name: v => !v.trim() ? "Аты-жөніңізді жазыңыз." : v.length > 120 ? "Тым ұзын." : "",
};
function validate(form) {
  const bad = [];
  $$("[data-rule]", form).forEach(i => {
    let m = RULES[i.dataset.rule](i.value);
    if (!m && i.dataset.match) m = i.value !== form.elements[i.dataset.match].value ? "Құпиясөздер сәйкес келмейді." : "";
    setErr(i, m); if (m) bad.push(i);
  });
  return bad;
}
function wireForm(form, onSubmit) {
  $$("[data-rule]", form).forEach(i => {
    i.addEventListener("blur", () => { if (i.value) { const m = RULES[i.dataset.rule](i.value); setErr(i, m); } });
    i.addEventListener("input", () => { if (i.getAttribute("aria-invalid") === "true") setErr(i, RULES[i.dataset.rule](i.value)); });
  });
  $$(".pw-toggle", form).forEach(t => t.addEventListener("click", () => {
    const i = t.previousElementSibling, show = i.type === "password";
    i.type = show ? "text" : "password"; t.setAttribute("aria-pressed", show); t.setAttribute("aria-label", show ? "Құпиясөзді жасыру" : "Құпиясөзді көрсету");
    t.innerHTML = icon(show ? "i-eye-off" : "i-eye");
  }));
  form.addEventListener("submit", async e => {
    e.preventDefault();
    const box = $(".form-msg", form); box.hidden = true;
    const bad = validate(form);
    if (bad.length) { bad[0].focus(); return; }
    if (!sb) return msg(form, "err", "Тіркелу жүйесі әлі қосылмаған (Supabase баптаулары енгізілмеген).");
    const btn = $("button[type=submit]", form), label = btn.innerHTML;
    btn.disabled = true; btn.innerHTML = `<span class="spin" aria-hidden="true"></span>Күте тұрыңыз…`;
    try { await onSubmit(form.elements); }
    catch (err) { msg(form, "err", human(err)); }
    finally { btn.disabled = false; btn.innerHTML = label; }
  });
}
function msg(form, type, text) {
  const box = $(".form-msg", form);
  box.className = "form-msg " + type; box.innerHTML = (type === "ok" ? icon("i-check-c") : icon("i-alert")) + `<span>${text}</span>`;
  box.hidden = false; box.focus();
}

/* ---------------- pages ---------------- */
function pageLogin() {
  const f = $("#loginForm"); if (!f) return;
  wireForm(f, async el => {
    const { error } = await sb.auth.signInWithPassword({ email: el.email.value.trim(), password: el.password.value });
    if (error) throw error;
    location.href = safeNext();
  });
}
function pageSignup() {
  const f = $("#signupForm"); if (!f) return;
  wireForm(f, async el => {
    const { data, error } = await sb.auth.signUp({
      email: el.email.value.trim(), password: el.password.value,
      options: { data: { full_name: el.name.value.trim(), role: el.role.value }, emailRedirectTo: location.origin + "/account/" }
    });
    if (error) throw error;
    if (data.session) { location.href = "/account/"; return; }
    if (data.user && Array.isArray(data.user.identities) && data.user.identities.length === 0) throw new Error("User already registered");
    const mail = el.email.value.trim();
    f.reset();
    msg(f, "ok", `Тіркелу сәтті! <b>${esc(mail)}</b> поштасына растау хаты жіберілді. Хаттағы сілтемені басқаннан кейін кіре аласыз.`);
  });
}
function pageReset() {
  const f = $("#resetForm"); if (!f) return;
  wireForm(f, async el => {
    const { error } = await sb.auth.resetPasswordForEmail(el.email.value.trim(), { redirectTo: location.origin + "/update-password/" });
    if (error) throw error;
    msg(f, "ok", "Егер бұл email тіркелген болса, оған құпиясөзді қалпына келтіру сілтемесі жіберілді. Поштаңызды тексеріңіз.");
  });
}
function pageUpdate(session) {
  const f = $("#updateForm"); if (!f) return;
  if (!session && sb) msg(f, "err", "Сілтеме ескірген немесе жарамсыз. <a href=\"/reset/\">Жаңа сілтеме сұраңыз</a>.");
  wireForm(f, async el => {
    const { error } = await sb.auth.updateUser({ password: el.password.value });
    if (error) throw error;
    msg(f, "ok", "Құпиясөз жаңартылды. Жеке кабинетке бағыттап жатырмыз…");
    setTimeout(() => location.href = "/account/", 1400);
  });
}

async function pageAccount(user, profile) {
  const root = $("#account"); if (!root) return;
  if (!sb) { root.innerHTML = `<div class="card">${icon("i-alert")} Тіркелу жүйесі әлі қосылмаған.</div>`; return; }
  if (!user) { location.replace("/login/?next=/account/"); return; }
  const [{ data: results }, { data: prog }] = await Promise.all([
    sb.from("test_results").select("subject,score,total,percent,created_at").order("created_at", { ascending: false }).limit(50),
    sb.from("lecture_progress").select("lecture")
  ]);
  const read = (prog || []).map(r => r.lecture).sort((a, b) => a - b);
  const best = {}; (results || []).forEach(r => { best[r.subject] = Math.max(best[r.subject] ?? 0, r.percent); });
  const name = profile?.full_name || "";
  const fmt = d => new Date(d).toLocaleString("kk-KZ", { day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit" });
  root.innerHTML = `
  <div class="acc-grid">
    <aside class="card acc-profile">
      <span class="avatar xl">${esc((name || user.email)[0].toUpperCase())}</span>
      <h2>${esc(name || "Аты көрсетілмеген")}</h2><p>${esc(user.email)}</p>
      <span class="tagx">${esc(ROLES[profile?.role] || "Студент")}</span>
      <form id="profileForm" class="auth-form" novalidate style="margin-top:22px">
        <div class="form-msg" hidden tabindex="-1" role="status"></div>
        <div class="field"><label for="pName">Аты-жөні</label><input id="pName" name="name" data-rule="name" autocomplete="name" value="${esc(name)}"></div>
        <div class="field"><label for="pRole">Мен</label><select id="pRole" name="role">${Object.entries(ROLES).map(([k, v]) => `<option value="${k}"${profile?.role === k ? " selected" : ""}>${v}</option>`).join("")}</select></div>
        <button class="btn btn-ghost" type="submit">Сақтау</button>
      </form>
      <button class="btn btn-ghost" id="logout2" style="margin-top:10px;width:100%">${icon("i-logout")}Шығу</button>
    </aside>
    <div class="acc-main">
      <div class="grid g3">
        <div class="card kpi"><small>Оқылған лекциялар</small><b>${read.length}<span>/15</span></b><div class="bar"><i style="width:${read.length / 15 * 100}%"></i></div></div>
        <div class="card kpi"><small>Тапсырылған тесттер</small><b>${(results || []).length}</b><span class="muted">барлық әрекет</span></div>
        <div class="card kpi"><small>Орташа үздік нәтиже</small><b>${Object.keys(best).length ? Math.round(Object.values(best).reduce((a, b) => a + b, 0) / Object.keys(best).length) + "%" : "—"}</b><span class="muted">${Object.keys(best).length} / 6 тест</span></div>
      </div>
      <div class="card"><h3>Тесттер бойынша үздік нәтиже</h3><div class="best-list">${Object.entries(SUBJECTS).map(([k, n]) => `
        <a class="best-row s-${k}" href="/tests/${k}/"><span>Физика – ${n}</span><span class="bar"><i style="width:${best[k] ?? 0}%;background:var(--s)"></i></span><b>${best[k] != null ? best[k] + "%" : "—"}</b></a>`).join("")}</div></div>
      <div class="card"><h3>Лекциялар</h3><div class="lec-dots">${Array.from({ length: 15 }, (_, i) => `<a href="/lectures/${i + 1}/" class="${read.includes(i + 1) ? "on" : ""}" title="Лекция ${i + 1}${read.includes(i + 1) ? ": оқылды" : ""}">${i + 1}</a>`).join("")}</div></div>
      <div class="card"><h3>Соңғы әрекеттер</h3>${(results || []).length ? `<table class="tbl"><thead><tr><th>Тест</th><th>Нәтиже</th><th>Күні</th></tr></thead><tbody>${results.slice(0, 10).map(r => `<tr><td>Физика – ${SUBJECTS[r.subject] || r.subject}</td><td><b>${r.percent}%</b> <span class="muted">(${r.score}/${r.total})</span></td><td class="muted">${fmt(r.created_at)}</td></tr>`).join("")}</tbody></table>` : `<p class="muted">Әзірге тест тапсырылмаған. <a href="/tests/">Тест таңдау</a></p>`}</div>
    </div>
  </div>`;
  $("#logout2").addEventListener("click", logout);
  const pf = $("#profileForm");
  wireForm(pf, async el => {
    const { error } = await sb.from("profiles").update({ full_name: el.name.value.trim(), role: el.role.value }).eq("id", user.id);
    if (error) throw error;
    msg(pf, "ok", "Сақталды.");
  });
}

/* ---------------- sync ---------------- */
async function sync(user) {
  const [{ data: prog }, { data: res }] = await Promise.all([
    sb.from("lecture_progress").select("lecture"),
    sb.from("test_results").select("subject,percent")
  ]);
  const remote = new Set((prog || []).map(r => String(r.lecture)));
  const loc = new Set(local.get("read", []));
  const up = [...loc].filter(n => !remote.has(n)).map(n => ({ lecture: +n }));
  if (up.length) await sb.from("lecture_progress").upsert(up, { onConflict: "user_id,lecture", ignoreDuplicates: true });
  local.set("read", [...new Set([...loc, ...remote])]);
  (res || []).forEach(r => { const k = "best:" + r.subject; local.set(k, Math.max(local.get(k, 0), r.percent)); });
  document.dispatchEvent(new CustomEvent("pi:synced"));
}
function listen(user) {
  document.addEventListener("pi:read", async e => {
    const { n, on } = e.detail;
    if (on) await sb.from("lecture_progress").upsert({ lecture: +n }, { onConflict: "user_id,lecture", ignoreDuplicates: true });
    else await sb.from("lecture_progress").delete().eq("lecture", +n).eq("user_id", user.id);
  });
  document.addEventListener("pi:test", async e => {
    const { slug, score, total, p } = e.detail;
    const { error } = await sb.from("test_results").insert({ subject: slug, score, total, percent: p });
    const note = $("#saveNote"); if (note) note.innerHTML = error ? "" : icon("i-cloud") + "Нәтиже жеке кабинетке сақталды";
  });
}

/* ---------------- boot ---------------- */
(async () => {
  if (!sb) {
    renderHeader(null);
    $$(".auth-form").forEach(f => f.querySelector(".config-warn")?.removeAttribute("hidden"));
    pageLogin(); pageSignup(); pageReset(); pageUpdate(null); pageAccount(null);
    return;
  }
  const { data: { session } } = await sb.auth.getSession();
  const user = session?.user || null;
  let profile = null;
  if (user) { const { data } = await sb.from("profiles").select("full_name,role").eq("id", user.id).maybeSingle(); profile = data; }
  renderHeader(user, profile);
  const authPage = $("#loginForm, #signupForm");
  if (user && authPage) { location.replace(safeNext()); return; }
  pageLogin(); pageSignup(); pageReset(); pageUpdate(session); pageAccount(user, profile);
  if (user) { listen(user); sync(user).catch(() => {}); }
  if (!user) document.addEventListener("pi:test", () => { const n = $("#saveNote"); if (n) n.innerHTML = `${icon("i-cloud")}<span><a href="/login/?next=${encodeURIComponent(location.pathname)}">Кіріңіз</a> немесе <a href="/signup/">тіркеліңіз</a>: нәтижелеріңіз жеке кабинетте сақталады.</span>`; });
  sb.auth.onAuthStateChange((ev) => { if (ev === "SIGNED_OUT") renderHeader(null); });
})();

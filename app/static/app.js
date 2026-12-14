const $ = (sel) => document.querySelector(sel);

const SRC_COLORS = {
  email: "#5eead4",
  whatsapp: "#a78bfa",
  telegram: "#60a5fa",
  note: "#fbbf24",
};

const I18N = {
  en: {
    tagline: "Ask your past self anything. A decade of email, chats and notes, read in one pass by SubQ Savant.",
    "pill.local": "local-first",
    "ask.title": "What do you want to know?",
    "ask.placeholder": "Ask your archive anything… e.g. What did I promise and never deliver?",
    "ask.go": "Ask",
    "ask.busy": "Asking…",
    "quick.label": "Quick analyses",
    "quick.promises": "Promises I never kept",
    "quick.contacts": "Who I lost touch with",
    "quick.drift": "Opinion drift…",
    "quick.driftPlaceholder": "Topic: remote work, crypto, a person, a city…",
    "quick.trace": "Trace it",
    "reasoning.fast": "Fast",
    "reasoning.deep": "Deep",
    "archive.title": "Your archive",
    "archive.context": "Context per question",
    "archive.drop": "<strong>Drop exports here</strong> or browse",
    "archive.files": "Files",
    "archive.rescan": "Rescan",
    "archive.scanning": "Scanning…",
    "archive.reset": "Reset",
    "archive.confirm": "Delete the loaded archive and every file in data/raw? This cannot be undone.",
    "archive.docsPill": "{n} docs",
    "archive.noneYet": "none yet",
    "archive.uploading": "Uploading {n} file(s) and rebuilding the archive…",
    "archive.loaded": "Loaded: {names}",
    "stats.caption": "documents · {span} · {tokens}K tokens",
    "meter.text": "{k}K / 4M tokens",
    "src.email": "email",
    "src.whatsapp": "whatsapp",
    "src.telegram": "telegram",
    "src.note": "notes",
    "mode.promises": "Promises you never kept",
    "mode.contacts": "People you lost touch with",
    "mode.drift": "How your opinion changed",
    "mode.chat": "Your question",
    "loading.start": "{mode} · {n} documents in context · 0s",
    "loading.reading": "{mode} · reading the whole archive · {s}s",
    "result.meta": "{n} docs · {k}K tokens in one request",
    "item.to": "to {name} · {date}",
    "item.lastContact": "last contact {date}",
    "item.peak": "closest around {period}",
    "item.now": "Now:",
    "item.whyChanged": "Why it changed:",
    "badge.kept": "kept",
    "badge.broken": "broken",
    "badge.unclear": "unclear",
    "badge.recurring": "recurring",
    "empty.promises": "No promises found.",
    "empty.contacts": "No lost contacts found.",
    "empty.title": "<strong>Nothing asked yet.</strong> Pick a quick analysis above, or ask your own question.",
    "empty.try": "Try: “What was I obsessed with in 2018?” · “When did I decide to move to Mexico City?” · “What did I promise and never deliver?”",
    "cite.missing": "Document not in the loaded archive.",
    "footer.a": "PastSelf keeps your archive in",
    "footer.b": "on this machine. Questions are answered by",
    "footer.c": "over the full context in a single request.",
  },
  es: {
    tagline: "Pregúntale lo que quieras a tu yo del pasado. Una década de emails, chats y notas, leída de una sola pasada por SubQ Savant.",
    "pill.local": "local primero",
    "ask.title": "¿Qué quieres saber?",
    "ask.placeholder": "Pregunta lo que quieras a tu archivo… ej. ¿Qué prometí y nunca cumplí?",
    "ask.go": "Preguntar",
    "ask.busy": "Pensando…",
    "quick.label": "Análisis rápidos",
    "quick.promises": "Promesas que no cumplí",
    "quick.contacts": "Con quién perdí contacto",
    "quick.drift": "Cambio de opinión…",
    "quick.driftPlaceholder": "Tema: trabajo remoto, cripto, una persona, una ciudad…",
    "quick.trace": "Trazar",
    "reasoning.fast": "Rápido",
    "reasoning.deep": "Profundo",
    "archive.title": "Tu archivo",
    "archive.context": "Contexto por pregunta",
    "archive.drop": "<strong>Suelta tus exports aquí</strong> o explora",
    "archive.files": "Archivos",
    "archive.rescan": "Reescanear",
    "archive.scanning": "Escaneando…",
    "archive.reset": "Borrar",
    "archive.confirm": "¿Borrar el archivo cargado y todos los archivos de data/raw? No se puede deshacer.",
    "archive.docsPill": "{n} docs",
    "archive.noneYet": "sin archivos",
    "archive.uploading": "Subiendo {n} archivo(s) y reconstruyendo el archivo…",
    "archive.loaded": "Cargado: {names}",
    "stats.caption": "documentos · {span} · {tokens}K tokens",
    "meter.text": "{k}K / 4M tokens",
    "src.email": "email",
    "src.whatsapp": "whatsapp",
    "src.telegram": "telegram",
    "src.note": "notas",
    "mode.promises": "Promesas que no cumpliste",
    "mode.contacts": "Personas con las que perdiste contacto",
    "mode.drift": "Cómo cambió tu opinión",
    "mode.chat": "Tu pregunta",
    "loading.start": "{mode} · {n} documentos en contexto · 0s",
    "loading.reading": "{mode} · leyendo el archivo completo · {s}s",
    "result.meta": "{n} docs · {k}K tokens en una sola petición",
    "item.to": "a {name} · {date}",
    "item.lastContact": "último contacto {date}",
    "item.peak": "más cerca alrededor de {period}",
    "item.now": "Ahora:",
    "item.whyChanged": "Por qué cambió:",
    "badge.kept": "cumplida",
    "badge.broken": "incumplida",
    "badge.unclear": "incierta",
    "badge.recurring": "recurrente",
    "empty.promises": "No encontré promesas.",
    "empty.contacts": "No encontré contactos perdidos.",
    "empty.title": "<strong>Aún no preguntaste nada.</strong> Elige un análisis rápido arriba o haz tu propia pregunta.",
    "empty.try": "Prueba: «¿Qué me obsesionaba en 2018?» · «¿Cuándo decidí mudarme a CDMX?» · «¿Qué prometí y nunca cumplí?»",
    "cite.missing": "Documento no encontrado en el archivo cargado.",
    "footer.a": "PastSelf guarda tu archivo en",
    "footer.b": "en esta máquina. Las preguntas las responde",
    "footer.c": "sobre el contexto completo en una sola petición.",
  },
};

let lang = localStorage.getItem("pastself.lang") || (navigator.language || "en").slice(0, 2);
if (!I18N[lang]) lang = "en";

function t(key, vars = {}) {
  let value = I18N[lang][key] ?? I18N.en[key] ?? key;
  for (const [name, replacement] of Object.entries(vars)) {
    value = value.replaceAll(`{${name}}`, replacement);
  }
  return value;
}

const fmt = (n) => (n ?? 0).toLocaleString(lang === "es" ? "es-MX" : "en-US");

function esc(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

let citations = {};
let busy = false;
let lastStats = null;
let hasAnswer = false;
let reasoning = localStorage.getItem("pastself.reasoning") || "high";

async function api(path, body) {
  const res = await fetch(path, {
    method: body === undefined ? "GET" : "POST",
    headers: body === undefined ? {} : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || `Request failed (${res.status})`);
  return data;
}

/* --------------------------------------------------------------- language */

function applyLanguage() {
  document.documentElement.lang = lang;
  $("#lang-select").value = lang;
  document.querySelectorAll("[data-i18n]").forEach((el) => (el.textContent = t(el.dataset.i18n)));
  document.querySelectorAll("[data-i18n-html]").forEach((el) => (el.innerHTML = t(el.dataset.i18nHtml)));
  document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => (el.placeholder = t(el.dataset.i18nPlaceholder)));
  if (!busy) {
    $("#chat-go").textContent = t("ask.go");
    $("#scan-btn").textContent = t("archive.rescan");
    $("#reset-btn").textContent = t("archive.reset");
  }
  if (lastStats) renderStats(lastStats);
  if (!hasAnswer) renderEmptyResults();
}

$("#lang-select").addEventListener("change", (e) => {
  lang = e.target.value;
  localStorage.setItem("pastself.lang", lang);
  applyLanguage();
});

/* ------------------------------------------------------------------ archive */

function renderStats(stats) {
  lastStats = stats;
  const hasDocs = stats && stats.documents > 0;
  $("#archive-stats").classList.toggle("hidden", !hasDocs);
  const pill = $("#archive-pill");
  pill.classList.toggle("hidden", !hasDocs);
  if (!hasDocs) return;

  pill.textContent = t("archive.docsPill", { n: fmt(stats.documents) });
  $("#stat-docs").textContent = fmt(stats.documents);
  window.__docCount = stats.documents;
  const span = stats.first ? `${stats.first.slice(0, 4)} → ${stats.last.slice(0, 4)}` : "-";
  $("#stat-caption").innerHTML = t("stats.caption", {
    span: esc(span),
    tokens: fmt(Math.round(stats.tokens / 1000)),
  });

  const sources = Object.entries(stats.sources).sort((a, b) => b[1] - a[1]);
  $("#source-bars").innerHTML = sources
    .map(
      ([name, count]) => `
      <span class="src"><span class="dot" style="background:${SRC_COLORS[name] || "#8a93a6"}"></span>${esc(t(`src.${name}`))} ${fmt(count)}</span>`
    )
    .join("");

  const years = Object.entries(stats.years);
  const max = Math.max(...years.map(([, c]) => c), 1);
  $("#year-strip").innerHTML = years
    .map(
      ([year, count]) => `
      <div class="yr" title="${year}: ${fmt(count)}">
        <div class="bar" style="height:${Math.max(3, Math.round((count / max) * 32))}px"></div>
        <span class="lbl">${String(year).slice(2)}</span>
      </div>`
    )
    .join("");

  const budget = 4_000_000;
  const sent = Math.min(stats.tokens, 3_600_000);
  $("#meter-text").textContent = t("meter.text", { k: fmt(Math.round(sent / 1000)) });
  $("#meter-fill").style.width = `${Math.min(100, (sent / budget) * 100)}%`;
}

async function loadStats() {
  try {
    renderStats(await api("/api/stats"));
  } catch (err) {
    showScanError(err.message);
  }
}

function showScanError(message) {
  const el = $("#scan-error");
  el.textContent = message;
  el.classList.remove("hidden");
}

$("#scan-btn").addEventListener("click", async () => {
  if (busy) return;
  busy = true;
  const btn = $("#scan-btn");
  btn.disabled = true;
  btn.textContent = t("archive.scanning");
  $("#scan-error").classList.add("hidden");
  try {
    renderStats(await api("/api/scan", {}));
    await loadFiles();
  } catch (err) {
    showScanError(err.message);
  } finally {
    btn.disabled = false;
    btn.textContent = t("archive.rescan");
    busy = false;
  }
});

/* ------------------------------------------------------------------ loading */

function fmtSize(bytes) {
  if (bytes >= 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  if (bytes >= 1024) return `${Math.round(bytes / 1024)} KB`;
  return `${bytes} B`;
}

async function loadFiles() {
  try {
    const files = await api("/api/files");
    const total = files.reduce((sum, f) => sum + f.size, 0);
    $("#files-count").textContent = files.length ? `${files.length} · ${fmtSize(total)}` : t("archive.noneYet");
    $("#file-list").innerHTML = files
      .map((f) => {
        const cut = f.name.lastIndexOf("/");
        const dir = cut > -1 ? f.name.slice(0, cut + 1) : "";
        const base = f.name.slice(dir.length);
        return `<div class="file-row"><span class="file-name"><span class="file-dir">${esc(dir)}</span>${esc(base)}</span><span class="file-size">${fmtSize(f.size)}</span></div>`;
      })
      .join("");
  } catch {
    /* listing is cosmetic */
  }
}

async function uploadFiles(fileList) {
  if (!fileList.length || busy) return;
  busy = true;
  const status = $("#upload-status");
  status.classList.remove("hidden", "error-text");
  status.textContent = t("archive.uploading", { n: fileList.length });
  const form = new FormData();
  [...fileList].forEach((f) => form.append("files", f));
  try {
    const res = await fetch("/api/upload", { method: "POST", body: form });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || `Upload failed (${res.status})`);
    status.textContent = t("archive.loaded", { names: (data.saved || []).join(", ") });
    if (data.stats) renderStats(data.stats);
    await loadFiles();
  } catch (err) {
    status.textContent = err.message;
    status.classList.add("error-text");
  } finally {
    busy = false;
    $("#file-input").value = "";
  }
}

const dropzone = $("#dropzone");
dropzone.addEventListener("click", () => $("#file-input").click());
dropzone.addEventListener("keydown", (e) => {
  if (e.key === "Enter" || e.key === " ") {
    e.preventDefault();
    $("#file-input").click();
  }
});
$("#file-input").addEventListener("change", (e) => uploadFiles(e.target.files));
dropzone.addEventListener("dragover", (e) => {
  e.preventDefault();
  dropzone.classList.add("over");
});
dropzone.addEventListener("dragleave", () => dropzone.classList.remove("over"));
dropzone.addEventListener("drop", (e) => {
  e.preventDefault();
  dropzone.classList.remove("over");
  uploadFiles(e.dataTransfer.files);
});

$("#reset-btn").addEventListener("click", async () => {
  if (busy) return;
  if (!confirm(t("archive.confirm"))) return;
  try {
    await api("/api/reset", { delete_files: true });
    lastStats = null;
    renderStats({ documents: 0, sources: {}, years: {}, first: null, last: null, tokens: 0 });
    await loadFiles();
    $("#upload-status").classList.add("hidden");
    hasAnswer = false;
    renderEmptyResults();
  } catch (err) {
    showScanError(err.message);
  }
});

/* ------------------------------------------------------------------- asking */

function modeTitle(mode) {
  return t(`mode.${mode}`);
}

function renderEmptyResults() {
  $("#results").innerHTML = `
    <div class="results-empty card">
      <span class="empty-icon">◈</span>
      <p>${t("empty.title")}</p>
      <p class="muted">${t("empty.try")}</p>
    </div>`;
}

function loadingCard(label) {
  hasAnswer = true;
  const started = Date.now();
  $("#results").innerHTML = `
    <div class="answer-card">
      <div class="loading"><span class="spinner"></span>
        <span id="loading-label">${esc(t("loading.start", { mode: label, n: fmt(window.__docCount || 0) }))}</span>
      </div>
    </div>`;
  $("#results").scrollIntoView({ behavior: "smooth", block: "nearest" });
  const timer = setInterval(() => {
    const el = $("#loading-label");
    if (!el) return clearInterval(timer);
    el.textContent = t("loading.reading", { mode: label, s: Math.round((Date.now() - started) / 1000) });
  }, 1000);
  return () => clearInterval(timer);
}

function setBusy(value) {
  busy = value;
  document.querySelectorAll(".quick-btn").forEach((el) => (el.disabled = value));
  $("#chat-go").disabled = value;
  $("#chat-go").textContent = value ? t("ask.busy") : t("ask.go");
}

function chip(docId) {
  return `<span class="chip" data-id="${esc(docId)}">${esc(docId)}</span>`;
}

function citeRow(ids) {
  const list = (ids || []).filter(Boolean);
  if (!list.length) return "";
  return `<div class="cites">${list.map(chip).join("")}</div>`;
}

function resultHeader(title, context) {
  const meta = context
    ? t("result.meta", { n: fmt(context.documents_used), k: fmt(Math.round(context.tokens / 1000)) })
    : "";
  return `
    <div class="result-head">
      <h3>${esc(title)}</h3>
      <span class="result-meta">${meta}</span>
    </div>`;
}

function renderPromises(data) {
  const items = (data.promises || []).map(
    (p) => `
    <div class="item">
      <div class="item-head">
        <span class="item-title">${esc(p.promise)}</span>
        <span class="badge ${esc(p.status)}">${esc(t(`badge.${p.status}`))}</span>
      </div>
      <div class="item-sub">${t("item.to", { name: esc(p.made_to), date: esc(p.date_made) })}</div>
      <p class="item-why">${esc(p.why)}</p>
      ${citeRow(p.evidence)}
    </div>`
  );
  return `<div class="answer-card">${items.join("") || `<p>${t("empty.promises")}</p>`}</div>`;
}

function renderContacts(data) {
  const items = (data.people || []).map(
    (p) => `
    <div class="item">
      <div class="item-head">
        <span class="item-title">${esc(p.name)} <span class="item-sub">· ${esc(p.relationship)}</span></span>
        <span class="badge unclear">${esc(t("item.lastContact", { date: p.last_contact }))}</span>
      </div>
      <div class="item-sub">${esc(t("item.peak", { period: p.peak_period }))}</div>
      <p class="item-why">${esc(p.why_faded)}</p>
      ${citeRow(p.evidence)}
    </div>`
  );
  return `<div class="answer-card">${items.join("") || `<p>${t("empty.contacts")}</p>`}</div>`;
}

function renderDrift(data) {
  const timeline = (data.timeline || [])
    .map(
      (tItem) => `
      <div class="tl-item">
        <span class="tl-period">${esc(tItem.period)}</span><span class="tl-stance">${esc(tItem.stance)}</span>
        <p class="item-why">${esc(tItem.summary)}</p>
        ${tItem.quote ? `<div class="item-quote">“${esc(tItem.quote)}”</div>` : ""}
        ${citeRow(tItem.evidence)}
      </div>`
    )
    .join("");
  return `
    <div class="answer-card highlight">
      <p><strong>${t("item.now")}</strong> ${esc(data.current)}</p>
      <p class="item-sub"><strong>${t("item.whyChanged")}</strong> ${esc(data.changed_because)}</p>
      <div class="timeline">${timeline}</div>
    </div>`;
}

function renderChat(text) {
  const html = esc(text)
    .replace(/\[DOC:([0-9a-f]{6,12})\]/g, (_, id) => chip(id))
    .split(/\n{2,}/)
    .map((p) => `<p>${p.replaceAll("\n", "<br>")}</p>`)
    .join("");
  return `<div class="answer-card highlight"><div class="chat-text">${html}</div></div>`;
}

async function runAsk(mode, extra = {}) {
  if (busy) return;
  setBusy(true);
  document.querySelectorAll(".quick-btn").forEach((el) => el.classList.toggle("active", el.dataset.mode === mode));
  const stop = loadingCard(modeTitle(mode));
  try {
    const res = await api("/api/ask", { mode, lang, reasoning, ...extra });
    citations = res.citations || {};
    const body =
      mode === "promises"
        ? renderPromises(res.data || {})
        : mode === "contacts"
          ? renderContacts(res.data || {})
          : mode === "drift"
            ? renderDrift(res.data || {})
            : renderChat(res.text);
    $("#results").innerHTML = resultHeader(modeTitle(mode), res.context) + body;
  } catch (err) {
    $("#results").innerHTML = `<div class="answer-card"><div class="error">${esc(err.message)}</div></div>`;
  } finally {
    stop();
    setBusy(false);
    document.querySelectorAll(".quick-btn").forEach((el) => el.classList.remove("active"));
  }
}

document.querySelectorAll(".quick-btn").forEach((el) => {
  el.addEventListener("click", () => {
    const mode = el.dataset.mode;
    $("#drift-input").classList.toggle("hidden", mode !== "drift");
    if (mode === "promises" || mode === "contacts") runAsk(mode);
    if (mode === "drift") $("#drift-topic").focus();
  });
});

document.querySelectorAll(".seg").forEach((el) => {
  el.classList.toggle("active", el.dataset.reasoning === reasoning);
  el.addEventListener("click", () => {
    reasoning = el.dataset.reasoning;
    localStorage.setItem("pastself.reasoning", reasoning);
    document.querySelectorAll(".seg").forEach((seg) => seg.classList.toggle("active", seg === el));
  });
});

$("#drift-go").addEventListener("click", () => {
  const topic = $("#drift-topic").value.trim();
  if (topic) runAsk("drift", { topic });
});

$("#chat-go").addEventListener("click", () => {
  const question = $("#chat-question").value.trim();
  if (question) runAsk("chat", { question });
});

for (const [input, mode] of [["#drift-topic", "drift"], ["#chat-question", "chat"]]) {
  $(input).addEventListener("keydown", (e) => {
    if (e.key !== "Enter") return;
    const value = e.target.value.trim();
    if (!value) return;
    runAsk(mode, mode === "drift" ? { topic: value } : { question: value });
  });
}

/* ----------------------------------------------------------------- citations */

document.addEventListener("click", (e) => {
  const chipEl = e.target.closest(".chip");
  const pop = $("#cite-pop");
  if (!chipEl) {
    pop.classList.add("hidden");
    return;
  }
  const doc = citations[chipEl.dataset.id];
  pop.innerHTML = doc
    ? `<h4>${esc(doc.title || "(untitled)")}</h4>
       <div class="meta">${esc(doc.date)} · ${esc(doc.source)} · ${esc(doc.author)}</div>
       <p>${esc(doc.text)}</p>`
    : `<h4>${esc(chipEl.dataset.id)}</h4><p>${t("cite.missing")}</p>`;
  const rect = chipEl.getBoundingClientRect();
  pop.classList.remove("hidden");
  const top = Math.min(rect.bottom + 8, window.innerHeight - pop.offsetHeight - 12);
  const left = Math.min(rect.left, window.innerWidth - pop.offsetWidth - 12);
  pop.style.top = `${Math.max(8, top)}px`;
  pop.style.left = `${Math.max(8, left)}px`;
  e.stopPropagation();
});

applyLanguage();
loadStats();
loadFiles();

// GUIDEAi prototype front end. Works in a browser and inside the overlay.
(() => {
  const $ = (id) => document.getElementById(id);
  const overlay = new URLSearchParams(location.search).get("mode") === "overlay";
  const bridge = window.guideai || null; // provided by the Electron overlay
  if (overlay) document.body.classList.add("overlay");

  const state = {
    problem: null, // {id, family, title, text}
    confidence: null,
    hintLevel: 0,
    errorKey: null,
    last: null,
    boxes: [], // screen boxes per line, from a capture
    solved: new Set(),
    session: sessionId(),
  };

  function sessionId() {
    try {
      let s = localStorage.getItem("guideai.session");
      if (!s) { s = Math.random().toString(36).slice(2, 10); localStorage.setItem("guideai.session", s); }
      return s;
    } catch { return Math.random().toString(36).slice(2, 10); }
  }

  // ---------- maths rendering ----------
  function tex(el, latex, display = false) {
    if (window.katex) {
      try { katex.render(latex, el, { throwOnError: false, displayMode: display }); return; } catch {}
    }
    el.textContent = latex;
  }
  function renderInline(el, text) {
    // text with \( ... \) maths snippets
    el.textContent = "";
    const parts = text.split(/(\\\(.+?\\\))/s);
    for (const p of parts) {
      if (p.startsWith("\\(") && p.endsWith("\\)")) {
        const span = document.createElement("span");
        tex(span, p.slice(2, -2));
        el.appendChild(span);
      } else el.appendChild(document.createTextNode(p));
    }
  }
  function lhsLatex(raw, kind) {
    const lhs = raw.includes("=") ? raw.split("=")[0].trim() : "";
    if (!lhs) return kind === "define" || kind === "function" ? "" : "=";
    const m = lhs.replace(/\s/g, "");
    if (/^(dy\/dx|y'|f'\(x\)|f')$/i.test(m)) return "\\frac{dy}{dx} =";
    if (/^d([a-z])\/dx$/i.test(m)) return `${m[1]}' =`;
    return lhs.replace(/'/g, "'") + " =";
  }

  // ---------- API ----------
  async function api(path, body) {
    const opt = body instanceof FormData ? { method: "POST", body }
      : body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {};
    const r = await fetch(path, opt);
    const data = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(data.detail || `Request failed (${r.status})`);
    return data;
  }
  const lines = () => $("working").value.split("\n");
  const payload = (extra = {}) => ({
    problem: state.problem.text, problem_id: state.problem.id, lines: lines(),
    session: state.session, confidence: state.confidence, ...extra,
  });

  // ---------- problems ----------
  async function loadProblems() {
    const list = await api("/api/problems");
    const ol = $("problemList");
    ol.textContent = "";
    for (const p of list) {
      const li = document.createElement("li");
      li.dataset.id = p.id;
      const b = document.createElement("button");
      const m = document.createElement("span");
      tex(m, toLatex(p.text));
      const t = document.createElement("span");
      t.className = "t"; t.textContent = p.title;
      b.append(m, t);
      b.onclick = () => setProblem(p);
      li.appendChild(b);
      ol.appendChild(li);
    }
    setProblem(list[1]);
  }
  function toLatex(text) {
    // light display-only conversion; the server does the real parsing
    return text.replace(/sqrt\(([^()]*)\)/g, "\\sqrt{$1}").replace(/\^\(([^()]*)\)/g, "^{$1}")
      .replace(/\b(sin|cos|tan|ln)\b/g, "\\$1 ").replace(/\(([^()]*)\)\/\(([^()]*)\)/g, "\\frac{$1}{$2}");
  }
  function setProblem(p, keepWork = false) {
    state.problem = p;
    tex($("questionMath"), toLatex(p.text), false);
    $("questionTitle").textContent = p.title || "Your own question";
    document.querySelectorAll("#problemList li button").forEach((b) =>
      b.setAttribute("aria-current", String(b.parentElement.dataset.id === p.id)));
    if (!keepWork) $("working").value = "";
    resetResult();
  }
  function resetResult() {
    $("resultCard").hidden = true;
    $("hints").textContent = "";
    state.hintLevel = 0; state.errorKey = null; state.last = null;
    $("hintBtn").disabled = false; $("hintBtn").textContent = "Get a hint";
  }

  // ---------- check ----------
  async function runCheck() {
    if (!lines().some((l) => l.trim()) && state.confidence !== "dont_know") {
      $("status").textContent = "Write at least one line first, or choose “I don't know where to start”.";
      return;
    }
    $("status").textContent = "Checking…";
    try {
      const r = await api("/api/check", payload());
      state.last = r;
      showResult(r);
      $("status").textContent = "";
      if (bridge && r.first_error != null && state.boxes[r.first_error]) bridge.point(state.boxes[r.first_error]);
    } catch (e) { $("status").textContent = e.message; }
  }

  const MARKS = { ok: "✓", error: "✗", carried: "↪", given: "·", unreadable: "?", note: "i" };
  function showResult(r) {
    $("resultCard").hidden = false;
    const s = $("summary");
    s.textContent = r.summary;
    s.className = "summary" + (r.status === "correct" ? " success" : "");
    $("sureNote").hidden = !r.misconception_flag;
    const ol = $("lineList");
    ol.textContent = "";
    for (const l of r.lines) {
      const li = document.createElement("li");
      li.className = l.status;
      const n = document.createElement("span"); n.className = "n"; n.textContent = l.index + 1;
      const mk = document.createElement("span"); mk.className = "mark"; mk.textContent = MARKS[l.status] || "";
      const math = document.createElement("span"); math.className = "math";
      if (l.latex) tex(math, `${lhsLatex(l.raw, l.kind)} ${l.latex}`); else math.textContent = l.raw;
      li.append(n, mk, math);
      if (l.status !== "ok" && l.status !== "given" && l.message) {
        const msg = document.createElement("span"); msg.className = "msg"; msg.textContent = l.message;
        li.appendChild(msg);
      }
      ol.appendChild(li);
    }
    // engine details: for testing only, never shown to students by default
    const eng = $("engine");
    eng.textContent = r.status === "error"
      ? `Engine: ${r.mistake_label || "mistake not recognised (no named pattern matched)"}${r.site_latex ? " — at " : ""}`
      : `Engine: status = ${r.status}`;
    if (r.site_latex) { const sp = document.createElement("span"); tex(sp, r.site_latex); eng.appendChild(sp); }
    eng.hidden = !$("engineToggle").checked;

    // hint ladder restarts when the first error changes
    const key = `${r.status}|${r.first_error}|${r.mistake}`;
    if (key !== state.errorKey) {
      state.errorKey = key; state.hintLevel = 0;
      $("hints").textContent = "";
      $("hintBtn").disabled = false;
    }
    const solved = r.status === "correct";
    $("hintBtn").hidden = solved;
    $("similarBtn").hidden = !solved;
    updateHintButton();
    $("resultCard").scrollIntoView({ behavior: "smooth", block: overlay ? "start" : "nearest" });
    if (solved && state.problem.id) {
      state.solved.add(state.problem.id);
      document.querySelector(`#problemList li[data-id="${state.problem.id}"]`)?.classList.add("done");
    }
  }

  // ---------- hints ----------
  function updateHintButton() {
    const next = state.hintLevel + 1;
    const b = $("hintBtn");
    if (next > 5) { b.textContent = "No more hints — try the frame above"; b.disabled = true; }
    else b.textContent = state.hintLevel === 0 ? "Get a hint" : `Smaller step: hint ${next} of 5`;
  }
  async function nextHint() {
    if (!state.last) await runCheck();
    if (!state.last) return;
    const level = state.hintLevel + 1;
    try {
      const h = await api("/api/hint", payload({ level }));
      if (h.level === 0) { renderHint(h); return; }
      state.hintLevel = h.level;
      renderHint(h);
      updateHintButton();
      if (bridge && h.line != null && state.boxes[h.line]) bridge.point(state.boxes[h.line]);
    } catch (e) { $("status").textContent = e.message; }
  }
  function renderHint(h) {
    const d = document.createElement("div");
    d.className = "hint";
    const t = document.createElement("div"); t.className = "h";
    t.textContent = h.level ? `Hint ${h.level} · ${h.title}` : h.title;
    const p = document.createElement("div");
    renderInline(p, h.text);
    d.append(t, p);
    $("hints").appendChild(d);
    d.scrollIntoView({ behavior: "smooth", block: "nearest" });
    if (bridge) bridge.speak?.(h.text.replace(/\\\(|\\\)/g, ""));
  }

  // ---------- similar problem ----------
  async function trySimilar() {
    const fam = state.problem.family || "product_trig";
    const p = await api(`/api/similar?family=${encodeURIComponent(fam)}&avoid=${encodeURIComponent(state.problem.text)}`);
    setProblem({ ...p, id: null });
  }

  // ---------- photo / screen capture ----------
  async function transcribeBlob(blob) {
    $("status").textContent = "Reading your working…";
    const fd = new FormData();
    fd.append("image", blob, "work.png");
    try {
      const r = await api("/api/transcribe", fd);
      if (r.problem) setProblem({ id: null, family: null, title: "From your screen", text: r.problem }, true);
      $("working").value = r.lines.map((l) => l.text).join("\n");
      state.boxes = r.lines.map((l) => l.box);
      $("status").textContent = "Check the lines match what you wrote, then press Check.";
      resetResult();
      await runCheck();
    } catch (e) { $("status").textContent = e.message; }
  }

  // ---------- wiring ----------
  $("checkBtn").onclick = runCheck;
  $("hintBtn").onclick = nextHint;
  $("similarBtn").onclick = trySimilar;
  $("working").addEventListener("input", () => { state.boxes = []; });
  $("working").addEventListener("keydown", (e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) runCheck(); });
  $("engineToggle").onchange = () => { $("engine").hidden = !$("engineToggle").checked || !state.last; };
  document.querySelectorAll(".confidence button").forEach((b) => {
    b.onclick = () => {
      const on = b.getAttribute("aria-pressed") !== "true";
      document.querySelectorAll(".confidence button").forEach((x) => x.setAttribute("aria-pressed", "false"));
      b.setAttribute("aria-pressed", String(on));
      state.confidence = on ? b.dataset.c : null;
      if (on && b.dataset.c === "dont_know") { runCheck().then(nextHint); }
    };
  });
  $("ownBtn").onclick = () => {
    const t = $("ownInput").value.trim();
    if (t) setProblem({ id: null, family: null, title: "Your own question", text: t.includes("=") ? t : `y = ${t}` });
  };
  $("ownInput").addEventListener("keydown", (e) => { if (e.key === "Enter") $("ownBtn").click(); });
  $("photoInput").onchange = (e) => { const f = e.target.files[0]; if (f) transcribeBlob(f); e.target.value = ""; };

  $("evidenceBtn").onclick = async () => {
    const s = await api(`/api/evidence?session=${state.session}`);
    const rows = [
      ["Problems tried", s.problems_tried], ["Solved", s.problems_solved],
      ["Solved with hint 2 or less", s.solved_without_high_hints],
      ["Average highest hint", s.average_max_hint ?? "–"], ["Wrong but sure", s.wrong_but_sure],
    ];
    const body = $("evidenceBody");
    body.textContent = "";
    const tbl = document.createElement("table");
    for (const [k, v] of rows) {
      const tr = tbl.insertRow(); tr.insertCell().textContent = k; tr.insertCell().textContent = v;
    }
    body.appendChild(tbl);
    $("evidenceDlg").showModal();
  };

  if (overlay) {
    // no problem list in the overlay: put the question input in the question card
    document.querySelector(".question").appendChild(document.querySelector(".own"));
  }
  if (bridge) {
    $("captureBtn").hidden = false;
    $("captureBtn").onclick = async () => transcribeBlob(await bridge.capture());
    bridge.onCapture?.(async (blob) => transcribeBlob(blob));
  }

  const start = () => loadProblems().catch((e) => { $("status").textContent = "Can't reach the GUIDEAi engine. Is the server running? " + e.message; });
  if (window.katex) start(); else window.addEventListener("load", start);
})();

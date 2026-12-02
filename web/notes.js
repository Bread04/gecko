// The notes page: the student writes, GUIDEAi marks the lines on the page.
(() => {
  const { el, tex, inline, inkHTML, api, fillBubble, fillHint } = window.GBuddy;
  const $ = (id) => document.getElementById(id);
  const DEBUG = new URLSearchParams(location.search).has("debug");
  const ROW = 64;
  const plural = (n, w) => `${n} ${w}${n === 1 ? "" : "s"}`;

  const state = {
    problems: [], problem: null, qNumber: 1,
    result: null, hintLevel: 0, maxHint: 0, hintOpen: false, lastHint: null,
    hadError: false, recheckTimer: null, fixing: false,
    session: (() => { try { let s = localStorage.getItem("guideai.session");
      if (!s) { s = Math.random().toString(36).slice(2, 10); localStorage.setItem("guideai.session", s); } return s; }
      catch { return Math.random().toString(36).slice(2, 10); } })(),
  };

  // ---------- problem picker (breadcrumb) ----------
  function toLatex(text) {
    return text.replace(/^y\s*=\s*/, "").replace(/sqrt\(([^()]*)\)/g, "\\sqrt{$1}").replace(/\^\(([^()]*)\)/g, "^{$1}")
      .replace(/\b(sin|cos|tan|ln)\b/g, "\\$1 ").replace(/\(([^()]*)\)\/\(([^()]*)\)/g, "\\frac{$1}{$2}");
  }
  async function loadProblems() {
    state.problems = await api("/api/problems");
    const ol = $("problemList");
    ol.textContent = "";
    state.problems.forEach((p, i) => {
      const li = el("li"); li.dataset.id = p.id;
      const b = el("button"); b.setAttribute("role", "menuitem");
      const m = el("span"); tex(m, "y = " + toLatex(p.text));
      b.append(m, el("span", "t", `Q${i + 1} · ${p.title}`));
      b.onclick = () => { closeMenu(); setProblem(p, i + 1); };
      li.appendChild(b); ol.appendChild(li);
    });
    setProblem(state.problems[1], 2);
  }
  function openMenu() { $("menu").hidden = false; $("crumb").setAttribute("aria-expanded", "true"); }
  function closeMenu() { $("menu").hidden = true; $("crumb").setAttribute("aria-expanded", "false"); }
  $("crumb").onclick = () => ($("menu").hidden ? openMenu() : closeMenu());
  document.addEventListener("click", (e) => { if (!e.target.closest(".menu, #crumb")) closeMenu(); });
  $("ownForm").onsubmit = (e) => {
    e.preventDefault();
    const t = $("ownInput").value.trim();
    if (!t) return;
    closeMenu();
    setProblem({ id: null, family: null, title: "Your own question", text: t.includes("=") ? t : `y = ${t}` }, "★");
  };

  async function setProblem(p, qNumber) {
    state.problem = p; state.qNumber = qNumber;
    $("crumb").textContent = `Calculus · Differentiation · Q${qNumber}`;
    $("qLabel").textContent = typeof qNumber === "number" ? `QUESTION ${qNumber}` : "YOUR QUESTION";
    const prompt = $("qPrompt");
    prompt.textContent = "";
    const m = el("span"); tex(m, "y = " + toLatex(p.text));
    prompt.append(document.createTextNode("Differentiate "), m, document.createTextNode(" with respect to x."));
    document.querySelectorAll("#problemList li button").forEach((b) =>
      b.setAttribute("aria-current", String(b.parentElement.dataset.id === p.id)));
    drawFigure(p.text);
    resetWork();
  }
  async function drawFigure(text) {
    const fig = $("qFigure");
    fig.textContent = "";
    try {
      const g = await api(`/api/graph?problem=${encodeURIComponent(text)}`);
      if (g.x.length < 10) return;
      const W = 280, H = 130, pad = 8;
      let lo = Math.min(...g.y), hi = Math.max(...g.y);
      const span = hi - lo || 1; lo -= span * .1; hi += span * .1;
      const X = (v) => pad + (v - g.x[0]) / (g.x[g.x.length - 1] - g.x[0]) * (W - 2 * pad);
      const Y = (v) => H - pad - (v - lo) / (hi - lo) * (H - 2 * pad);
      const axes = (lo < 0 && hi > 0 ? `<line class="axis" x1="${pad}" x2="${W - pad}" y1="${Y(0)}" y2="${Y(0)}"/>` : "") +
        `<line class="axis" x1="${X(0)}" x2="${X(0)}" y1="${pad}" y2="${H - pad}"/>`;
      const d = g.x.map((v, i) => `${i ? "L" : "M"}${X(v).toFixed(1)},${Y(g.y[i]).toFixed(1)}`).join("");
      fig.innerHTML = `<svg viewBox="0 0 ${W} ${H}">${axes}<path class="curve" d="${d}"/></svg><figcaption>Figure · y for −3 ≤ x ≤ 3</figcaption>`;
    } catch { /* the figure is optional */ }
  }

  // ---------- the working: one handwritten line per row ----------
  function addLine(after = null, text = "") {
    const li = el("li");
    const mark = el("span", "mark");
    const input = el("input", "ink-in");
    input.value = text; input.spellcheck = false; input.autocomplete = "off";
    input.setAttribute("aria-label", "Working line");
    const view = el("span", "ink-view");
    li.append(mark, input, view);
    if (after) after.after(li); else $("lines").appendChild(li);
    input.addEventListener("keydown", onKey);
    input.addEventListener("input", onType);
    input.addEventListener("focus", () => li.classList.remove("show-view"));
    input.addEventListener("blur", () => { if (li.dataset.checked) li.classList.add("show-view"); });
    refreshPlaceholders();
    return li;
  }
  function rows() { return [...$("lines").children]; }
  function refreshPlaceholders() {
    rows().forEach((li, i) => {
      const inp = li.querySelector(".ink-in");
      inp.placeholder = i === 0 && rows().length === 1 ? "start here… or ??? if you're not sure where to start" : "";
    });
  }
  function resetWork() {
    $("lines").textContent = "";
    for (let i = 0; i < 5; i++) addLine();
    state.result = null; state.hintLevel = 0; state.maxHint = 0; state.hadError = false; state.fixing = false;
    closeHint();
    clearMarks();
    showIdleDot();
    rows()[0].querySelector(".ink-in").focus();
  }
  function onKey(e) {
    const li = e.target.closest("li");
    if (e.key === "Enter" && (e.altKey || e.metaKey || e.ctrlKey)) { e.preventDefault(); check(); return; }
    if (e.key === "Enter") {
      e.preventDefault();
      const next = li.nextElementSibling || addLine(li);
      next.querySelector(".ink-in").focus();
      if (state.result) scheduleRecheck(200);
    } else if (e.key === "ArrowDown" && li.nextElementSibling) { li.nextElementSibling.querySelector(".ink-in").focus(); }
    else if (e.key === "ArrowUp" && li.previousElementSibling) { li.previousElementSibling.querySelector(".ink-in").focus(); }
    else if (e.key === "Backspace" && !e.target.value && li.previousElementSibling && rows().length > 1) {
      e.preventDefault(); const prev = li.previousElementSibling; li.remove(); prev.querySelector(".ink-in").focus();
    } else if ((e.key === "d" || e.key === "D") && (e.ctrlKey || e.metaKey)) {
      e.preventDefault(); li.classList.toggle("struck"); if (state.result) scheduleRecheck(300);
    }
  }
  function onType(e) {
    const li = e.target.closest("li");
    li.classList.toggle("stuck", stuckText(e.target.value));
    delete li.dataset.checked; li.classList.remove("show-view");
    if (!li.nextElementSibling && e.target.value) addLine(li);
    if (state.result) scheduleRecheck(1800); else showIdleDot();
  }
  function scheduleRecheck(ms) {
    clearTimeout(state.recheckTimer);
    state.recheckTimer = setTimeout(() => check({ quiet: true }), ms);
  }
  const lineTexts = () => rows().map((li) => (li.classList.contains("struck") ? "" : li.querySelector(".ink-in").value));
  const stuckText = (t) => /^\s*\?+\s*$/.test(t) ||
    /(not sure|no idea|don'?t know|idk\b|i'?m stuck|where to (even )?start|help me start)/i.test(t);

  // ---------- marks layer ----------
  const layer = () => $("marks");
  function clearMarks() {
    layer().textContent = "";
    rows().forEach((li) => {
      li.querySelector(".mark").textContent = "";
      li.classList.remove("carried", "show-view", "solved-last");
      delete li.dataset.checked;
      li.querySelector(".ink-view").textContent = "";
      li.querySelector(".follows")?.remove();
    });
  }
  function rowBox(li) {
    const sheet = $("sheet").getBoundingClientRect(), r = li.getBoundingClientRect();
    const view = li.querySelector(".ink-view"), inp = li.querySelector(".ink-in");
    // the rendered view is hidden (width 0) while its line has focus: measure the typed text instead
    const w = (view.textContent && view.getBoundingClientRect().width) || measure(inp.value);
    return { top: r.top - sheet.top, left: r.left - sheet.left, textRight: r.left - sheet.left + w, height: r.height };
  }
  const measurer = el("span", "ink-view");
  function measure(text) {
    measurer.style.cssText = "position:absolute;visibility:hidden;display:block";
    measurer.textContent = text || "";
    document.body.appendChild(measurer);
    const w = measurer.getBoundingClientRect().width; measurer.remove(); return w;
  }

  function showIdleDot() {
    if (state.result) return;
    layer().textContent = "";
    const filled = rows().filter((li) => li.querySelector(".ink-in").value.trim());
    const anchor = filled.length ? filled[filled.length - 1] : rows()[0];
    const b = rowBox(anchor);
    const dot = el("button", "g-dot");
    dot.setAttribute("aria-label", "Ask GUIDEAi to check your lines");
    dot.style.left = `${Math.max(b.textRight, 120) + 70}px`; dot.style.top = `${b.top + 25}px`;
    dot.onclick = () => check();
    const tip = el("div", "g-dot-tip");
    tip.innerHTML = "Press <kbd>Alt</kbd>+<kbd>Enter</kbd> and ask";
    tip.style.left = `${Math.max(b.textRight, 120) + 94}px`; tip.style.top = `${b.top + 18}px`;
    layer().append(dot, tip);
  }

  // ---------- check ----------
  async function check({ quiet = false } = {}) {
    const lines = lineTexts().map((t) => (stuckText(t) ? "" : t));
    const real = lines.filter((t) => t.trim());
    if (!real.length) return stuck();
    try {
      const r = await api("/api/check", { problem: state.problem.text, problem_id: state.problem.id, lines,
        session: state.session });
      const before = state.result;
      state.result = r;
      const sameError = before && before.status === "error" && r.status === "error" &&
        before.first_error === r.first_error && before.mistake === r.mistake;
      if (r.status === "error") state.hadError = true;
      if (!sameError) { state.hintLevel = 0; closeHint(); }
      drawMarks(r);
      if (r.status === "correct") return solved();
      if (r.status === "error") {
        if (sameError && (state.hintOpen || state.fixing)) return;  // still working on the same slip: stay quiet
        state.fixing = false;
        return showNudge(r);
      }
      if (!quiet) showBubbleAt(lastRow(), { header: [{ text: `Checked ${plural(r.nudge.checked, "line")}` }], text: r.nudge.text,
        buttons: [{ label: "Keep going", primary: true, onClick: () => hideBubble() }] });
    } catch (e) {
      showBubbleAt(lastRow(), { text: "I can't reach the GUIDEAi engine.", sub: e.message,
        buttons: [{ label: "OK", primary: true, onClick: hideBubble }] });
    }
  }
  const lastRow = () => { const f = rows().filter((li) => li.querySelector(".ink-in").value.trim()); return f[f.length - 1] || rows()[0]; };

  function drawMarks(r) {
    clearMarks();
    const list = rows();
    for (const l of r.lines) {
      const li = list[l.index]; if (!li) continue;
      const mark = li.querySelector(".mark");
      const view = li.querySelector(".ink-view");
      li.dataset.checked = "1";
      const raw = li.querySelector(".ink-in").value;
      if (l.segments) {
        view.innerHTML = l.segments.map((s) => s.mark === "wrong" ? `<span class="slip">${inkHTML(s.text)}</span>`
          : s.mark === "missing" ? `<span class="slip missing"> </span>` : inkHTML(s.text)).join("") + commentHTML(raw);
      } else view.innerHTML = inkHTML(raw.split(/←|<-/)[0]) + commentHTML(raw);
      if (document.activeElement !== li.querySelector(".ink-in")) li.classList.add("show-view");
      if (l.status === "ok") mark.appendChild(el("span", "g-tick"));
      else if (l.status === "error" && l.index === r.first_error) { const b = el("span", "g-bang", "!"); b.setAttribute("aria-label", "first slip"); mark.appendChild(b); }
      else if (l.status === "carried") li.classList.add("carried");
      else if (l.status === "unreadable") { const q = el("span", "g-unsure", "?"); q.title = "I couldn't read this line"; mark.appendChild(q); }
    }
    // crossed-out lines: strike the maths, keep the margin note readable (screen 9)
    list.forEach((li) => {
      const raw = li.querySelector(".ink-in").value;
      if (!li.classList.contains("struck") || !raw.trim()) return;
      li.querySelector(".ink-view").innerHTML = `<span class="strike">${inkHTML(raw.split(/←|<-/)[0])}</span>` + commentHTML(raw);
      li.dataset.checked = "1";
      if (document.activeElement !== li.querySelector(".ink-in")) li.classList.add("show-view");
    });
    // "Lines 5–6 follow from line 4" with a dashed line in the margin
    if (r.carried?.length) {
      const first = list[r.carried[0]], last = list[r.carried[r.carried.length - 1]];
      const a = rowBox(first), b = rowBox(last);
      const nums = r.carried.map((i) => i + 1);
      const label = nums.length === 1 ? `Line ${nums[0]} follows from` : `Lines ${nums[0]}–${nums[nums.length - 1]} follow from`;
      const note = el("div", "g-carry-note"); note.append(label, el("br"), `line ${r.first_error + 1}`);
      note.style.right = `calc(100% - ${a.left - 104}px)`; note.style.top = `${(a.top + b.top + b.height) / 2 - 22}px`;
      const ln = el("div", "g-carry-line");
      ln.style.left = `${a.left - 66}px`; ln.style.top = `${a.top + 6}px`; ln.style.height = `${b.top + b.height - a.top - 12}px`;
      layer().append(note, ln);
    }
    if (DEBUG && r.mistake_label) console.info("[engine]", r.mistake_label, r.site_latex);
  }
  function commentHTML(raw) {
    const m = raw.match(/(←|<-)(.*)$/);
    return m ? `<span class="note">  ← ${inkHTML(m[2].trim())}</span>` : "";
  }

  // ---------- bubble ----------
  let bubble = null, dot = null;
  function hideBubble() { bubble?.remove(); bubble = null; }
  function placeDot(li) {
    dot?.remove();
    const b = rowBox(li);
    dot = el("button", "g-dot"); dot.setAttribute("aria-label", "GUIDEAi");
    // keep clear of every written line, not just this one
    const written = rows().filter((r) => r.querySelector(".ink-in").value.trim()).map(rowBox);
    const right = Math.max(b.textRight, ...written.map((w) => w.textRight));
    const x = Math.min(Math.max(right + 80, 360), $("sheet").clientWidth - 460);
    // long lines leave no room on the right: sit below the writing instead of on top of it
    let y = b.top + 40;
    if (x < right + 40) y = Math.max(b.top + b.height, ...written.map((w) => w.top + w.height)) + 28;
    dot.style.left = `${x}px`; dot.style.top = `${y}px`;
    dot.onclick = () => (bubble ? hideBubble() : state.result?.status === "error" ? showNudge(state.result) : check());
    layer().appendChild(dot);
    return { x, y };
  }
  function showBubbleAt(li, opts) {
    hideBubble();
    const p = placeDot(li);
    bubble = el("div", "g-bubble"); bubble.setAttribute("role", "dialog"); bubble.setAttribute("aria-label", "GUIDEAi");
    fillBubble(bubble, opts);
    bubble.style.left = `${p.x + 20}px`; bubble.style.top = `${p.y - 8}px`;
    layer().appendChild(bubble);
    const bottom = bubble.getBoundingClientRect().bottom;
    if (bottom > innerHeight - 70) window.scrollBy({ top: bottom - innerHeight + 90, behavior: "smooth" });
    return bubble;
  }

  function showNudge(r) {
    const li = rows()[r.first_error];
    showBubbleAt(li, {
      header: [{ text: `Checked ${plural(r.nudge.checked, "line")}` }, { text: "1 to look at", cls: "blue" }],
      text: r.nudge.text, sub: r.nudge.sub,
      buttons: [
        { label: "I'll fix it", primary: true, onClick: fixIt },
        { label: "Hint", onClick: () => openHint(Math.max(1, state.hintLevel + (state.hintLevel ? 1 : 0))) },
        { label: "Show me", onClick: () => openHint(Math.max(3, state.hintLevel)) },
      ],
    });
  }
  function fixIt() {
    state.fixing = true;
    hideBubble(); closeHint();
    const r = state.result; const li = rows()[r?.first_error ?? 0];
    if (r) placeDot(li);
    const inp = li.querySelector(".ink-in");
    inp.focus(); inp.setSelectionRange(inp.value.length, inp.value.length);
  }

  function solved() {
    hideBubble(); closeHint();
    const r = state.result;
    const okRows = r.lines.filter((l) => l.status === "ok");
    const last = rows()[okRows[okRows.length - 1].index];
    last.classList.add("solved-last");
    const used = state.maxHint;
    const header = [{ text: "All lines check out", cls: "green" },
      { text: used === 0 ? (state.hadError ? "no hints used after the first nudge" : "no hints needed") : `${used} hint${used > 1 ? "s" : ""} used` }];
    const text = state.hadError && used === 0 ? "You found the slip yourself. Ready to try a new problem with no hints?"
      : used === 0 ? "Clean work. Ready to try a new problem?"
      : "You got there. Ready to try a similar problem with fewer hints?";
    if (state.problem.id) document.querySelector(`#problemList li[data-id="${state.problem.id}"]`)?.classList.add("done");
    showBubbleAt(last, { header, text, buttons: [
      { label: "New problem", primary: true, onClick: newProblem },
      { label: "Done for now", onClick: doneForNow },
    ] });
  }
  async function newProblem() {
    const fam = state.problem.family || "product_trig";
    const p = await api(`/api/similar?family=${encodeURIComponent(fam)}&avoid=${encodeURIComponent(state.problem.text)}`);
    setProblem({ ...p, id: null }, typeof state.qNumber === "number" ? `${state.qNumber}b` : "★");
    $("qLabel").textContent = `QUESTION ${state.qNumber} · SIMILAR`;
  }
  async function doneForNow() {
    const s = await api(`/api/evidence?session=${state.session}`).catch(() => null);
    const text = s ? `Today: ${s.problems_solved} of ${s.problems_tried} solved, ${s.solved_without_high_hints} with no more than a small hint.`
      : "Nice work today.";
    const sub = s && s.wrong_but_sure ? `${s.wrong_but_sure} time${s.wrong_but_sure > 1 ? "s" : ""} you felt sure and it slipped. Those ideas come back first next time.` : null;
    showBubbleAt(lastRow(), { header: [{ text: "Session saved" }], text, sub,
      buttons: [{ label: "Close", primary: true, onClick: hideBubble }] });
  }

  // ---------- "not sure where to even start" (screen 22) ----------
  async function stuck() {
    const lines = lineTexts();
    try {
      const h = await api("/api/hint", { problem: state.problem.text, lines: lines.map((t) => (stuckText(t) ? "" : t)),
        level: 1, session: state.session, problem_id: state.problem.id });
      const anchor = rows().find((li) => stuckText(li.querySelector(".ink-in").value)) || rows()[0];
      showBubbleAt(anchor, { text: h.text, choices: h.choices,
        onChoice: (c) => { if (c.correct) setTimeout(() => {
          const free = rows().find((li) => !li.querySelector(".ink-in").value.trim() || stuckText(li.querySelector(".ink-in").value));
          if (free) { free.querySelector(".ink-in").value = ""; free.querySelector(".ink-in").focus(); }
        }, 50); },
        buttons: [{ label: "Close", onClick: hideBubble }] });
    } catch (e) { /* ignore */ }
  }

  // ---------- hint card (screen 23) ----------
  let hintBox = null;
  function closeHint() { hintBox?.remove(); hintBox = null; state.hintOpen = false; document.querySelectorAll(".slip.pulse").forEach((s) => s.classList.remove("pulse")); }
  async function openHint(level) {
    const r = state.result; if (!r) return;
    level = Math.min(5, Math.max(1, level));
    try {
      const h = await api("/api/hint", { problem: state.problem.text, problem_id: state.problem.id, lines: lineTexts(),
        level, session: state.session });
      state.hintLevel = h.level; state.maxHint = Math.max(state.maxHint, h.level); state.hintOpen = true;
      hideBubble();
      if (!hintBox) { hintBox = el("div", "g-hint"); hintBox.setAttribute("role", "dialog"); hintBox.setAttribute("aria-label", "Hint"); layer().appendChild(hintBox); }
      fillHint(hintBox, h, {
        maxLevel: state.maxHint,
        onNext: () => openHint(state.hintLevel + 1),
        onTab: (lv) => openHint(lv),
        onFix: fixIt,
        onClose: () => { closeHint(); if (state.result?.status === "error") placeDot(rows()[state.result.first_error]); },
      });
      const q = document.querySelector(".question").getBoundingClientRect(), sheet = $("sheet").getBoundingClientRect();
      const w = Math.min(600, sheet.width - 32);
      hintBox.style.width = `${w}px`;
      hintBox.style.left = `${Math.max(sheet.width - w - 48, sheet.width * 0.5)}px`;
      hintBox.style.top = `${q.top - sheet.top - 10}px`;
      if (h.circle) document.querySelectorAll(".slip").forEach((s) => s.classList.add("pulse"));
      if (r.first_error != null) placeDot(rows()[r.first_error]);
    } catch (e) { /* ignore */ }
  }

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") { hideBubble(); closeHint(); closeMenu(); }
    if (e.key === "Enter" && e.altKey && !e.target.closest(".ink-in")) { e.preventDefault(); check(); }
  });
  window.addEventListener("resize", () => { if (state.result) { drawMarks(state.result); } });

  // expose a tiny hook for automated checks
  window.GNotes = { check, openHint, setLines: (arr) => {
    $("lines").textContent = "";
    arr.forEach((t) => addLine(null, t).classList.toggle("stuck", stuckText(t)));
    addLine(); state.result = null; state.maxHint = 0; state.hadError = false; clearMarks();
  } };

  const start = () => loadProblems().catch((e) => {
    $("qPrompt").textContent = "Can't reach the GUIDEAi engine. Is it running? " + e.message;
  });
  if (document.readyState === "complete") start(); else window.addEventListener("load", start);
})();

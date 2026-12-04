// The overlay: GUIDEAi marks the working on the student's real screen.
// This page fills the screen, is transparent, and lets clicks through
// except on the bubble and hint card.
(() => {
  const { el, api, fillBubble, fillHint } = window.GBuddy;
  const bridge = window.guideai || null;
  const layer = document.getElementById("layer");
  const status = document.getElementById("status");
  const plural = (n, w) => `${n} ${w}${n === 1 ? "" : "s"}`;

  const state = { subject: "maths", problem: null, lines: [], boxes: [], result: null, hintLevel: 0, maxHint: 0, hadError: false, session: "overlay" };
  const W = () => innerWidth, H = () => innerHeight;

  function setStatus(html, busy = false) { status.innerHTML = html; status.classList.toggle("busy", busy); }
  const idle = () => setStatus("GUIDEAi · <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>Space</kbd> to check your lines");

  // let clicks through everywhere except on our cards
  function interactive(on) { bridge?.setInteractive?.(on); }
  document.addEventListener("mouseover", (e) => interactive(!!e.target.closest(".g-bubble, .g-hint, .g-dot, .status")));

  function clear() { layer.textContent = ""; state.hintLevel = 0; interactive(false); }

  // box = [x0, y0, x1, y1] as fractions of the screen
  const px = (b) => ({ x0: b[0] * W(), y0: b[1] * H(), x1: b[2] * W(), y1: b[3] * H() });

  function drawMarks(r) {
    layer.textContent = "";
    for (const l of r.lines) {
      const box = state.boxes[l.index]; if (!box) continue;
      const b = px(box), cy = (b.y0 + b.y1) / 2;
      const put = (node, left) => { const m = el("div", "mk"); m.style.left = `${left}px`; m.style.top = `${cy - 16}px`;
        m.style.width = "32px"; m.style.height = "32px"; m.appendChild(node); layer.appendChild(m); };
      if (l.status === "ok") put(el("span", "g-tick"), b.x0 - 52);
      if (l.status === "error" && l.index === r.first_error) {
        put(el("span", "g-bang", "!"), b.x0 - 54);
        const ring = el("div", "ring-line g-ring pulse");
        const padX = 14, padY = 8;
        Object.assign(ring.style, { left: `${b.x0 - padX}px`, top: `${b.y0 - padY}px`,
          width: `${b.x1 - b.x0 + 2 * padX}px`, height: `${b.y1 - b.y0 + 2 * padY}px` });
        layer.appendChild(ring);
      }
    }
    if (r.carried?.length) {
      const a = px(state.boxes[r.carried[0]] || [0, 0, 0, 0]), z = px(state.boxes[r.carried[r.carried.length - 1]] || [0, 0, 0, 0]);
      const nums = r.carried.map((i) => i + 1);
      const note = el("div", "g-carry-note");
      note.append(nums.length === 1 ? `Line ${nums[0]} follows from` : `Lines ${nums[0]}–${nums[nums.length - 1]} follow from`,
        el("br"), `line ${r.first_error + 1}`);
      Object.assign(note.style, { background: "rgba(255,255,255,.9)", padding: "2px 8px", borderRadius: "6px", whiteSpace: "nowrap" });
      if (a.x0 - 74 > 190) {   // room in the left margin, as on the notes page
        note.style.right = `${W() - a.x0 + 74}px`; note.style.top = `${(a.y0 + z.y1) / 2 - 20}px`;
      } else {                 // otherwise just after the first carried line
        note.textContent = nums.length === 1 ? `follows from line ${r.first_error + 1}` : `these follow from line ${r.first_error + 1}`;
        note.style.textAlign = "left"; note.style.left = `${a.x1 + 14}px`; note.style.top = `${(a.y0 + a.y1) / 2 - 11}px`;
      }
      const ln = el("div", "g-carry-line");
      ln.style.left = `${a.x0 - 36}px`; ln.style.top = `${a.y0}px`; ln.style.height = `${z.y1 - a.y0}px`;
      layer.append(note, ln);
    }
  }

  let bubble = null, dot = null, hintBox = null;
  function anchorFor(index) {
    const box = state.boxes[index] || state.boxes[state.boxes.length - 1] || [0.4, 0.4, 0.6, 0.45];
    const b = px(box);
    // keep clear of every line of working, not just this one
    const right = Math.max(b.x1, ...state.boxes.filter(Boolean).map((bx) => px(bx).x1));
    if (right + 48 + 430 <= W()) return { x: right + 48, y: (b.y0 + b.y1) / 2 };  // room on the right
    return { x: Math.max(16, b.x0 + 40), y: b.y1 + 30 };                       // otherwise just below
  }
  function showBubble(index, opts) {
    bubble?.remove(); dot?.remove(); hintBox?.remove(); hintBox = null;
    const p = anchorFor(index);
    dot = el("button", "g-dot"); dot.style.left = `${p.x}px`; dot.style.top = `${p.y - 7}px`;
    dot.setAttribute("aria-label", "GUIDEAi");
    bubble = el("div", "g-bubble"); bubble.setAttribute("role", "dialog");
    fillBubble(bubble, opts);
    bubble.style.left = `${p.x + 20}px`;
    layer.append(dot, bubble);
    const h = bubble.getBoundingClientRect().height;
    bubble.style.top = `${Math.min(Math.max(12, p.y - 14), H() - h - 16)}px`;
    if (p.x + 20 + 390 > W()) bubble.style.left = `${W() - 406}px`;
    return bubble;
  }
  function closeAll() { bubble?.remove(); dot?.remove(); hintBox?.remove(); bubble = dot = hintBox = null; }

  async function check() {
    try {
      const r = await api("/api/check", { as_written: true, subject: state.subject, problem: state.problem, lines: state.lines, session: state.session });
      state.result = r;
      if (r.status === "error") state.hadError = true;
      drawMarks(r);
      setStatus(`Checked ${plural(r.nudge.checked, "line")}${r.status === "error" ? " · 1 to look at" : ""}`);
      if (r.status === "correct") return solved(r);
      if (r.status === "error") return nudge(r);
      showBubble(state.lines.length - 1, { header: [{ text: `Checked ${plural(r.nudge.checked, "line")}` }], text: r.nudge.text,
        buttons: [{ label: "Keep going", primary: true, onClick: done }] });
    } catch (e) {
      showBubble(0, { text: "I couldn't check that.", sub: e.message, buttons: [{ label: "OK", primary: true, onClick: done }] });
    }
  }
  function nudge(r) {
    showBubble(r.first_error, {
      header: [{ text: `Checked ${plural(r.nudge.checked, "line")}` }, { text: "1 to look at", cls: "blue" }],
      text: r.nudge.text, sub: r.nudge.sub,
      buttons: [
        { label: "I'll fix it", primary: true, onClick: fixIt },
        { label: "Hint", onClick: () => hint(Math.max(1, state.hintLevel ? state.hintLevel + 1 : 1)) },
        { label: "Show me", onClick: () => hint(Math.max(3, state.hintLevel)) },
      ],
    });
  }
  function fixIt() {
    closeAll();
    setStatus("Fix it in your notes, then press <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>Space</kbd> again");
    interactive(false);
  }
  function solved(r) {
    const used = state.maxHint;
    const okRows = r.lines.filter((l) => l.status === "ok");
    showBubble(okRows.length ? okRows[okRows.length - 1].index : 0, {
      header: [{ text: "All lines check out", cls: "green" },
        { text: used ? `${plural(used, "hint")} used` : state.hadError ? "no hints used after the first nudge" : "no hints needed" }],
      text: state.hadError && !used ? "You found the slip yourself. Ready to try a new problem with no hints?" : "Clean work. Ready for the next one?",
      buttons: [{ label: "Done for now", primary: true, onClick: done }],
    });
  }
  function done() { clear(); closeAll(); idle(); state.hadError = false; state.maxHint = 0; }

  async function hint(level) {
    const r = state.result; if (!r) return;
    const h = await api("/api/hint", { as_written: true, subject: state.subject, problem: state.problem, lines: state.lines, level: Math.min(5, level), session: state.session });
    state.hintLevel = h.level; state.maxHint = Math.max(state.maxHint, h.level);
    bubble?.remove(); bubble = null;
    if (!hintBox) { hintBox = el("div", "g-hint"); hintBox.setAttribute("role", "dialog"); layer.appendChild(hintBox); }
    fillHint(hintBox, h, { maxLevel: state.maxHint, onNext: () => hint(state.hintLevel + 1), onTab: (lv) => hint(lv),
      onFix: fixIt, onClose: () => { hintBox.remove(); hintBox = null; nudge(state.result); } });
    const p = anchorFor(r.first_error);
    const w = Math.min(560, W() - 32);
    hintBox.style.width = `${w}px`;
    hintBox.style.left = `${Math.min(p.x + 20, W() - w - 16)}px`;
    const hh = hintBox.getBoundingClientRect().height;
    hintBox.style.top = `${Math.min(Math.max(12, p.y - 60), H() - hh - 16)}px`;
    bridge?.speak?.(h.text.replace(/\\\(|\\\)/g, ""));
  }

  function askForQuestion() {
    showBubble(0, { text: "I can see your working, but not the question. What question are you answering?", buttons: [] });
    const row = el("form", "ask");
    const input = el("input"); input.placeholder = "e.g. Solve x^2 - 5x + 6 = 0";
    const go = el("button", "g-btn primary", "Check");
    row.append(input, go);
    row.onsubmit = (e) => { e.preventDefault(); if (input.value.trim()) { state.problem = input.value.trim(); check(); } };
    bubble.appendChild(row);
    interactive(true); setTimeout(() => input.focus(), 50);
  }

  async function onCapture(blob) {
    done();
    setStatus("Reading your screen…", true);
    const fd = new FormData(); fd.append("image", blob, "screen.png");
    try {
      const t = await api("/api/transcribe", fd);
      if (!t.lines?.length) {
        setStatus("No working found on screen");
        return showBubble(0, { text: "I couldn't find any working on your screen.", sub: "Put your notes in view and try again.",
          buttons: [{ label: "OK", primary: true, onClick: done }] });
      }
      state.subject = t.subject || "maths";
      state.lines = t.lines.map((l) => l.text);
      state.boxes = t.lines.map((l) => l.box);
      if (!t.problem) { state.problem = null; return askForQuestion(); }
      state.problem = t.problem;
      await check();
    } catch (e) {
      setStatus("Can't read the screen yet");
      showBubble(0, { text: "I can't read your screen yet.", sub: e.message,
        buttons: [{ label: "Open notes view", primary: true, onClick: () => bridge?.openNotes?.() },
                  { label: "Close", onClick: done }] });
    }
  }

  bridge?.onCapture?.(onCapture);
  bridge?.onClear?.(done);
  window.GOverlay = { onCapture, state };
  idle();
})();

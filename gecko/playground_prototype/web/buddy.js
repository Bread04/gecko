// GUIDEAi buddy: shared pieces for the notes page and the screen overlay.
// The page decides WHERE things go; this file decides how they look and behave.
window.GBuddy = (() => {
  const el = (tag, cls, text) => {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  };

  // ---------- maths ----------
  function tex(node, latex) {
    if (window.katex) { try { katex.render(latex, node, { throwOnError: false }); return; } catch {} }
    node.textContent = latex;
  }
  function inline(node, text) {
    node.textContent = "";
    // Gecko writes maths as $...$ (or \(...\)); everything else is plain text, never HTML
    for (const p of String(text).split(/(\\\(.+?\\\)|\$[^$\n]+\$)/s)) {
      if (p.startsWith("\\(") && p.endsWith("\\)")) { const s = el("span"); tex(s, p.slice(2, -2)); node.appendChild(s); }
      else if (p.length > 2 && p.startsWith("$") && p.endsWith("$")) { const s = el("span"); tex(s, p.slice(1, -1)); node.appendChild(s); }
      else if (p) node.appendChild(document.createTextNode(p));
    }
    return node;
  }

  // "x^2 sin(3x)" -> x² style HTML for the handwriting view (display only)
  function inkHTML(text) {
    const esc = (s) => s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
    let t = esc(text);
    t = t.replace(/\^\(([^()]{1,20})\)/g, "<sup>$1</sup>").replace(/\^(-?[0-9a-z]+)/gi, "<sup>$1</sup>");
    t = t.replace(/\*/g, " × ").replace(/sqrt/g, "√").replace(/'/g, "′").replace(/(&lt;-|←)/, "←");
    return t;
  }

  // ---------- API ----------
  let BASE = "";
  async function api(path, body) {
    const opt = body instanceof FormData ? { method: "POST", body }
      : body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {};
    const r = await fetch(BASE + path, opt);
    const data = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(data.detail || `Request failed (${r.status})`);
    return data;
  }

  // ---------- bubble ----------
  // opts: {header: [{text, cls}], text, sub, buttons: [{label, primary, onClick}], choices, onChoice, link}
  function fillBubble(box, opts) {
    box.textContent = "";
    if (opts.header?.length) {
      const h = el("div", "g-head");
      if (opts.dots) {
        const d = el("span", "dots");
        for (let i = 0; i < opts.dots.total; i++) d.appendChild(el("i", i < opts.dots.at ? "on" : i === opts.dots.at ? "now" : ""));
        h.appendChild(d);
      }
      opts.header.forEach((part, i) => {
        if (i) h.appendChild(el("span", "", "·"));
        h.appendChild(el("span", part.cls || "", part.text));
      });
      box.appendChild(h);
    }
    if (opts.text) box.appendChild(inline(el("div", "g-text"), opts.text));
    if (opts.sub) box.appendChild(inline(el("div", "g-sub"), opts.sub));
    const fb = el("div", "g-feedback");
    fb.hidden = true;
    if (opts.choices?.length) {
      const row = el("div", "g-btns");
      for (const c of opts.choices) {
        const b = el("button", "g-btn", c.label);
        b.onclick = () => {
          row.querySelectorAll(".g-btn").forEach((x) => x.classList.remove("choice-right", "choice-wrong"));
          if (c.correct === true) b.classList.add("choice-right");
          if (c.correct === false) b.classList.add("choice-wrong");
          inline(fb, c.feedback || ""); fb.hidden = false;
          opts.onChoice?.(c);
        };
        row.appendChild(b);
      }
      box.appendChild(row);
    }
    box.appendChild(fb);
    if (opts.buttons?.length) {
      const row = el("div", "g-btns");
      for (const b of opts.buttons) {
        const btn = el("button", "g-btn" + (b.primary ? " primary" : ""), b.label);
        btn.onclick = b.onClick;
        row.appendChild(btn);
      }
      if (opts.link) { const a = el("button", "g-link", opts.link.label); a.onclick = opts.link.onClick; row.appendChild(a); }
      box.appendChild(row);
    }
    return box;
  }

  // ---------- visual hint: real slope vs the slope from the student's line ----------
  function plot(container, vis) {
    container.textContent = "";
    const W = 560, H = 210, pad = 18;
    const xs = vis.x, ys = vis.y;
    let ymin = Math.min(...ys), ymax = Math.max(...ys);
    const span = ymax - ymin || 1; ymin -= span * 0.15; ymax += span * 0.15;
    const X = (v) => pad + ((v - xs[0]) / (xs[xs.length - 1] - xs[0])) * (W - 2 * pad);
    const Y = (v) => H - pad - ((v - ymin) / (ymax - ymin)) * (H - 2 * pad);
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`); svg.setAttribute("class", "g-plot");
    svg.setAttribute("role", "img"); svg.setAttribute("aria-label", "Graph of the function with two slope lines");
    const line = (cls, x1, y1, x2, y2) => { const l = document.createElementNS(ns, "line");
      Object.entries({ x1, y1, x2, y2, class: cls }).forEach(([k, v]) => l.setAttribute(k, v)); svg.appendChild(l); return l; };
    if (ymin < 0 && ymax > 0) line("axis", pad, Y(0), W - pad, Y(0));
    if (xs[0] < 0 && xs[xs.length - 1] > 0) line("axis", X(0), pad, X(0), H - pad);
    const path = document.createElementNS(ns, "path");
    path.setAttribute("class", "curve");
    path.setAttribute("d", xs.map((v, i) => `${i ? "L" : "M"}${X(v).toFixed(1)},${Y(ys[i]).toFixed(1)}`).join(""));
    svg.appendChild(path);
    const real = line("real", 0, 0, 0, 0), theirs = line("theirs", 0, 0, 0, 0);
    const pt = document.createElementNS(ns, "circle"); pt.setAttribute("r", 5.5); pt.setAttribute("class", "pt"); svg.appendChild(pt);
    const clipLen = (xs[xs.length - 1] - xs[0]) * 0.16;
    const set = (i) => {
      const x0 = xs[i], y0 = ys[i];
      for (const [ln, m] of [[real, vis.true_slope[i]], [theirs, vis.their_slope[i]]]) {
        // keep each tangent the same length on screen, whatever its slope
        const sx = (W - 2 * pad) / (xs[xs.length - 1] - xs[0]), sy = (H - 2 * pad) / (ymax - ymin);
        const dx = clipLen / Math.sqrt(1 + (m * sy / sx) ** 2);
        ln.setAttribute("x1", X(x0 - dx)); ln.setAttribute("y1", Y(y0 - m * dx));
        ln.setAttribute("x2", X(x0 + dx)); ln.setAttribute("y2", Y(y0 + m * dx));
      }
      pt.setAttribute("cx", X(x0)); pt.setAttribute("cy", Y(y0));
    };
    container.appendChild(svg);
    const legend = el("div", "g-legend");
    const a = el("span"); a.append(el("i"), document.createTextNode("real slope"));
    const b = el("span"); b.append(el("i", "d"), document.createTextNode("slope from your line"));
    legend.append(a, b);
    const slider = el("label", "g-slider");
    const input = el("input"); input.type = "range"; input.min = 0; input.max = xs.length - 1; input.value = vis.start ?? 0;
    input.setAttribute("aria-label", "Move the point");
    input.oninput = () => set(+input.value);
    slider.append(document.createTextNode("Move the point"), input);
    container.append(slider, legend);
    set(+input.value);
  }

  // ---------- hint card ----------
  function fillHint(box, hint, { onNext, onFix, onTab, onClose, maxLevel }) {
    box.textContent = "";
    const strip = el("div", "strip");
    const top = el("div", "top");
    top.append(el("div", "title", `Hint ${hint.level} of 5 · ${hint.title}`), el("div", "lock", "🔒 Final answer never shown"));
    const bars = el("div", "bars"), tabs = el("div", "tabs");
    (hint.tabs || ["Question", "Principle", "Show the slip", "Visual hint", "Similar example"]).forEach((t, i) => {
      const lv = i + 1;
      const bar = el("button", "bar" + (lv < hint.level ? " done" : lv === hint.level ? " now" : ""));
      bar.setAttribute("aria-label", `Hint ${lv}: ${t}`);
      if (lv <= maxLevel) bar.onclick = () => onTab(lv); else bar.disabled = true;
      bars.appendChild(bar);
      tabs.appendChild(el("span", lv === hint.level ? "now" : "", t));
    });
    strip.append(top, bars, tabs);
    if (hint.visual) { const v = el("div", "vis"); plot(v, hint.visual); strip.appendChild(v); }
    const card = el("div", "card");
    const close = el("button", "g-close", "×"); close.setAttribute("aria-label", "Close hints"); close.onclick = onClose;
    card.appendChild(close);
    const buttons = [{ label: "I'll fix it", primary: true, onClick: onFix }];
    if (hint.level < 5 && hint.level > 0) buttons.push({ label: "Smaller step", onClick: onNext });
    fillBubble(card, { text: hint.text, choices: hint.choices, buttons });
    box.append(strip, card);
  }

  return { el, tex, inline, inkHTML, api, fillBubble, fillHint, plot, setBase: (b) => { BASE = b; } };
})();

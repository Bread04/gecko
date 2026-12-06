/* Exact fair-die sampling distributions and a reusable predict/explore/explain activity. */
(function (root) {
  "use strict";
  const cache = new Map();
  let serial = 0;
  function distribution(n) {
    if (![1, 2, 10, 100].includes(n)) throw new RangeError("Choose 1, 2, 10 or 100 rolls");
    if (cache.has(n)) return cache.get(n);
    // Index k represents a sum of n+k: convolve the six equally likely outcomes.
    let probabilities = [1];
    for (let roll = 0; roll < n; roll++) {
      const next = new Array(probabilities.length + 5).fill(0);
      probabilities.forEach((p, k) => { for (let face = 0; face < 6; face++) next[k + face] += p / 6; });
      probabilities = next;
    }
    const result = probabilities.map((p, k) => ({mean: (n + k) / n, p}));
    cache.set(n, result);
    return result;
  }
  function bins(n) {
    const points = distribution(n), group = n === 100 ? 5 : 1, out = [];
    for (let k = 0; k < points.length; k += group) {
      const chunk = points.slice(k, k + group), width = chunk.length / n;
      const p = chunk.reduce((sum, point) => sum + point.p, 0);
      out.push({x: (chunk[0].mean + chunk[chunk.length - 1].mean) / 2, width, p, density: p / width});
    }
    return out;
  }
  function chart(n, id) {
    const x = value => 48 + (value - 0.5) / 6 * 596;
    const y = value => 210 - value / 2.5 * 166;
    const bars = bins(n).map(b => `<rect x="${x(b.x - b.width / 2)}" y="${y(b.density)}" width="${b.width / 6 * 596}" height="${210 - y(b.density)}"><title>Average near ${b.x.toFixed(2)}: ${(100 * b.p).toPrecision(3)}% probability in this bin</title></rect>`).join("");
    return `<svg viewBox="0 0 680 265" role="img" aria-labelledby="${id}-chart-title ${id}-chart-desc">
      <title id="${id}-chart-title">Distribution of the average of ${n} independent fair die rolls</title>
      <desc id="${id}-chart-desc">Exact probabilities grouped into histogram bins. Both axes stay fixed when sample size changes. Mean 3.5; variance ${(35 / 12 / n).toFixed(4)}; standard error ${Math.sqrt(35 / 12 / n).toFixed(4)}.</desc>
      ${[0, 1, 2].map(v => `<line class="grid" x1="48" x2="644" y1="${y(v)}" y2="${y(v)}"/><text x="36" y="${y(v) + 4}" text-anchor="end">${v}</text>`).join("")}
      <text x="48" y="20">Probability density</text><g class="dice-bars">${bars}</g>
      <line class="mean-line" x1="${x(3.5)}" x2="${x(3.5)}" y1="38" y2="210"/>
      <text x="${x(3.5) + 7}" y="39">Mean 3.5</text>
      ${[1,2,3,4,5,6].map(v => `<text x="${x(v)}" y="232" text-anchor="middle">${v}</text>`).join("")}
      <text x="346" y="257" text-anchor="middle">Average score across one group of rolls</text></svg>`;
  }
  function values(n) {
    return `<div class="dice-stats"><div><span>Centre</span><strong>3.5</strong></div><div><span>Variance</span><strong>${(35 / 12 / n).toFixed(4)}</strong></div><div><span>Standard error</span><strong>${Math.sqrt(35 / 12 / n).toFixed(4)}</strong></div></div>`;
  }
  function visual() {
    const id = `dice-${++serial}`;
    return `<section class="dice-activity" data-dice="${id}" data-n="1" aria-label="Explore the average of fair die rolls">
      <span class="label">Predict · explore · explain</span><h3>Why do averages become more predictable?</h3>
      <p>Roll a fair die, take the average, then repeat the whole experiment many times. Each histogram describes those averages.</p>
      <fieldset class="prediction"><legend>Before looking: from 1 roll to 100 rolls, what happens to the spread of the averages?</legend>
        ${[["narrower","It gets narrower"],["same","It stays the same"],["wider","It gets wider"]].map(([v,t]) => `<label><input type="radio" name="${id}-prediction" value="${v}"> ${t}</label>`).join("")}
      </fieldset><button type="button" class="btn primary" data-dice-reveal>Explore my prediction</button>
      <p class="dice-feedback" role="status"></p>
      <div class="dice-exploration" hidden><fieldset class="sample-sizes"><legend>Rolls in each average</legend>
        ${[1,2,10,100].map(n => `<label><input type="radio" name="${id}-sample" value="${n}" ${n===1 ? "checked" : ""}> n = ${n}</label>`).join("")}</fieldset>
        <div class="dice-chart">${chart(1,id)}</div><div class="dice-values" aria-live="polite">${values(1)}</div>
        <p class="dice-caption">Exact fair-die probabilities, with fixed axes. Bar area is probability; height is probability per unit of average score. At n = 100, nearby outcomes are grouped into bins of width 0.05 (the last bin is smaller).</p>
        <details class="supplement"><summary>See the relationships</summary><div class="supplement-body"><p>Mean = 3.5. Variance = (35/12) ÷ n. Standard error = √((35/12) ÷ n).</p><p>The standard error is the standard deviation of the sampling distribution. Increasing n makes extreme averages less likely; a larger sample is not guaranteed to be closer to 3.5 on every attempt.</p></div></details>
        <label class="reflection">What changed, and what stayed the same?<textarea data-dice-reflection rows="2" placeholder="Use your own words. Why are averages near 3.5 more common?"></textarea></label>
        <p class="dice-caption">Exploring this picture does not mark the idea as demonstrated. An independent check comes next.</p>
      </div></section>`;
  }
  function wire(doc) {
    doc.addEventListener("click", event => {
      const button = event.target.closest("[data-dice-reveal]");
      if (!button) return;
      const box = button.closest("[data-dice]"), picked = box.querySelector(".prediction input:checked");
      const feedback = box.querySelector(".dice-feedback");
      if (!picked) { feedback.textContent = "Choose a prediction first. It is fine to be unsure."; return; }
      box.dataset.prediction = picked.value;
      feedback.textContent = picked.value === "narrower" ? "Compare the sample sizes and see whether the picture supports your prediction."
        : "Keep your prediction in mind. Compare 1 roll with 100 rolls, then explain any difference.";
      box.querySelector(".dice-exploration").hidden = false;
      box.querySelectorAll(".prediction input").forEach(input => input.disabled = true);
      button.hidden = true;
    });
    doc.addEventListener("change", event => {
      const input = event.target.closest(".sample-sizes input");
      if (!input) return;
      const box = input.closest("[data-dice]"), n = Number(input.value);
      box.dataset.n = String(n);
      box.querySelector(".dice-chart").innerHTML = chart(n, box.dataset.dice);
      box.querySelector(".dice-values").innerHTML = values(n);
    });
  }
  const api = {distribution, bins, chart, visual, wire};
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else { root.GeckoLearning = api; wire(document); }
})(typeof window === "undefined" ? globalThis : window);

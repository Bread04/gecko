// Run with GUIDEAI_SELFTEST=1 and GUIDEAI_DEMO_TRANSCRIPT=<file>: opens a stand-in
// PDF reader with handwritten working, writes a matching "screen reading" (what
// DeepSeek would return) to that file, presses the shortcut, and saves screenshots
// to ./selftest-out. Used to check the app before shipping. Not part of the product.
const { BrowserWindow, screen } = require("electron");
const fs = require("fs");
const path = require("path");

const OUT = path.join(__dirname, "selftest-out");
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

module.exports = async function selftest(app, layer, captureAndCheck) {
  fs.mkdirSync(OUT, { recursive: true });
  const report = {};
  try {
    const d = screen.getPrimaryDisplay();
    const reader = new BrowserWindow({ x: 40, y: 30, width: 900, height: 820, show: true, webPreferences: { contextIsolation: true } });
    await reader.loadFile(path.join(__dirname, "selftest-notes.html"));
    await wait(1200);
    const rects = await reader.webContents.executeJavaScript(
      `[...document.querySelectorAll('.ink span')].map(s => { const r = s.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom, s.textContent]; })`);
    const cb = reader.getContentBounds();
    const lines = rects.map(([l, t, r, b, text]) => ({
      text: text.replace(/²/g, "^2").replace(/′/g, "'"),
      box: [(cb.x + l) / d.bounds.width, (cb.y + t) / d.bounds.height, (cb.x + r) / d.bounds.width, (cb.y + b) / d.bounds.height],
    }));
    fs.writeFileSync(process.env.GUIDEAI_DEMO_TRANSCRIPT, JSON.stringify({ problem: "y = x^2 sin(3x)", lines }));
    report.lines = lines.map((l) => l.text);
    report.reader_bounds = cb;
    report.display = d.bounds;

    await wait(1500);
    await captureAndCheck();
    await wait(2500);
    report.status_after_check = await layer.webContents.executeJavaScript("document.getElementById('status').textContent");
    report.marks = await layer.webContents.executeJavaScript(
      "({ticks: document.querySelectorAll('.g-tick').length, bang: document.querySelectorAll('.g-bang').length, ring: document.querySelectorAll('.g-ring').length, bubble: document.querySelector('.g-bubble .g-text')?.textContent})");
    fs.writeFileSync(path.join(OUT, "reader.png"), (await reader.capturePage()).toPNG());
    fs.writeFileSync(path.join(OUT, "layer-nudge.png"), (await layer.capturePage()).toPNG());

    await layer.webContents.executeJavaScript("document.querySelectorAll('.g-bubble .g-btn')[1].click()");
    await wait(1500);
    report.hint_title = await layer.webContents.executeJavaScript("document.querySelector('.g-hint .title')?.textContent");
    fs.writeFileSync(path.join(OUT, "layer-hint.png"), (await layer.capturePage()).toPNG());
  } catch (e) {
    report.error = String((e && e.stack) || e);
  }
  fs.writeFileSync(path.join(OUT, "report.json"), JSON.stringify(report, null, 2));
  app.isQuitting = true;
  app.quit();
};

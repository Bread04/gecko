// Run with GUIDEAI_SELFTEST=1: drives the real windows and saves screenshots
// to ./selftest-out. Used to check the app before shipping. Not part of the product.
const { BrowserWindow, ipcMain } = require("electron");
const fs = require("fs");
const path = require("path");

const OUT = path.join(__dirname, "selftest-out");
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const ENGINE = process.env.GUIDEAI_URL || "http://localhost:8787";

async function drive(win, js) { return win.webContents.executeJavaScript(js, true); }
async function shot(win, name) {
  const img = await win.capturePage();
  fs.writeFileSync(path.join(OUT, name), img.toPNG());
  return img.getSize();
}

const fill = (problemIndex, working) => `
  (async () => {
    const wait = (ms) => new Promise(r => setTimeout(r, ms));
    for (let i = 0; i < 40 && !document.querySelector('#problemList li'); i++) await wait(100);
    const items = document.querySelectorAll('#problemList li button');
    if (items[${problemIndex}]) items[${problemIndex}].click();
    else { document.getElementById('ownInput').value = 'y = x^2 sin(3x)'; document.getElementById('ownBtn').click(); }
    document.getElementById('working').value = ${JSON.stringify(working)};
    document.querySelector('.confidence button[data-c="sure"]').click();
    document.getElementById('checkBtn').click();
    await wait(800);
    return document.getElementById('summary').textContent;
  })()`;
const hints = (n) => `
  (async () => {
    const wait = (ms) => new Promise(r => setTimeout(r, ms));
    for (let i = 0; i < ${n}; i++) { document.getElementById('hintBtn').click(); await wait(600); }
    return [...document.querySelectorAll('.hint')].map(h => h.innerText.replace(/\\s+/g, ' ')).join(' || ');
  })()`;

module.exports = async function selftest(app, buddy, pointer) {
  fs.mkdirSync(OUT, { recursive: true });
  const report = {};
  try {
    // 1. full web app
    const web = new BrowserWindow({ width: 1280, height: 900, show: true, webPreferences: { contextIsolation: true } });
    await web.loadURL(ENGINE + "/");
    await wait(1500);
    report.web_summary = await drive(web, fill(1, "u = x^2\nv = sin(3x)\nu' = 2x\nv' = cos(3x)\ndy/dx = u'v + uv'"));
    report.web_hints = await drive(web, hints(3));
    await wait(600);
    report.web_size = await shot(web, "web-error-hints.png");
    await drive(web, `document.getElementById('working').value = "u = x^2\\nv = sin(3x)\\nu' = 2x\\nv' = 3cos(3x)\\ndy/dx = u'v + uv'\\n= 2x sin(3x) + 3x^2 cos(3x)"; document.getElementById('checkBtn').click();`);
    await wait(900);
    report.web_fixed = await drive(web, "document.getElementById('summary').textContent");
    await shot(web, "web-solved.png");

    // 2. overlay buddy panel
    await wait(500);
    buddy.showInactive();
    report.overlay_bridge = await drive(buddy, "typeof window.guideai + ' / capture button hidden: ' + document.getElementById('captureBtn').hidden");
    report.overlay_summary = await drive(buddy, fill(-1, "dy/dx = 2x sin(3x) + x^2 cos(3x)"));
    report.overlay_hints = await drive(buddy, hints(2));
    await wait(600);
    report.overlay_size = await shot(buddy, "overlay-buddy.png");

    // 3. pointer ring
    ipcMain.emit("point", {}, [0.30, 0.42, 0.62, 0.48]);
    await wait(700);
    report.pointer_visible = pointer.isVisible();
    await shot(pointer, "pointer-ring.png");

    // 4. screen capture path (transcription needs an API key; without one we expect a clear message)
    await drive(buddy, "document.getElementById('captureBtn').click()");
    await wait(2500);
    report.capture_status = await drive(buddy, "document.getElementById('status').textContent");
  } catch (e) {
    report.error = String(e && e.stack || e);
  }
  fs.writeFileSync(path.join(OUT, "report.json"), JSON.stringify(report, null, 2));
  app.isQuitting = true;
  app.quit();
};

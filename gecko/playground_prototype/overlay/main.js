// GUIDEAi overlay: no app window. A transparent layer over the whole screen
// where GUIDEAi marks your own notes (ticks, a ring on the slip, a bubble).
//
//  Ctrl/Cmd + Shift + Space   capture the screen, read the working, mark it
//  Ctrl/Cmd + Shift + G       clear the marks
//  Tray icon                  check, open the notes view, speak hints, quit
//
// Clicks pass straight through to your apps, except on GUIDEAi's own cards.
const { app, BrowserWindow, Tray, Menu, globalShortcut, ipcMain, desktopCapturer, screen, nativeImage, shell } = require("electron");
const path = require("path");
const http = require("http");
const { spawn } = require("child_process");

const ENGINE = process.env.GUIDEAI_URL || "http://localhost:8765"; // the Gecko playground
const CAPTURE_KEY = "CommandOrControl+Shift+Space";
const CLEAR_KEY = "CommandOrControl+Shift+G";

let layer = null;
let tray = null;
let engineProc = null;
let speak = false;

function ping(url) {
  return new Promise((resolve) => {
    const req = http.get(`${url}/api/health`, (res) => { res.resume(); resolve(res.statusCode === 200); });
    req.on("error", () => resolve(false));
    req.setTimeout(1500, () => { req.destroy(); resolve(false); });
  });
}

async function ensureEngine() {
  if (await ping(ENGINE)) return true;
  if (process.env.GUIDEAI_URL) return false; // a remote engine was chosen: don't start one
  const repo = path.resolve(__dirname, "..", "..", "..");  // start the Gecko playground (R3 tutor) if it isn't running
  const py = process.env.GUIDEAI_PYTHON || (process.platform === "win32" ? "python" : "python3");
  engineProc = spawn(py, ["-m", "gecko.playground_prototype"], { cwd: repo, stdio: "inherit" });
  engineProc.on("error", (e) => console.error("Could not start the engine:", e.message));
  for (let i = 0; i < 40; i++) {
    await new Promise((r) => setTimeout(r, 250));
    if (await ping(ENGINE)) return true;
  }
  return false;
}

function trayIcon() {
  // a 16x16 blue dot, drawn in code so the app needs no image files
  const size = 16, buf = Buffer.alloc(size * size * 4);
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    const d = Math.hypot(x - 7.5, y - 7.5), i = (y * size + x) * 4;
    const a = Math.max(0, Math.min(1, 6.5 - d));
    buf[i] = 0xF9; buf[i + 1] = 0x68; buf[i + 2] = 0x3B; buf[i + 3] = Math.round(a * 255); // BGRA of #3B68F9
  }
  return nativeImage.createFromBitmap(buf, { width: size, height: size });
}

function createLayer() {
  const d = screen.getPrimaryDisplay();
  layer = new BrowserWindow({
    ...d.bounds, frame: false, transparent: true, resizable: false, movable: false, alwaysOnTop: true,
    skipTaskbar: true, focusable: true, hasShadow: false, show: false, fullscreenable: false,
    webPreferences: { preload: path.join(__dirname, "preload.js"), contextIsolation: true, nodeIntegration: false },
  });
  layer.setAlwaysOnTop(true, "screen-saver");
  layer.setVisibleOnAllWorkspaces(true, { visibleOnFullScreen: true });
  layer.setIgnoreMouseEvents(true, { forward: true }); // clicks go through to your notes
  layer.loadURL(`${ENGINE}/overlay`);
  layer.once("ready-to-show", () => layer.showInactive());
  layer.on("close", (e) => { if (!app.isQuitting) { e.preventDefault(); } });
}

async function captureScreen() {
  const d = screen.getPrimaryDisplay();
  layer.hide(); // never capture GUIDEAi's own marks
  await new Promise((r) => setTimeout(r, 160));
  try {
    const sources = await desktopCapturer.getSources({
      types: ["screen"],
      thumbnailSize: { width: Math.round(d.size.width * d.scaleFactor), height: Math.round(d.size.height * d.scaleFactor) },
    });
    const src = sources.find((s) => s.display_id === String(d.id)) || sources[0];
    if (!src) throw new Error("No screen to capture. On macOS, allow Screen Recording for this app.");
    return src.thumbnail.toPNG();
  } finally {
    layer.showInactive();
  }
}

async function captureAndCheck() {
  try {
    const png = await captureScreen();
    layer.webContents.send("captured", png);
  } catch (e) {
    console.error(e);
  }
}

function clearMarks() { layer.webContents.send("clear"); layer.setIgnoreMouseEvents(true, { forward: true }); }

function buildTray() {
  tray = new Tray(trayIcon());
  tray.setToolTip("GUIDEAi");
  tray.setContextMenu(Menu.buildFromTemplate([
    { label: "Check my screen  (Ctrl/Cmd+Shift+Space)", click: captureAndCheck },
    { label: "Clear marks  (Ctrl/Cmd+Shift+G)", click: clearMarks },
    { label: "Open notes view", click: () => shell.openExternal(ENGINE) },
    { type: "separator" },
    { label: "Speak hints", type: "checkbox", checked: speak, click: (i) => { speak = i.checked; } },
    { type: "separator" },
    { label: "Quit GUIDEAi", click: () => { app.isQuitting = true; app.quit(); } },
  ]));
  tray.on("click", captureAndCheck);
}

ipcMain.handle("capture", async () => captureScreen());
ipcMain.handle("speak-enabled", () => speak);
ipcMain.on("interactive", (_e, on) => {
  if (!layer) return;
  layer.setIgnoreMouseEvents(!on, { forward: true });
  if (on) layer.focus();
});
ipcMain.on("open-notes", () => shell.openExternal(ENGINE));

app.whenReady().then(async () => {
  const ok = await ensureEngine();
  if (!ok) console.error(`GUIDEAi engine not reachable at ${ENGINE}. Start it with: python -m gecko.playground_prototype`);
  createLayer();
  buildTray();
  globalShortcut.register(CAPTURE_KEY, captureAndCheck);
  globalShortcut.register(CLEAR_KEY, clearMarks);
  if (process.env.GUIDEAI_SELFTEST) require("./selftest")(app, layer, captureAndCheck);
});

app.on("window-all-closed", (e) => e.preventDefault()); // lives in the tray
app.on("will-quit", () => {
  globalShortcut.unregisterAll();
  if (engineProc) engineProc.kill();
});

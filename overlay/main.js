// GUIDEAi overlay: a small buddy that floats over your work.
//
//  Ctrl/Cmd + Shift + Space   capture the screen, read the working, check it
//  Ctrl/Cmd + Shift + G       show or hide the buddy panel
//  Tray icon                  same actions, plus "Speak hints" and Quit
//
// The overlay loads the same web app as the browser (in its compact
// "overlay" layout) from the GUIDEAi engine. If the engine isn't running,
// it starts it from ../backend.
const { app, BrowserWindow, Tray, Menu, globalShortcut, ipcMain, desktopCapturer, screen, nativeImage } = require("electron");
const path = require("path");
const http = require("http");
const { spawn } = require("child_process");

const ENGINE = process.env.GUIDEAI_URL || "http://localhost:8787";
const CAPTURE_KEY = "CommandOrControl+Shift+Space";
const TOGGLE_KEY = "CommandOrControl+Shift+G";

let buddy = null;
let pointer = null;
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
  const backend = path.resolve(__dirname, "..", "backend");
  const py = process.env.GUIDEAI_PYTHON || (process.platform === "win32" ? "python" : "python3");
  engineProc = spawn(py, ["-m", "uvicorn", "guideai.server:app", "--port", "8787"], { cwd: backend, stdio: "inherit" });
  engineProc.on("error", (e) => console.error("Could not start the engine:", e.message));
  for (let i = 0; i < 40; i++) {
    await new Promise((r) => setTimeout(r, 250));
    if (await ping(ENGINE)) return true;
  }
  return false;
}

function trayIcon() {
  // a 16x16 muted-blue dot, drawn in code so the app needs no image files
  const size = 16, buf = Buffer.alloc(size * size * 4);
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    const d = Math.hypot(x - 7.5, y - 7.5), i = (y * size + x) * 4;
    const a = Math.max(0, Math.min(1, 6.5 - d));
    buf[i] = 0xB6; buf[i + 1] = 0x6F; buf[i + 2] = 0x3D; buf[i + 3] = Math.round(a * 255); // BGRA
  }
  return nativeImage.createFromBitmap(buf, { width: size, height: size });
}

function createBuddy() {
  const area = screen.getPrimaryDisplay().workArea;
  const w = 400, h = 620;
  buddy = new BrowserWindow({
    width: w, height: h, x: area.x + area.width - w - 24, y: area.y + area.height - h - 24,
    frame: false, transparent: true, resizable: true, alwaysOnTop: true, skipTaskbar: true, show: false,
    webPreferences: { preload: path.join(__dirname, "preload.js"), contextIsolation: true, nodeIntegration: false },
  });
  buddy.setAlwaysOnTop(true, "floating");
  buddy.setVisibleOnAllWorkspaces(true, { visibleOnFullScreen: true });
  buddy.loadURL(`${ENGINE}/?mode=overlay`);
  buddy.on("close", (e) => { if (!app.isQuitting) { e.preventDefault(); buddy.hide(); } });
}

function createPointer() {
  const d = screen.getPrimaryDisplay();
  pointer = new BrowserWindow({
    ...d.bounds, frame: false, transparent: true, alwaysOnTop: true, skipTaskbar: true, focusable: false,
    show: false, hasShadow: false, resizable: false,
    webPreferences: { preload: path.join(__dirname, "pointer-preload.js"), contextIsolation: true, nodeIntegration: false },
  });
  pointer.setIgnoreMouseEvents(true); // clicks go straight through to your notes
  pointer.setAlwaysOnTop(true, "screen-saver");
  pointer.loadFile(path.join(__dirname, "pointer.html"));
}

async function captureScreen() {
  const d = screen.getPrimaryDisplay();
  const wasVisible = buddy && buddy.isVisible();
  if (wasVisible) buddy.hide(); // don't capture the buddy itself
  await new Promise((r) => setTimeout(r, 180));
  const sources = await desktopCapturer.getSources({
    types: ["screen"],
    thumbnailSize: { width: Math.round(d.size.width * d.scaleFactor), height: Math.round(d.size.height * d.scaleFactor) },
  });
  if (buddy) buddy.showInactive();
  const src = sources.find((s) => s.display_id === String(d.id)) || sources[0];
  if (!src) throw new Error("No screen to capture. On macOS, allow Screen Recording for this app.");
  return src.thumbnail.toPNG();
}

async function captureAndCheck() {
  try {
    const png = await captureScreen();
    buddy.showInactive();
    buddy.webContents.send("captured", png);
  } catch (e) {
    console.error(e);
  }
}

function toggleBuddy() {
  if (buddy.isVisible()) buddy.hide(); else buddy.showInactive();
}

function buildTray() {
  tray = new Tray(trayIcon());
  tray.setToolTip("GUIDEAi");
  const menu = () => Menu.buildFromTemplate([
    { label: "Check my screen  (Ctrl/Cmd+Shift+Space)", click: captureAndCheck },
    { label: "Show / hide buddy  (Ctrl/Cmd+Shift+G)", click: toggleBuddy },
    { type: "separator" },
    { label: "Speak hints", type: "checkbox", checked: speak, click: (i) => { speak = i.checked; } },
    { type: "separator" },
    { label: "Quit GUIDEAi", click: () => { app.isQuitting = true; app.quit(); } },
  ]);
  tray.setContextMenu(menu());
  tray.on("click", toggleBuddy);
}

ipcMain.handle("capture", async () => captureScreen());
ipcMain.handle("speak-enabled", () => speak);
ipcMain.on("point", (_e, box) => {
  if (!pointer || !Array.isArray(box)) return;
  pointer.showInactive();
  pointer.webContents.send("point", box);
  setTimeout(() => pointer && pointer.hide(), 6000);
});

app.whenReady().then(async () => {
  const ok = await ensureEngine();
  if (!ok) console.error(`GUIDEAi engine not reachable at ${ENGINE}. Start it with: cd backend && python -m uvicorn guideai.server:app --port 8787`);
  createBuddy();
  createPointer();
  buildTray();
  globalShortcut.register(CAPTURE_KEY, captureAndCheck);
  globalShortcut.register(TOGGLE_KEY, toggleBuddy);
  buddy.once("ready-to-show", () => buddy.showInactive());
  if (process.env.GUIDEAI_SELFTEST) require("./selftest")(app, buddy, pointer);
});

app.on("window-all-closed", (e) => e.preventDefault()); // lives in the tray
app.on("will-quit", () => {
  globalShortcut.unregisterAll();
  if (engineProc) engineProc.kill();
});

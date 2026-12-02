// The only bridge between the overlay page and the desktop. The page gets a few
// small functions; it never gets Node or file access.
const { contextBridge, ipcRenderer } = require("electron");

const toBlob = (bytes) => new Blob([bytes], { type: "image/png" });

contextBridge.exposeInMainWorld("guideai", {
  capture: async () => toBlob(await ipcRenderer.invoke("capture")),
  onCapture: (cb) => ipcRenderer.on("captured", (_e, bytes) => cb(toBlob(bytes))),
  onClear: (cb) => ipcRenderer.on("clear", () => cb()),
  setInteractive: (on) => ipcRenderer.send("interactive", !!on),
  openNotes: () => ipcRenderer.send("open-notes"),
  speak: async (text) => {
    if (!(await ipcRenderer.invoke("speak-enabled"))) return;
    try {
      speechSynthesis.cancel();
      speechSynthesis.speak(new SpeechSynthesisUtterance(text));
    } catch {}
  },
});

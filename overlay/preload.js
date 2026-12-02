// The only bridge between the web page and the desktop. The page gets four
// small functions; it never gets Node or file access.
const { contextBridge, ipcRenderer } = require("electron");

const toBlob = (bytes) => new Blob([bytes], { type: "image/png" });

contextBridge.exposeInMainWorld("guideai", {
  capture: async () => toBlob(await ipcRenderer.invoke("capture")),
  onCapture: (cb) => ipcRenderer.on("captured", (_e, bytes) => cb(toBlob(bytes))),
  point: (box) => ipcRenderer.send("point", box),
  speak: async (text) => {
    if (!(await ipcRenderer.invoke("speak-enabled"))) return;
    try {
      speechSynthesis.cancel();
      speechSynthesis.speak(new SpeechSynthesisUtterance(text));
    } catch {}
  },
});

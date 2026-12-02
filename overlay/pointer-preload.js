const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("pointerApi", {
  onPoint: (cb) => ipcRenderer.on("point", (_e, box) => cb(box)),
});

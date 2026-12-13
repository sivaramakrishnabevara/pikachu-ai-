import { contextBridge, ipcRenderer } from 'electron';

contextBridge.exposeInMainWorld('pikachuDesktop', {
  getAppInfo: () => ipcRenderer.invoke('app:info'),
  minimizeToTray: () => ipcRenderer.invoke('window:minimize-to-tray'),
  toggleStartup: (enabled: boolean) => ipcRenderer.invoke('startup:toggle', enabled),
});

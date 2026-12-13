import { app, BrowserWindow, ipcMain, Menu, Tray, nativeImage } from 'electron';
import { spawn, ChildProcess } from 'child_process';
import * as path from 'path';

let mainWindow: BrowserWindow | null = null;
let tray: Tray | null = null;
let backendProcess: ChildProcess | null = null;
let isQuitting = false;

// Prevent duplicate instances
const gotLock = app.requestSingleInstanceLock();
if (!gotLock) {
  app.quit();
} else {
  app.on('second-instance', () => {
    if (mainWindow) {
      if (mainWindow.isMinimized()) mainWindow.restore();
      mainWindow.show();
      mainWindow.focus();
    }
  });
}

function startBackend(): void {
  const rootDir = path.resolve(__dirname, '..', '..');
  const pythonExe = path.join(rootDir, 'backend', '.venv', 'Scripts', 'python.exe');
  const backendDir = path.join(rootDir, 'backend');

  backendProcess = spawn(
    pythonExe,
    ['-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', '8765'],
    { cwd: backendDir, windowsHide: true }
  );

  backendProcess.on('error', (err) => {
    console.error('Failed to start FastAPI backend:', err.message);
  });
}

function createWindow(): void {
  mainWindow = new BrowserWindow({
    width: 1380,
    height: 880,
    minWidth: 1100,
    minHeight: 720,
    backgroundColor: '#070B18',
    title: 'PIKACHU AI — Autonomous Social Media Content Studio',
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
    },
  });

  const devUrl = process.env.VITE_DEV_SERVER_URL;
  if (devUrl) {
    mainWindow.loadURL(devUrl);
  } else {
    const indexPath = path.resolve(__dirname, '..', '..', 'frontend', 'dist', 'index.html');
    mainWindow.loadFile(indexPath);
  }

  mainWindow.on('close', (e) => {
    if (!isQuitting) {
      e.preventDefault();
      mainWindow?.hide();
    }
  });
}

function createTray(): void {
  const icon = nativeImage.createEmpty();
  tray = new Tray(icon);
  tray.setToolTip('PIKACHU AI — Kids Content Studio');

  const menu = Menu.buildFromTemplate([
    { label: 'Restore PIKACHU AI', click: () => mainWindow?.show() },
    { label: 'Next Slot: 7:00 AM IST', enabled: false },
    { type: 'separator' },
    {
      label: 'Pause Automation',
      click: async () => {
        await fetch('http://127.0.0.1:8765/api/automation/pause', { method: 'POST' }).catch(() => {});
      },
    },
    {
      label: 'Resume Automation',
      click: async () => {
        await fetch('http://127.0.0.1:8765/api/automation/start', { method: 'POST' }).catch(() => {});
      },
    },
    { type: 'separator' },
    {
      label: 'Exit PIKACHU AI',
      click: () => {
        isQuitting = true;
        app.quit();
      },
    },
  ]);

  tray.setContextMenu(menu);
  tray.on('double-click', () => mainWindow?.show());
}

ipcMain.handle('app:info', () => ({
  name: 'PIKACHU AI',
  version: app.getVersion(),
  platform: process.platform,
}));

ipcMain.handle('window:minimize-to-tray', () => {
  mainWindow?.hide();
});

ipcMain.handle('startup:toggle', (_event, enabled: boolean) => {
  app.setLoginItemSettings({ openAtLogin: enabled });
  return { openAtLogin: enabled };
});

app.whenReady().then(() => {
  startBackend();
  createWindow();
  createTray();
});

app.on('before-quit', () => {
  isQuitting = true;
  if (backendProcess && !backendProcess.killed) {
    backendProcess.kill();
  }
});

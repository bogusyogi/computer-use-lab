// A small Electron window of our own. Each button writes what it did to the state file; that file is the check.
// --build=2 is the changed version: controls moved, one renamed, one added.
const { app, BrowserWindow, ipcMain } = require('electron'), fs = require('fs'), path = require('path');
const arg = n => (process.argv.find(a => a.startsWith(`--${n}=`)) || '').split('=').slice(1).join('=');
if (process.argv.includes('--expose')) app.commandLine.appendSwitch('force-renderer-accessibility');
app.whenReady().then(() => {
  const w = new BrowserWindow({ width: 900, height: 600, show: false, title: 'Fixture', webPreferences: { nodeIntegration: true, contextIsolation: false } });
  w.loadFile(path.join(__dirname, 'page.html'), { query: { build: arg('build') || '1' } });
  w.once('ready-to-show', () => w.showInactive());
  ipcMain.on('effect', (e, x) => { const f = arg('state'); const s = JSON.parse(fs.readFileSync(f)); s.effects.push(x); fs.writeFileSync(f, JSON.stringify(s)); });
});
app.on('window-all-closed', () => app.quit());

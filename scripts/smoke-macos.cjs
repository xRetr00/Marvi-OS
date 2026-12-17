// Run with Electron after the desktop build. Each run gets a fresh profile.
const { app, BrowserWindow } = require('electron')
const assert = require('node:assert/strict')
const { existsSync, mkdtempSync, rmSync } = require('node:fs')
const { tmpdir } = require('node:os')
const { join } = require('node:path')
const { setTimeout: delay } = require('node:timers/promises')

assert.equal(process.platform, 'darwin')
const home = mkdtempSync(join(tmpdir(), 'marvi-smoke-'))
process.env.MARVI_HOME = home
process.env.MARVI_LOG_DIR = join(home, 'logs')
delete process.env.ELECTRON_RENDERER_URL
app.setPath('userData', home)
app.on('quit', () => rmSync(home, { recursive: true, force: true }))
setTimeout(() => app.exit(1), 25000)
require('../apps/desktop/out/main/index.js')

async function check() {
  await app.whenReady()
  for (const surface of ['main', 'island']) {
    let win
    for (let attempt = 0; attempt < 100; attempt++) {
      win = BrowserWindow.getAllWindows().find((w) =>
        w.webContents.getURL().endsWith('surface=' + surface)
      )
      if (
        win?.isVisible() &&
        (await win.webContents.executeJavaScript('!!document.querySelector("#root > *")'))
      )
        break
      win = null
      await delay(100)
    }
    assert.ok(win, surface + ' did not render')
    const runtime = await win.webContents.executeJavaScript('window.marvi.getRuntime()')
    assert.equal(runtime.state, 'offline')
    if (surface === 'main') {
      const pet = await win.webContents.executeJavaScript('window.marvi.getPetPreferences()')
      assert.equal(pet.enabled, false)
      const browser = await win.webContents.executeJavaScript('window.marvi.getBrowser()')
      assert.equal(browser.available, false)
      win.close()
      await delay(100)
      assert.equal(win.isVisible(), false)
      app.emit('activate')
      assert.equal(win.isVisible(), true)
    }
    console.log(surface, win.getBounds(), runtime.state)
  }
  assert.equal(existsSync(join(home, 'state', 'local-token')), false)
  app.quit()
}
check().catch((error) => {
  console.error(error)
  app.exit(1)
})

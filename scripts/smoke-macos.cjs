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
setTimeout(() => app.exit(1), 90000)
require('../apps/desktop/out/main/index.js')

async function check() {
  await app.whenReady()
  for (const surface of ['main', 'island']) {
    let win
    for (let attempt = 0; attempt < 240; attempt++) {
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
    assert.equal(runtime.components.gateway.state, 'ready')
    assert.equal(runtime.components.voice.state, 'offline')
    if (surface === 'main') {
      const pet = await win.webContents.executeJavaScript('window.marvi.getPetPreferences()')
      assert.equal(pet.enabled, false)
      const browser = await win.webContents.executeJavaScript('window.marvi.getBrowser()')
      assert.equal(browser.available, false)
      const thread = await win.webContents.executeJavaScript(
        "window.marvi.createChatThread('Mac test')"
      )
      assert.ok(thread?.id)
      if (process.env.MARVI_TEST_LOCAL_CHAT === '1') {
        const connection = await win.webContents.executeJavaScript(
          "window.marvi.connectLocal('llamacpp')"
        )
        assert.equal(connection?.connected, true)
        const result = await win.webContents.executeJavaScript(`(async () => {
          const wait = () => new Promise(r => setTimeout(r, 100))
          const events = []
          const off = window.marvi.onChatDelta(event => events.push(event))
          const nav = () => Array.from(document.querySelectorAll('.nav-item')).find(el => el.querySelector('.nav-label')?.textContent === 'Chat')
          for (let i = 0; !nav() && i < 50; i++) await wait()
          nav().click()
          const composer = () => document.querySelector('textarea[name=input]')
          for (let i = 0; (!composer() || document.querySelector('.chat-unavailable')) && i < 80; i++) await wait()
          const input = composer()
          input.focus()
          Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set.call(input, 'What is the capital of France?')
          input.dispatchEvent(new Event('input', {bubbles:true}))
          await wait()
          input.dispatchEvent(new KeyboardEvent('keydown', {key:'Enter', code:'Enter', bubbles:true, cancelable:true}))
          for (let i = 0; !events.some(e => e.done) && i < 400; i++) await wait()
          off()
          await wait()
          const page = await window.marvi.getChat()
          return {events, messages: page.messages, visible: document.querySelector('.chat-page').innerText}
        })()`)
        const done = result.events.find((event) => event.done)
        assert.ok(done?.reply, JSON.stringify(done))
        assert.equal(done.reply, result.events.map((event) => event.delta || '').join(''))
        assert.equal(result.messages.at(-1).content, done.reply)
        assert.ok(result.visible.includes(done.reply))
        console.log('Chat:', done.provider, done.model, done.reply.slice(0, 160))
      }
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

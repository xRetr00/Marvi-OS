// Run with Electron after the desktop build. Each run gets a fresh profile.
const { execFileSync } = require('node:child_process')
const { app, BrowserWindow, Tray, powerMonitor } = require('electron')
const assert = require('node:assert/strict')
const { existsSync, mkdtempSync, readFileSync, rmSync } = require('node:fs')
const { tmpdir } = require('node:os')
const { join } = require('node:path')
const { setTimeout: delay } = require('node:timers/promises')

assert.equal(process.platform, 'darwin')
const home = mkdtempSync(join(tmpdir(), 'marvi-smoke-'))
process.env.MARVI_HOME = home
process.env.MARVI_LOG_DIR = join(home, 'logs')
delete process.env.ELECTRON_RENDERER_URL
const voice = process.env.MARVI_TEST_VOICE === '1'
const ui = process.env.MARVI_TEST_MAC_UI === '1'
if (ui) {
  app.commandLine.appendSwitch('use-fake-device-for-media-stream')
  app.commandLine.appendSwitch('use-fake-ui-for-media-stream')
}
const background = process.env.MARVI_TEST_BACKGROUND === '1'
let trayMenu
if (background) {
  const original = Tray.prototype.setContextMenu
  Tray.prototype.setContextMenu = function(menu) {
    trayMenu = menu
    return original.call(this, menu)
  }
  const wav = join(home, 'background.wav')
  execFileSync('/usr/bin/say', [
    '-v', 'Samantha', '-r', '155', '-o', wav, '--data-format=LEI16@16000',
    'Hey Marvi, tell me the capital of France.'
  ])
  process.env.MARVI_TEST_BACKGROUND_WAV = wav
  app.commandLine.appendSwitch('use-fake-device-for-media-stream')
}
if (voice) {
  const fixture = join(home, 'question.wav')
  execFileSync('/usr/bin/say', [
    '-v',
    'Samantha',
    '-r',
    '155',
    '-o',
    fixture,
    '--data-format=LEI16@16000',
    'What is the capital of France?'
  ])
  for (const [file, phrase] of [
    ['wake', 'Hey Marvi'],
    ['off', 'Stop listening'],
    ['combined', 'Hey Marvi, what is the capital of France?']
  ]) {
    execFileSync('/usr/bin/say', [
      '-v', 'Samantha', '-r', '155', '-o', join(home, file + '.wav'),
      '--data-format=LEI16@16000', phrase
    ])
  }
  app.commandLine.appendSwitch('use-fake-device-for-media-stream')
  app.commandLine.appendSwitch('use-fake-ui-for-media-stream')
}
app.setPath('userData', home)
app.on('quit', () => rmSync(home, { recursive: true, force: true }))
setTimeout(() => app.exit(1), 150000)
require('../apps/desktop/out/main/index.js')

async function checkBackground(win) {
  const island = BrowserWindow.getAllWindows().find(w => w.webContents.getURL().endsWith('surface=island'))
  assert.ok(island)
  const state = () => win.webContents.executeJavaScript('window.marvi.backgroundVoice()')
  const menu = label => trayMenu.items.find(item => item.visible && item.label === label)
  async function until(description, predicate) {
    for (let i = 0; i < 350; i++) {
      if (await predicate()) return
      const current = await state()
      if (current.error) throw new Error(current.error)
      await delay(100)
    }
    throw new Error(description + ' timed out: ' + JSON.stringify(await state()))
  }
  const standby = () => until('wake standby', async () => (await state()).phase === 'standby')
  const off = () => until('mic off', async () => (await state()).phase === 'off')
  const islandText = () => island.webContents.executeJavaScript("document.querySelector('.mic-island')?.innerText || ''")
  await win.webContents.executeJavaScript(`Array.from(document.querySelectorAll('.nav-item')).find(el => el.querySelector('.nav-label')?.textContent === 'Voice').click()`)
  await until('Voice', () => win.webContents.executeJavaScript("!!document.querySelector('.mac-actions')"))
  await win.webContents.executeJavaScript(`Array.from(document.querySelectorAll('.mac-actions button')).find(b => b.innerText === 'Background').click()`)
  await standby()
  win.close()
  await until('Island standby', async () => (await islandText()).includes('Hey Marvi'))
  assert.ok(menu('Stop Microphone'))
  await until('speaking', async () => (await islandText()).includes('Speaking'))
  assert.ok(menu('Interrupt Reply'))
  assert.equal(win.isVisible(), false)
  await until('follow-up', async () => (await state()).phase === 'listening')
  const history = await win.webContents.executeJavaScript('window.marvi.getChat()')
  assert.match(history.messages.at(-1).content, /paris/i)
  await island.webContents.executeJavaScript("document.querySelector('.mic-island [aria-label=\"Stop microphone\"]').click()")
  await off()
  await until('collapsed Island', async () => !(await islandText()))
  menu('Start Background Listening').click()
  await standby()
  menu('Stop Microphone').click()
  await off()
  for (const [stop, resume] of [['lock-screen','unlock-screen'],['suspend','resume'],['user-did-resign-active','user-did-become-active']]) {
    menu('Start Background Listening').click()
    await standby()
    powerMonitor.emit(stop)
    await off()
    powerMonitor.emit(resume)
    await delay(300)
    assert.equal((await state()).phase, 'off')
  }
  app.emit('activate')
  console.log('Native background voice: hidden Chat reply, Island, menu, lock, sleep and session switch passed')
}

async function checkUI(win) {
  const run = code => win.webContents.executeJavaScript(code)
  const waitFor = async selector => {
    for (let i = 0; i < 100; i++) {
      if (await run('!!document.querySelector(' + JSON.stringify(selector) + ')')) return
      await delay(100)
    }
    throw new Error('Missing ' + selector)
  }
  const capture = async name => {
    if (!process.env.MARVI_SCREENSHOTS) return
    await delay(650)
    const path = join(process.env.MARVI_SCREENSHOTS, 'ui' + name + '.png')
    require('node:fs').writeFileSync(path, (await win.webContents.capturePage()).toPNG())
  }
  await waitFor('.mx-setup')
  assert.deepEqual(await run('[...document.querySelectorAll(".mx-nav .nav-label")].map(el => el.textContent)'), ['Voice','Chat','Providers','Setup'])
  const info = await run('window.marvi.macDiagnostics()')
  assert.equal(await run("document.querySelector('[data-permission]').dataset.permission"), info.permission)
  assert.ok(info.voices.length)
  assert.equal(info.preferences.onboarded, false)
  await capture('Setup')
  const input = await run(`document.querySelector('select[aria-label="Microphone"]').options[1]?.value`)
  if (info.permission === 'granted') assert.ok(input)
  for (const [label, value, field] of [
    ['Microphone', input, 'input'],
    ['Speaking voice', info.voices.find(v => v.name === 'Samantha')?.name || info.voices[0].name, 'voice'],
    ['Background input', info.inputs[0]?.uid, 'backgroundInput']
  ]) {
    if (!value) continue
    for (const choice of [value, '']) {
      await run(`{
        const el = document.querySelector('select[aria-label="${label}"]')
        el.value = ${JSON.stringify(choice)}
        el.dispatchEvent(new Event('change', { bubbles: true }))
      }`)
      assert.equal((await run('window.marvi.macDiagnostics()')).preferences[field], choice)
      if (field === 'voice' && choice) {
        const audio = await run("window.marvi.renderMacSpeech('Hello Marvi').then(buffer => buffer.byteLength)")
        assert.ok(audio > 44)
      }
      if (field === 'input' && choice && info.permission === 'granted') {
        await run("document.querySelector('.mx-test button').click()")
        for (let i = 0; i < 100; i++) {
          if (await run("document.querySelector('.mx-test').innerText.includes('Signal detected')")) break
          await delay(100)
        }
        assert.match(await run("document.querySelector('.mx-test').innerText"), /Signal detected/)
        assert.equal(await run("!!document.querySelector('.mx-setup [role=alert]')"), false)
        // A pinned track may stay open when the device disappears from the input list.
        await run("document.querySelector('.mx-test button').click()")
        await waitFor('.mx-test[data-active="true"]')
        try {
          await run(`{
            const media = navigator.mediaDevices
            media.enumerateDevices = async () => []
            media.dispatchEvent(new Event('devicechange'))
          }`)
          await waitFor('.mx-test[data-active="false"]')
          assert.match(await run("document.querySelector('.mx-setup [role=alert]')?.innerText"), /Microphone stopped/)
        } finally {
          await run(`{
            const media = navigator.mediaDevices
            delete media.enumerateDevices
            media.dispatchEvent(new Event('devicechange'))
          }`)
          await waitFor('select[aria-label="Microphone"] option:nth-child(2)')
        }
        assert.equal((await run('window.marvi.getChat()')).messages.length, 0)
      }
    }
  }
  // Simulate a TCC change only in this isolated fake-device Electron process.
  if (info.permission === 'granted') {
    const { systemPreferences } = require('electron')
    const original = systemPreferences.getMediaAccessStatus
    try {
      await run("document.querySelector('.mx-test button').click()")
      await waitFor('.mx-test[data-active="true"]')
      systemPreferences.getMediaAccessStatus = type => type === 'microphone' ? 'denied' : original.call(systemPreferences, type)
      await waitFor('[data-permission="denied"]')
      await waitFor('.mx-test[data-active="false"]')
      assert.equal((await run('window.marvi.getChat()')).messages.length, 0)
    } finally {
      systemPreferences.getMediaAccessStatus = original
      await run("window.dispatchEvent(new Event('focus'))")
    }
    await waitFor('[data-permission="granted"]')
  }
  for (const [i, name] of ['Voice','Chat','Providers'].entries()) {
    await run(`window.dispatchEvent(new KeyboardEvent("keydown", {metaKey:true, key:"${i+1}"}))`)
    await waitFor('.mx-' + name.toLowerCase() + '-page')
    await capture(name)
  }
  assert.equal((await run('window.marvi.macDiagnostics()')).preferences.onboarded, true)
  win.setSize(920,620)
  await run("document.querySelector('.mx-nav').click()")
  await waitFor('.mac-actions')
  assert.ok(await run(`[...document.querySelectorAll('.mac-actions button')].every(el =>
    el.getBoundingClientRect().bottom <= innerHeight && el.getBoundingClientRect().right <= innerWidth)`))
  await capture('Small')
  console.log('Mac setup, navigation and audio preferences passed', info.inputs.length, info.voices.length)
}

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
    assert.equal(runtime.components.mac_voice.state, 'ready')
    if (surface === 'main') {
      const pet = await win.webContents.executeJavaScript('window.marvi.getPetPreferences()')
      assert.equal(pet.enabled, false)
      const browser = await win.webContents.executeJavaScript('window.marvi.getBrowser()')
      assert.equal(browser.available, false)
      const thread = await win.webContents.executeJavaScript(
        "window.marvi.createChatThread('Mac test')"
      )
      assert.ok(thread?.id)
      if (ui) {
        await checkUI(win)
      } else if (background) {
        await checkBackground(win)
      } else if (voice) {
        // The fixture uses synthetic tracks only. Prevent another foreground
        // window from ending the test via macOS occlusion halfway through.
        win.webContents.setBackgroundThrottling(false)
        const result = await win.webContents.executeJavaScript(`(async () => {
          const wait = ms => new Promise(r => setTimeout(r,ms))
          let stage = 0
          const until = async fn => {
            stage++
            for (let i = 0; i < 400; i++) {
              if (fn()) return
              const error = document.querySelector('.mac-voice [role=alert]')
              if (error) throw new Error(error.innerText)
              await wait(100)
            }
            throw new Error('Timeout at step ' + stage + ': ' + fn.toString() + ' ' + document.querySelector('.mac-signal')?.textContent)
          }
          const button = text => Array.from(document.querySelectorAll('.mac-actions button')).find(el => el.textContent.trim() === text)
          const nav = () => Array.from(document.querySelectorAll('.nav-item')).find(el => el.querySelector('.nav-label')?.textContent === 'Voice')
          await until(nav)
          nav().click()
          await until(() => button('Start speaking'))
          const media = navigator.mediaDevices
          const get = media.getUserMedia.bind(media)
          const context = new AudioContext()
          const wav = Uint8Array.from(atob('${readFileSync(join(home, 'question.wav')).toString('base64')}'), c => c.charCodeAt(0))
          const question = await context.decodeAudioData(wav.buffer)
          const clips = {}
          for (const [key, data] of Object.entries(${JSON.stringify(Object.fromEntries(
            ['wake', 'off', 'combined'].map(name => [name, readFileSync(join(home, name + '.wav')).toString('base64')])
          ))})) {
            clips[key] = await context.decodeAudioData(Uint8Array.from(atob(data), c => c.charCodeAt(0)).buffer)
          }
          let tracks = []
          let sink
          let manual = true
          let reflections = 0
          // Feed a delayed, attenuated copy of the actual reply into the mic
          // input of the same worklet. The reply still goes to the speakers.
          const connect = AudioBufferSourceNode.prototype.connect
          AudioBufferSourceNode.prototype.connect = function(target, ...args) {
            if (target instanceof AudioWorkletNode && args[1] === 1) {
              reflections++
              const delay = this.context.createDelay()
              delay.delayTime.value = 0.08
              const gain = this.context.createGain()
              gain.gain.value = 0.4
              connect.call(this, delay)
              delay.connect(gain)
              gain.connect(target, 0, 0)
            }
            return connect.call(this, target, ...args)
          }
          const feed = buffer => {
            const source = context.createBufferSource()
            source.buffer = buffer
            source.connect(sink)
            source.start(context.currentTime + 0.1)
          }
          media.getUserMedia = async options => {
            const stream = await get(options)
            stream.getTracks().forEach(t => t.stop())
            // The macOS Chromium audio sandbox cannot open arbitrary fixture files.
            // Feed the decoded question into a live MediaStream without loudspeaker output.
            await context.resume()
            sink = context.createMediaStreamDestination()
            if (manual) feed(question)
            tracks = sink.stream.getAudioTracks()
            return sink.stream
          }
          button('Start speaking').click()
          await until(() => button('Finish and send'))
          await wait(3000)
          button('Finish and send').click()
          await until(() => button('Stop speaking'))
          const released = tracks.length === 1 && tracks[0].readyState === 'ended'
          await until(() => button('Start speaking'))
          const transcript = document.querySelector('.mac-transcript').innerText
          button('Start speaking').click()
          await until(() => button('Discard'))
          button('Discard').click()
          await until(() => button('Start speaking'))
          const discarded = tracks[0].readyState === 'ended'
          manual = false
          const signal = text => document.querySelector('.mac-signal')?.textContent.includes(text)
          const history = async () => (await window.marvi.getChat()).messages.length
          const before = await history()
          button('Hands-free').click()
          await until(() => signal('Hey Marvi'))
          feed(question)
          await until(() => signal('Listening…'))
          await until(() => signal('Hey Marvi'))
          const ignored = (await history()) === before
          feed(clips.wake)
          await until(() => signal('Listening for a question'))
          feed(question)
          await until(() => button('Stop speaking'))
          await until(() => reflections > 0)
          const start = performance.now()
          feed(question)
          await until(() => signal('Listening…') && !button('Stop speaking'))
          const interruptedMs = Math.round(performance.now() - start)
          await until(() => button('Stop speaking'))
          await until(() => signal('Listening for a question'))
          await wait(1800)
          const turns = (await history()) - before
          await until(() => signal('Hey Marvi'))
          feed(clips.combined)
          await until(() => button('Stop speaking'))
          feed(clips.off)
          await until(() => button('Hands-free'))
          const closed = tracks[0].readyState === 'ended'
          button('Hands-free').click()
          await until(() => signal('Hey Marvi'))
          const former = tracks[0]
          former.stop() // No ended event. Exercise the stalled-track watchdog.
          await until(() => tracks[0] !== former && signal('Hey Marvi'))
          const recovered = tracks[0].readyState === 'live'
          button('End hands-free').click()
          await until(() => button('Hands-free'))
          const ended = tracks[0].readyState === 'ended'
          button('Hands-free').click()
          await until(() => signal('Hey Marvi'))
          const chat = Array.from(document.querySelectorAll('.nav-item')).find(el => el.querySelector('.nav-label')?.textContent === 'Chat')
          chat.click()
          await until(() => tracks[0].readyState === 'ended')
          await context.close()
          return {released, discarded, transcript, ignored, interruptedMs, turns, closed, ended, recovered, reflections}
        })()`)
        win.webContents.setBackgroundThrottling(true)
        console.log(result)
        assert.ok(result.ignored && result.closed && result.ended)
        assert.ok(result.recovered && result.reflections >= 2)
        assert.equal(result.turns, 4)
        assert.ok(result.interruptedMs < 1500)
        assert.ok(result.released && result.discarded)
        assert.match(result.transcript, /capital of france/i)
        assert.match(result.transcript, /paris/i)
      } else if (process.env.MARVI_TEST_LOCAL_CHAT === '1') {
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

import { spawn, type ChildProcessWithoutNullStreams } from 'node:child_process'
import { createInterface } from 'node:readline'
import { voiceCommand, repeatsPlayback } from '../shared/mac-wake'
import type { BackgroundPhase, BackgroundState } from '../shared/background-voice'

interface Options {
  helper: string
  fixture?: string
  settings?: () => { backgroundInput: string; voice: string }
  permission: () => Promise<boolean>
  request: (path: string, init: RequestInit) => Promise<Response>
  publish: (state: BackgroundState) => void
}

// One opt-in session per app. No window or renderer owns this microphone.
export class MacBackground {
  state: BackgroundState = { phase: 'off' }
  private child?: ChildProcessWithoutNullStreams
  private session = ''
  private epoch = 0
  private reply?: AbortController
  private wakeTimer?: NodeJS.Timeout
  private heartbeat?: NodeJS.Timeout
  private playback = ''
  private overlap = ''

  constructor(private options: Options) {}

  private update(phase: BackgroundPhase, error?: string): void {
    this.state = { phase, error }
    this.options.publish(this.state)
  }

  private async post(path: string, body: object, signal?: AbortSignal): Promise<Response> {
    const response = await this.options.request(path, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify(body),
      signal: signal ?? AbortSignal.timeout(30000)
    })
    if (!response.ok) throw new Error('Gateway unavailable')
    return response
  }

  private discard(id: string): void {
    if (id)
      void this.options
        .request('/chat/dictation/' + encodeURIComponent(id), {
          method: 'DELETE',
          signal: AbortSignal.timeout(5000)
        })
        .catch(() => {})
  }

  async start(): Promise<void> {
    if (this.state.phase !== 'off') return
    const epoch = ++this.epoch
    this.update('starting')
    try {
      const allowed = await this.options.permission()
      if (epoch !== this.epoch) return
      if (!allowed) return this.stop('Allow microphone access in System Settings.')
      const response = await this.post('/chat/dictation', { hands_free: true })
      const { id } = (await response.json()) as { id: string }
      if (epoch !== this.epoch) return this.discard(id)
      this.session = id
      const child = spawn(this.options.helper, this.options.fixture ? [this.options.fixture] : [], {
        env: { ...process.env, MARVI_INPUT_UID: this.options.settings?.().backgroundInput || '' }
      })
      this.child = child
      const fail = (): void => {
        if (this.epoch === epoch)
          this.stop('Background voice stopped. Check the audio device and restart.')
      }
      child.on('error', fail)
      child.on('exit', (code) => {
        if (this.epoch !== epoch) return
        if (code === 8) this.stop('Microphone permission lost. Check access in Setup.')
        else if (code === 9)
          this.stop(
            'Audio route changed. Check the background input in Setup and restart listening.'
          )
        else if (code === 11)
          this.stop('Background input unavailable. Choose a connected device in Setup.')
        else fail()
      })
      child.stdin.on('error', fail)
      child.stderr.resume()
      this.heartbeat = setTimeout(fail, 10000)
      let pending = 0
      let queue = Promise.resolve()
      createInterface({ input: child.stdout }).on('line', (line) => {
        if (epoch !== this.epoch) return
        if (line === 'ready') return this.update('standby')
        if (line === 'done') {
          if (this.state.phase === 'speaking') this.listen()
          return
        }
        if (!line.startsWith('audio ') || ++pending > 125) return fail()
        this.heartbeat?.refresh()
        queue = queue
          .then(async () => {
            if (epoch !== this.epoch) return
            const res = await this.post('/chat/dictation/' + id + '/audio', {
              pcm16: line.slice(6)
            })
            const result = (await res.json()) as { kind: string; text: string }
            pending--
            if (epoch === this.epoch) this.receive(result.kind, result.text)
          })
          .catch(fail)
      })
    } catch {
      if (this.epoch === epoch)
        this.stop('Background voice could not start. Check the Gateway and Mac voice setup.')
    }
  }

  private listen(): void {
    clearTimeout(this.wakeTimer)
    this.update('listening')
    this.wakeTimer = setTimeout(() => this.update('standby'), 15000)
  }

  private cancelReply(): void {
    this.reply?.abort()
    this.reply = undefined
    if (this.state.phase === 'speaking') {
      this.child?.stdin.write('stop\n')
      void this.post('/speech/stop', {}).catch(() => {})
    }
  }

  interrupt(): void {
    if (this.state.phase !== 'thinking' && this.state.phase !== 'speaking') return
    this.cancelReply()
    this.listen()
  }

  stop(error?: string): void {
    ++this.epoch
    clearTimeout(this.wakeTimer)
    clearTimeout(this.heartbeat)
    this.cancelReply()
    this.child?.kill()
    this.child = undefined
    this.discard(this.session)
    this.session = ''
    this.playback = this.overlap = ''
    this.update('off', error)
  }

  private receive(kind: string, text: string): void {
    // Standby audio is recognized locally. Only a leading wake phrase can
    // open a new Chat turn. Keep the window open through a long question.
    const awake = this.state.phase !== 'standby'
    if (kind === 'speech') {
      this.overlap = this.state.phase === 'speaking' ? this.playback : ''
      this.interrupt()
      clearTimeout(this.wakeTimer)
      return
    }
    if (kind !== 'utterance') return
    const command = voiceCommand(text, awake)
    if (command.kind === 'off') return this.stop()
    if (command.kind === 'standby') {
      clearTimeout(this.wakeTimer)
      return this.update('standby')
    }
    if (command.kind === 'send' && !repeatsPlayback(command.request, this.overlap)) {
      void this.answer(command.request)
    } else if (awake || command.kind === 'wake') this.listen()
  }

  private async answer(message: string): Promise<void> {
    const reply = new AbortController()
    this.reply = reply
    const signal = AbortSignal.any([reply.signal, AbortSignal.timeout(120000)])
    this.update('thinking')
    try {
      const history = await this.options.request('/chat', { signal })
      if (reply !== this.reply) return
      if (!history.ok) throw new Error('Chat unavailable')
      const page = (await history.json()) as {
        active_thread: string
        threads: Array<{
          id: string
          selected_provider?: string
          selected_model?: string
          selected_effort?: string
        }>
      }
      if (reply !== this.reply) return
      const thread = page.threads.find((item) => item.id === page.active_thread)
      const result = await this.post(
        '/chat/stream',
        {
          message,
          thread_id: page.active_thread,
          provider: thread?.selected_provider || undefined,
          model: thread?.selected_model || undefined,
          effort: thread?.selected_effort || undefined
        },
        signal
      )
      const frames = (await result.text()).split('\n').filter((line) => line.startsWith('data:'))
      if (reply !== this.reply) return
      const last = JSON.parse(frames.at(-1)?.slice(5) || '{}')
      if (!last.done || !last.reply || last.error) throw new Error('No answer')
      this.playback = String(last.reply).slice(0, 12000)
      this.update('speaking')
      const wav = await this.post(
        '/speech/render',
        { text: this.playback, voice: this.options.settings?.().voice },
        signal
      )
      const data = Buffer.from(await wav.arrayBuffer())
      if (reply === this.reply) this.child?.stdin.write(data.toString('base64') + '\n')
    } catch {
      if (reply === this.reply)
        this.stop('Could not play a reply. Check your Chat provider and audio output.')
    }
  }
}

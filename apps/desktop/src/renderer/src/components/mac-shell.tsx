import { useStore } from '@nanostores/react'
import { useCallback, useEffect, useRef, useState, type ReactNode } from 'react'
import {
  AudioLines,
  ArrowRight,
  ChevronDown,
  Cpu,
  ExternalLink,
  MessageCircle,
  Mic,
  Play,
  RefreshCw,
  SlidersHorizontal,
  Square,
  Volume2
} from 'lucide-react'
import type { MacDiagnostics, MacPreferences } from '../../../shared/mac-settings'
import { Chat } from '../chat/Chat'
import { useDictation } from '../chat/useDictation'
import { $runtimeState, applyRuntimeState } from '../store/voice-state'
import { MacVoice } from './mac-voice'
import { useBackgroundVoice } from './use-background-voice'
import './mac-shell.css'

const tabs = { Voice: AudioLines, Chat: MessageCircle, Providers: Cpu, Setup: SlidersHorizontal }
type Page = keyof typeof tabs
type AudioProps = {
  info: MacDiagnostics
  devices: MediaDeviceInfo[]
  save: (patch: Partial<MacPreferences>) => Promise<void>
  disabled: boolean
}

function AudioChoices({
  info,
  devices,
  save,
  disabled,
  native = false
}: AudioProps & { native?: boolean }): React.JSX.Element {
  const [playing, setPlaying] = useState(false)
  const [error, setError] = useState('')
  const { voice, input, backgroundInput } = info.preferences
  const selected = native ? backgroundInput : input
  const inputs = native
    ? info.inputs
    : devices.map((d, i) => ({ uid: d.deviceId, name: d.label || 'Microphone ' + (i + 1) }))
  const previewing = useRef(false)
  async function preview(): Promise<void> {
    if (playing) {
      await window.marvi.stopReadAloud()
      return
    }
    setError('')
    previewing.current = true
    setPlaying(true)
    try {
      await window.marvi.readAloud('Hi, I’m Marvi. This is how I sound on your Mac.')
    } catch {
      setError('Voice unavailable. Check installed voices and sound output.')
    } finally {
      previewing.current = false
      setPlaying(false)
    }
  }
  useEffect(
    () => () => {
      if (previewing.current) void window.marvi.stopReadAloud()
    },
    []
  )
  return (
    <>
      <div className="mx-choices">
        <label>
          <Mic size={17} />
          <span>
            {native ? 'Background input' : 'Microphone'}
            <select
              aria-label={native ? 'Background input' : 'Microphone'}
              value={selected}
              disabled={disabled}
              onChange={(e) =>
                void save(native ? { backgroundInput: e.target.value } : { input: e.target.value })
              }
            >
              <option value="">System default</option>
              {selected && !inputs.some((d) => d.uid === selected) && (
                <option value={selected}>Unavailable · choose another</option>
              )}
              {inputs.map((d) => (
                <option key={d.uid} value={d.uid}>
                  {d.name}
                </option>
              ))}
            </select>
          </span>
          <ChevronDown size={14} />
        </label>
        {!native && (
          <>
            <label>
              <Volume2 size={17} />
              <span>
                Speaking voice
                <select
                  aria-label="Speaking voice"
                  disabled={disabled || playing}
                  value={voice}
                  onChange={(e) => void save({ voice: e.target.value })}
                >
                  <option value="">System default</option>
                  {voice && !info.voices.some((v) => v.name === voice) && (
                    <option value={voice}>{voice} · unavailable</option>
                  )}
                  {info.voices.map((v) => (
                    <option key={v.name + v.locale} value={v.name}>
                      {v.name} · {v.locale.replace('_', '-')}
                    </option>
                  ))}
                </select>
              </span>
              <ChevronDown size={14} />
            </label>
            <button
              className="mx-icon"
              title={playing ? 'Stop preview' : 'Preview voice'}
              aria-label={playing ? 'Stop preview' : 'Preview voice'}
              disabled={disabled && !playing}
              onClick={() => void preview()}
            >
              {playing ? <Square size={15} /> : <Play size={16} />}
            </button>
          </>
        )}
      </div>
      {error && <small role="alert">{error}</small>}
    </>
  )
}

function Setup({
  audio,
  go,
  inspect,
  model
}: {
  audio: AudioProps
  go: (page: Page) => void
  inspect: (action?: 'ask' | 'privacy') => Promise<void>
  model: string
}): React.JSX.Element {
  const { info } = audio
  const runtime = useStore($runtimeState)
  const test = useDictation(() => {}, !audio.disabled)
  const cancel = test.cancel
  const [peak, setPeak] = useState<number | null>(null)
  useEffect(() => {
    if (test.active) setPeak((prev) => Math.max(prev ?? 0, test.level))
  }, [test.level, test.active])
  useEffect(() => {
    if (!test.active) return
    const timer = setTimeout(cancel, 5000)
    void inspect()
    return () => clearTimeout(timer)
  }, [test.active, cancel, inspect])
  const granted = info.permission === 'granted'
  const ready = runtime.components.mac_voice?.state === 'ready'
  const busy = test.active || test.starting
  return (
    <section className="mx-setup">
      <div className="mx-kicker">Marvi for Mac</div>
      <h1>{info.preferences.onboarded ? 'Audio & setup' : 'Welcome to Marvi'}</h1>
      <p>Choose a model, check your microphone and find a voice you like.</p>
      <div className="mx-card mx-steps">
        <div className="mx-row">
          <Cpu />
          <div>
            <strong>Chat model</strong>
            <p>
              {model || 'Connect a model to get replies. Cloud models receive the text you send.'}
            </p>
          </div>
          <button onClick={() => go('Providers')}>
            {model ? 'Manage' : 'Connect'} <ArrowRight size={14} />
          </button>
        </div>
        <div className="mx-row">
          <Mic />
          <div>
            <strong>Microphone access</strong>
            <p>
              {granted
                ? 'Allowed by macOS'
                : info.permission === 'not-determined'
                  ? 'Optional for Chat. Marvi listens only when you start it.'
                  : info.permission === 'restricted'
                    ? 'Restricted by your Mac administrator.'
                    : info.permission === 'denied'
                      ? 'Denied. Allow Marvi under Privacy & Security, then reopen the app.'
                      : 'Unable to verify access. Check System Settings.'}
            </p>
          </div>
          <button
            data-permission={info.permission}
            onClick={() => void inspect(info.permission === 'not-determined' ? 'ask' : 'privacy')}
          >
            {info.permission === 'not-determined' ? (
              'Allow microphone'
            ) : (
              <>
                System Settings <ExternalLink size={13} />
              </>
            )}
          </button>
        </div>
        <div className="mx-row">
          <AudioLines />
          <div>
            <strong>Local recognition</strong>
            <p>
              {ready
                ? 'Whisper Base · Metal acceleration'
                : runtime.components.mac_voice?.detail || 'Gateway offline. Restart Marvi.'}
              {!info.helper ? ' · Native helper unavailable' : ''}
            </p>
          </div>
          <button onClick={() => void inspect()}>
            <RefreshCw size={14} /> Recheck
          </button>
        </div>
      </div>
      <div className="mx-card mx-sound">
        <AudioChoices {...audio} disabled={busy || audio.disabled} />
        <div className="mx-test">
          <button
            disabled={!granted || !ready || test.starting || audio.disabled}
            onClick={() => {
              if (test.active) cancel()
              else {
                setPeak(null)
                void test.start()
              }
            }}
          >
            {test.active ? 'End test' : 'Test mic'}
          </button>
          <meter
            aria-label="Microphone level"
            min={0}
            max={1}
            value={test.active ? test.level : (peak ?? 0)}
          />
          <small role="status">
            {test.active
              ? 'Speak now · 5 seconds'
              : peak === null
                ? 'Level only · no message sent'
                : peak > 0.01
                  ? 'Signal detected'
                  : 'No signal · check your input'}
          </small>
        </div>
        {test.error && <p role="alert">{test.error}</p>}
        <AudioChoices {...audio} native disabled={busy || audio.disabled} />
        <small>
          Background uses a separate Core Audio input. Stop listening before changing it.
        </small>
      </div>
      <div className="mx-finish">
        <button onClick={() => go('Chat')}>Use text chat</button>
        <button className="mx-primary" onClick={() => go('Voice')}>
          {info.preferences.onboarded ? 'Open Voice' : 'Continue to Voice'} <ArrowRight size={16} />
        </button>
      </div>
    </section>
  )
}

export function MacShell({
  brand,
  providers
}: {
  brand: ReactNode
  providers: ReactNode
}): React.JSX.Element {
  const runtime = useStore($runtimeState)
  const background = useBackgroundVoice()
  const [view, setView] = useState<Page>()
  const [info, setInfo] = useState<MacDiagnostics>()
  const [devices, setDevices] = useState<MediaDeviceInfo[]>([])
  const [error, setError] = useState('')
  const [model, setModel] = useState('')
  const revision = useRef(0)
  const inspect = useCallback(async (action?: 'ask' | 'privacy') => {
    const turn = ++revision.current
    try {
      const [next, chat] = await Promise.all([
        window.marvi.macDiagnostics(action),
        window.marvi.getChat().catch(() => null)
      ])
      const list = await navigator.mediaDevices.enumerateDevices().catch(() => [])
      if (turn !== revision.current) return
      setInfo(next)
      setDevices(
        list.filter((d) => d.kind === 'audioinput' && d.deviceId && d.deviceId !== 'default')
      )
      const thread = chat?.threads.find((t) => t.id === chat.active_thread)
      setModel(
        chat?.available
          ? thread?.selected_model || chat.context?.model || 'Chat model configured'
          : ''
      )
      setError('')
    } catch {
      if (turn === revision.current)
        setError('Could not load Mac settings. Recheck the Gateway and try again.')
    }
  }, [])
  useEffect(() => {
    void window.marvi.getRuntime().then(applyRuntimeState)
    const off = window.marvi.onRuntime(applyRuntimeState)
    const refresh = (): void => {
      void inspect()
    }
    refresh()
    window.addEventListener('focus', refresh)
    navigator.mediaDevices?.addEventListener('devicechange', refresh)
    return () => {
      off()
      window.removeEventListener('focus', refresh)
      navigator.mediaDevices?.removeEventListener('devicechange', refresh)
    }
  }, [inspect])
  const save = async (patch: Partial<MacPreferences>): Promise<void> => {
    try {
      const preferences = await window.marvi.saveMacPreferences(patch)
      setInfo((previous) => previous && { ...previous, preferences })
      setError('')
    } catch {
      setError('Could not save this selection. Check connected devices and installed voices.')
    }
  }
  const page = view ?? (info?.preferences.onboarded ? 'Voice' : 'Setup')
  const go = (next: Page): void => {
    if (next !== 'Setup' && !info?.preferences.onboarded) void save({ onboarded: true })
    setView(next)
    void inspect()
  }
  useEffect(() => {
    const shortcut = (e: KeyboardEvent): void => {
      if (!e.metaKey || e.altKey || e.shiftKey) return
      const key = (
        { '1': 'Voice', '2': 'Chat', '3': 'Providers', ',': 'Setup' } as Record<string, Page>
      )[e.key]
      if (key) {
        e.preventDefault()
        go(key)
      }
    }
    window.addEventListener('keydown', shortcut)
    return () => window.removeEventListener('keydown', shortcut)
  })
  const service = runtime.components.mac_voice
  const connected = runtime.components.gateway?.state === 'ready'
  const audio = info && { info, devices, save, disabled: background.phase !== 'off' }
  return (
    <div className="mx-shell" data-solid={info?.reducedTransparency}>
      <aside className="mx-side mx-card">
        <div className="mx-brand">{brand} Marvi</div>
        <nav aria-label="Main navigation">
          {Object.entries(tabs).map(([title, Icon], index) => (
            <button
              key={title}
              className={'nav-item mx-nav' + (page === title ? ' active' : '')}
              aria-current={page === title ? 'page' : undefined}
              onClick={() => go(title as Page)}
            >
              <Icon size={18} />
              <span className="nav-label">{title}</span>
              <small>⌘{index === 3 ? ',' : index + 1}</small>
            </button>
          ))}
        </nav>
        <footer>
          {background.phase !== 'off' && (
            <button onClick={() => void window.marvi.backgroundVoice('stop')}>
              <Mic size={14} /> Stop microphone
            </button>
          )}
          <div>
            <i data-online={connected} />
            {connected ? 'Gateway online' : 'Gateway offline'}
          </div>
          <small>Marvi OS · macOS</small>
        </footer>
      </aside>
      <div className={'mx-main mx-' + page.toLowerCase() + '-page'} key={page}>
        {error && (
          <div className="mx-warning" role="alert">
            {error} <button onClick={() => void inspect()}>Retry</button>
          </div>
        )}
        {page === 'Chat' ? (
          <Chat onExit={() => go('Voice')} sidebarHidden={false} />
        ) : page === 'Providers' ? (
          providers
        ) : !audio ? (
          <div className="mx-loading">Checking your Mac…</div>
        ) : page === 'Setup' ? (
          <Setup audio={audio} go={go} inspect={inspect} model={model} />
        ) : (
          <MacVoice
            unavailable={
              service?.state === 'ready'
                ? ''
                : service?.detail || 'Voice is unavailable. Check Setup.'
            }
            equipment={(disabled) => (
              <AudioChoices {...audio} disabled={disabled || audio.disabled} />
            )}
            setup={() => go('Setup')}
            model={model}
          />
        )}
      </div>
    </div>
  )
}

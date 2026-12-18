import { useStore } from '@nanostores/react'
import { $runtimeState } from '../store/voice-state'
import { useCallback, useEffect, useRef, useState } from 'react'

import { macAudio } from './mac-audio'

interface HandsFree {
  reset: () => void
  event: (kind: string, text: string) => void
  closed: () => void
}

interface Capture {
  id: string
  context: AudioContext
  stream: MediaStream
  source: MediaStreamAudioSourceNode
  cleanup: () => void
  graph?: Awaited<ReturnType<typeof macAudio>>
}

export function useDictation(
  onText: (text: string) => void,
  enabled = true,
  mode: 'dictation' | 'meter' = 'dictation'
): {
  device: string
  play: (text: string) => Promise<void>
  silence: () => void
  level: number
  cancel: () => void
  transcribing: boolean
  active: boolean
  starting: boolean
  partial: string
  error: string
  start: (session?: HandsFree) => Promise<void>
  stop: () => Promise<void>
} {
  const bounded = Boolean(useStore($runtimeState).components.mac_voice)
  const [active, setActive] = useState(false)
  const [starting, setStarting] = useState(false)
  const [transcribing, setTranscribing] = useState(false)
  const [device, setDevice] = useState('')
  const [level, setLevel] = useState(0)
  const [partial, setPartial] = useState('')
  const [error, setError] = useState('')
  const continuous = useRef<HandsFree | undefined>(undefined)
  const capture = useRef<Capture | null>(null)
  const generation = useRef(0)
  const queue = useRef<Promise<void>>(Promise.resolve())

  const release = useCallback(() => {
    const current = capture.current
    capture.current = null
    if (!current) return null
    current.cleanup()
    current.graph?.close()
    setDevice('')
    current.source.disconnect()
    current.stream.getTracks().forEach((track) => track.stop())
    void current.context.close()
    setActive(false)
    setLevel(0)
    return current
  }, [])

  const cancel = useCallback(() => {
    generation.current++
    continuous.current?.closed()
    continuous.current = undefined
    const current = release()
    if (current) void window.marvi.cancelChatDictation(current.id)
    setStarting(false)
    setTranscribing(false)
    setPartial('')
  }, [release])

  const start = useCallback(
    async function open(sessionMode?: HandsFree, retry = false): Promise<void> {
      if (!enabled || active || starting || transcribing) return
      continuous.current = sessionMode
      const turn = ++generation.current
      setStarting(true)
      setPartial('')
      setError('')
      let id = ''
      let meterTimer: number | undefined
      let stream: MediaStream | undefined
      let context: AudioContext | undefined
      try {
        const session = await window.marvi.startChatDictation(
          navigator.language || 'en-US',
          Boolean(sessionMode)
        )
        if (!session) throw new Error('Speech recognition is unavailable.')
        id = session.id
        if (turn !== generation.current) return
        stream = await navigator.mediaDevices.getUserMedia({
          audio: {
            deviceId: session.input ? { exact: session.input } : undefined,
            channelCount: 1,
            echoCancellation: true,
            noiseSuppression: Boolean(sessionMode),
            autoGainControl: false
          },
          video: false
        })
        if (turn !== generation.current) return
        const openedAt = performance.now()
        if (mode === 'meter') {
          meterTimer = window.setTimeout(() => {
            if (generation.current !== turn) return
            stream?.getTracks().forEach((track) => track.stop())
            cancel()
          }, 5000)
        }
        context = new AudioContext(bounded ? { sampleRate: 16000 } : undefined)
        await context.resume()
        if (turn !== generation.current) return
        const source = context.createMediaStreamSource(stream)
        const track = stream.getAudioTracks()[0]
        if (!track || track.readyState !== 'live') throw new Error('No active microphone.')
        let lastFrame = performance.now()
        let backlog = 0
        const receive = (samples: Float32Array, rate: number, reply?: Float32Array): void => {
          if (turn !== generation.current || capture.current?.id !== id) return
          lastFrame = performance.now()
          if (sessionMode && ++backlog * samples.length > rate * 10) {
            cancel()
            setError('Recognition fell behind. Restart hands-free listening.')
            return
          }
          const rms = Math.sqrt(samples.reduce((total, x) => total + x * x, 0) / samples.length)
          setLevel(Math.min(1, rms * 10))
          if (mode === 'meter') return
          const pcm = pcm16Base64(samples, rate)
          const reference =
            sessionMode && reply?.some(Boolean) ? pcm16Base64(reply, rate) : undefined
          queue.current = queue.current
            .then(async () => {
              if (turn !== generation.current) return
              const response = await window.marvi.pushChatDictationAudio(id, pcm, reference)
              if (turn !== generation.current) return
              if (!response) throw new Error('Audio could not reach the speech recognizer.')
              if (sessionMode) {
                backlog--
                sessionMode.event(response.kind, response.text)
              } else if (response.text) setPartial(response.text)
            })
            .catch(() => {
              if (turn !== generation.current) return
              cancel()
              setError('Dictation stopped. Check the microphone and try again.')
            })
        }
        const lost = (): void => {
          if (turn !== generation.current || capture.current?.id !== id) return
          if (mode === 'meter' && performance.now() - openedAt >= 4900) {
            cancel()
            return
          }
          if (bounded && sessionMode && !retry && !document.hidden) {
            // Never splice two devices into a turn. Reconnect once in standby.
            sessionMode.reset()
            release()
            void window.marvi.cancelChatDictation(id)
            void open(sessionMode, true)
          } else {
            cancel()
            setError('Microphone stopped. Check the system input and start again.')
          }
        }
        let graph: Capture['graph']
        let legacy: ScriptProcessorNode | undefined
        if (bounded) {
          graph = await macAudio(context, source, receive, lost)
          if (turn !== generation.current) {
            graph.close()
            return
          }
        } else {
          legacy = context.createScriptProcessor(4096, 1, 1)
          source.connect(legacy)
          legacy.connect(context.destination)
          legacy.onaudioprocess = ({ inputBuffer }) =>
            receive(inputBuffer.getChannelData(0), inputBuffer.sampleRate)
        }
        queue.current = Promise.resolve()
        let mutedAt = 0
        const check = bounded
          ? window.setInterval(() => {
              const now = performance.now()
              if (track.muted) mutedAt ||= now
              else mutedAt = 0
              if (mutedAt && now - mutedAt > 3000) {
                cancel()
                setError('Microphone muted. Check the input and start again.')
              } else if (track.readyState === 'ended' || now - lastFrame > 4000) {
                lost()
              }
            }, 500)
          : undefined
        // An unplugged pinned input can keep delivering silence on Chromium.
        // Ignore unrelated device changes and stale enumeration callbacks.
        const checkRoute = async (): Promise<void> => {
          if (!session.input) return
          const devices = await navigator.mediaDevices.enumerateDevices().catch(() => null)
          if (
            devices &&
            !devices.some((d) => d.kind === 'audioinput' && d.deviceId === session.input)
          )
            lost()
        }
        if (bounded && session.input)
          navigator.mediaDevices.addEventListener('devicechange', checkRoute)
        track.addEventListener('ended', lost)
        capture.current = {
          id,
          context,
          stream,
          source,
          graph,
          cleanup: () => {
            track.removeEventListener('ended', lost)
            clearInterval(check)
            clearTimeout(meterTimer)
            navigator.mediaDevices.removeEventListener('devicechange', checkRoute)
            if (legacy) {
              legacy.onaudioprocess = null
              legacy.disconnect()
            }
          }
        }
        setDevice(track.label || 'System microphone')
        setActive(true)
      } catch (reason) {
        if (turn === generation.current) {
          cancel()
          const name = reason instanceof Error ? reason.name : ''
          if (bounded && name === 'NotAllowedError') {
            setError('Microphone access denied. Open Setup to check macOS permissions.')
          } else if (bounded && (name === 'NotFoundError' || name === 'OverconstrainedError')) {
            setError('Microphone unavailable. Choose another input in Setup.')
          } else {
            setError(reason instanceof Error ? reason.message : 'Microphone access failed.')
          }
        }
      } finally {
        if (capture.current?.id !== id) {
          clearTimeout(meterTimer)
          stream?.getTracks().forEach((track) => track.stop())
          if (context) void context.close()
          if (id) void window.marvi.cancelChatDictation(id)
        }
        if (turn === generation.current) setStarting(false)
      }
    },
    [active, bounded, cancel, enabled, mode, release, starting, transcribing]
  )

  const stop = useCallback(async () => {
    const turn = generation.current
    const current = release()
    if (!current) return
    setTranscribing(true)
    try {
      await queue.current
      if (turn !== generation.current) {
        void window.marvi.cancelChatDictation(current.id)
        return
      }
      const result = await window.marvi.stopChatDictation(current.id)
      if (turn !== generation.current) return
      const text = (result?.text || partial).trim()
      if (text) onText(text)
      else
        setError(
          result ? 'No speech detected. Try again.' : 'Speech recognition failed. Try again.'
        )
    } catch {
      if (turn === generation.current) setError('Speech recognition failed. Try again.')
    } finally {
      if (turn === generation.current) {
        setTranscribing(false)
        setPartial('')
      }
    }
  }, [onText, partial, release])

  useEffect(() => {
    const stop = window.marvi?.onStopMicrophone?.(cancel)
    const hide = (): void => {
      if (document.hidden) cancel()
    }
    document.addEventListener('visibilitychange', hide)
    return () => {
      stop?.()
      document.removeEventListener('visibilitychange', hide)
      cancel()
    }
  }, [cancel])

  useEffect(() => {
    if (!enabled) cancel()
  }, [enabled, cancel])

  useEffect(() => {
    if (!active || !bounded || continuous.current) return
    const timer = setTimeout(() => {
      cancel()
      setError('Recording stopped at 30 seconds. Try a shorter message.')
    }, 30000)
    return () => clearTimeout(timer)
  }, [active, bounded, cancel])

  const play = useCallback((text: string) => {
    const graph = continuous.current && capture.current?.graph
    if (graph) return graph.play(text)
    return window.marvi.readAloud(text).then(() => undefined)
  }, [])
  const silence = useCallback(() => {
    capture.current?.graph?.silence()
    void window.marvi.stopReadAloud()
  }, [])

  return {
    device,
    play,
    silence,
    active,
    starting,
    transcribing,
    partial,
    error,
    start,
    stop,
    cancel,
    level
  }
}

function pcm16Base64(samples: Float32Array, sourceRate: number): string {
  const ratio = sourceRate / 16_000
  const length = Math.max(1, Math.floor(samples.length / ratio))
  const bytes = new Uint8Array(length * 2)
  for (let index = 0; index < length; index += 1) {
    const start = Math.floor(index * ratio)
    const end = Math.max(start + 1, Math.floor((index + 1) * ratio))
    let total = 0
    for (let cursor = start; cursor < end && cursor < samples.length; cursor += 1) {
      total += samples[cursor]
    }
    const sample = Math.max(-1, Math.min(1, total / Math.max(1, end - start)))
    const value = sample < 0 ? sample * 0x8000 : sample * 0x7fff
    const integer = Math.round(value)
    bytes[index * 2] = integer & 0xff
    bytes[index * 2 + 1] = (integer >> 8) & 0xff
  }
  let binary = ''
  for (let offset = 0; offset < bytes.length; offset += 0x8000) {
    binary += String.fromCharCode(...bytes.subarray(offset, offset + 0x8000))
  }
  return btoa(binary)
}

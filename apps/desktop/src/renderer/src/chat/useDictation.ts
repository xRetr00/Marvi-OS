import { useStore } from '@nanostores/react'
import { $runtimeState } from '../store/voice-state'
import { useCallback, useEffect, useRef, useState } from 'react'

interface HandsFree {
  event: (kind: string, text: string) => void
  closed: () => void
}

interface Capture {
  id: string
  context: AudioContext
  stream: MediaStream
  source: MediaStreamAudioSourceNode
  processor: ScriptProcessorNode
}

export function useDictation(
  onText: (text: string) => void,
  enabled = true
): {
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
    current.processor.onaudioprocess = null
    current.processor.disconnect()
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
    async (sessionMode?: HandsFree) => {
      if (!enabled || active || starting || transcribing) return
      continuous.current = sessionMode
      const turn = ++generation.current
      setStarting(true)
      setPartial('')
      setError('')
      let id = ''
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
            channelCount: 1,
            echoCancellation: true,
            noiseSuppression: Boolean(sessionMode),
            autoGainControl: false
          },
          video: false
        })
        if (turn !== generation.current) return
        context = new AudioContext()
        await context.resume()
        if (turn !== generation.current) return
        const source = context.createMediaStreamSource(stream)
        const processor = context.createScriptProcessor(4096, 1, 1)
        source.connect(processor)
        processor.connect(context.destination)
        capture.current = { id, context, stream, source, processor }
        queue.current = Promise.resolve()
        stream.getAudioTracks()[0]?.addEventListener(
          'ended',
          () => {
            if (turn !== generation.current || !capture.current) return
            cancel()
            setError('Microphone disconnected.')
          },
          { once: true }
        )
        let backlog = 0
        processor.onaudioprocess = (event) => {
          if (turn !== generation.current || !capture.current) return
          const samples = event.inputBuffer.getChannelData(0)
          if (sessionMode && ++backlog * samples.length > event.inputBuffer.sampleRate * 10) {
            cancel()
            setError('Recognition fell behind. Restart hands-free listening.')
            return
          }
          const pcm = pcm16Base64(samples, event.inputBuffer.sampleRate)
          const rms = Math.sqrt(samples.reduce((total, x) => total + x * x, 0) / samples.length)
          setLevel(Math.min(1, rms * 10))
          queue.current = queue.current
            .then(async () => {
              if (turn !== generation.current) return
              const response = await window.marvi.pushChatDictationAudio(id, pcm)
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
        setActive(true)
      } catch (reason) {
        if (turn === generation.current) {
          cancel()
          setError(reason instanceof Error ? reason.message : 'Microphone access failed.')
        }
      } finally {
        if (capture.current?.id !== id) {
          stream?.getTracks().forEach((track) => track.stop())
          if (context) void context.close()
          if (id) void window.marvi.cancelChatDictation(id)
        }
        if (turn === generation.current) setStarting(false)
      }
    },
    [active, cancel, enabled, starting, transcribing]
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
    const hide = (): void => {
      if (document.hidden) cancel()
    }
    document.addEventListener('visibilitychange', hide)
    return () => {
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

  return { active, starting, transcribing, partial, error, start, stop, cancel, level }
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

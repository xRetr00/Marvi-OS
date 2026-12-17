import { useCallback, useEffect, useRef, useState } from 'react'
import { useDictation } from '../chat/useDictation'
import { markdownToSpeechChunks } from '../chat/speech-text'
import { VoiceOrb } from '../orb'
import { AbstractIcon } from './abstract-icon'
import './mac-voice.css'

type Phase = 'ready' | 'thinking' | 'speaking'

/** Explicit voice turns share the Chat transcript and provider selection. */
export function MacVoice({ unavailable }: { unavailable: string }): React.JSX.Element {
  const [phase, setPhase] = useState<Phase>('ready')
  const [heard, setHeard] = useState('')
  const [reply, setReply] = useState('')
  const [failure, setFailure] = useState('')
  const [seconds, setSeconds] = useState(0)
  const generation = useRef(0)
  const running = useRef<Phase>('ready')
  const unsubscribe = useRef<(() => void) | null>(null)

  const interrupt = useCallback(() => {
    generation.current++
    unsubscribe.current?.()
    unsubscribe.current = null
    if (running.current === 'thinking') void window.marvi.cancelChat()
    if (running.current === 'speaking') void window.marvi.stopReadAloud()
    running.current = 'ready'
    setPhase('ready')
  }, [])

  useEffect(() => () => interrupt(), [interrupt])

  const answer = useCallback(async (text: string) => {
    const turn = ++generation.current
    setHeard(text)
    setReply('')
    setFailure('')
    setPhase('thinking')
    running.current = 'thinking'
    try {
      const page = await window.marvi.getChat()
      if (turn !== generation.current) return
      if (!page.available)
        throw new Error('Connect a model in Providers to receive a spoken reply.')
      const thread = page.threads.find((item) => item.id === page.active_thread)
      let final = ''
      let error = ''
      unsubscribe.current = window.marvi.onChatDelta((event) => {
        if (turn !== generation.current) return
        if (typeof event.delta === 'string') {
          const delta = event.delta
          setReply((previous) => previous + delta)
        }
        if (event.done) {
          final = String(event.reply || '')
          error = String(event.error || '')
        }
      })
      const ok = await window.marvi.streamChat(
        text,
        {
          provider: thread?.selected_provider || undefined,
          model: thread?.selected_model || undefined,
          effort: thread?.selected_effort || undefined
        },
        { threadId: page.active_thread }
      )
      if (turn !== generation.current) return
      unsubscribe.current?.()
      unsubscribe.current = null
      if (!ok || error || !final)
        throw new Error(error || 'No reply received. Check the selected model.')
      setReply(final)
      const speech = markdownToSpeechChunks(final).join(' ')
      if (speech) {
        setPhase('speaking')
        running.current = 'speaking'
        await window.marvi.readAloud(speech)
      }
    } catch (cause) {
      if (turn === generation.current)
        setFailure(cause instanceof Error ? cause.message : 'Voice turn failed.')
    } finally {
      if (turn === generation.current) {
        unsubscribe.current?.()
        unsubscribe.current = null
        running.current = 'ready'
        setPhase('ready')
      }
    }
  }, [])

  const mic = useDictation(answer, !unavailable)
  useEffect(() => {
    if (!mic.active) return
    setSeconds(0)
    const timer = setInterval(() => setSeconds((value) => value + 1), 1000)
    return () => clearInterval(timer)
  }, [mic.active])

  const busy = phase !== 'ready'
  const working = mic.starting || mic.transcribing
  const state = mic.active ? 'listening' : mic.transcribing ? 'thinking' : phase
  const status = mic.active
    ? `Listening · ${Math.max(0, 30 - seconds)}s left`
    : mic.starting
      ? 'Opening microphone…'
      : mic.transcribing
        ? 'Transcribing on this Mac…'
        : phase === 'thinking'
          ? 'Preparing reply…'
          : phase === 'speaking'
            ? 'Speaking'
            : 'Microphone off'
  const error = unavailable || mic.error || failure
  return (
    <section className="mac-voice" aria-label="Mac voice">
      <div className="mac-field">
        <VoiceOrb active={mic.active || phase === 'speaking'} level={mic.level} phase={state} />
        <span className="mac-signal" role="status">
          {status}
        </span>
      </div>
      <div className="mac-transcript" aria-live="polite">
        {heard && (
          <p>
            <b>You</b>
            {heard}
          </p>
        )}
        {reply && (
          <p>
            <b>Marvi</b>
            {reply}
          </p>
        )}
        {!heard && !error && (
          <p>
            Speak for up to 30 seconds. Finish to send the transcript to your Chat model and hear
            the reply.
          </p>
        )}
        {error && <p role="alert">{error}</p>}
      </div>
      <div className="mac-actions">
        {busy ? (
          <button onClick={interrupt}>
            {phase === 'speaking' ? 'Stop speaking' : 'Cancel reply'}
          </button>
        ) : mic.active ? (
          <>
            <button onClick={() => void mic.stop()}>
              <AbstractIcon name="send" size={16} />
              Finish and send
            </button>
            <button className="mac-cancel" onClick={mic.cancel}>
              Discard
            </button>
          </>
        ) : (
          <button
            disabled={working || Boolean(unavailable)}
            onClick={() => {
              setFailure('')
              void mic.start()
            }}
          >
            <AbstractIcon name="microphone" size={16} />
            {working ? status : 'Start speaking'}
          </button>
        )}
      </div>
    </section>
  )
}

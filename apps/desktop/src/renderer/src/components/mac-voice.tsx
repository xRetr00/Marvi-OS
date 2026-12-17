import { useCallback, useEffect, useRef, useState } from 'react'
import { useDictation } from '../chat/useDictation'
import { markdownToSpeechChunks } from '../chat/speech-text'
import { VoiceOrb } from '../orb'
import { AbstractIcon } from './abstract-icon'
import { repeatsPlayback, voiceCommand } from '../../../shared/mac-wake'
import { backgroundLabels } from '../../../shared/background-voice'
import { useBackgroundVoice } from './use-background-voice'
import './mac-voice.css'

type Phase = 'ready' | 'thinking' | 'speaking'

/** Explicit voice turns share the Chat transcript and provider selection. */
export function MacVoice({ unavailable }: { unavailable: string }): React.JSX.Element {
  const background = useBackgroundVoice()
  const armed = background.phase !== 'off'
  const [phase, setPhase] = useState<Phase>('ready')
  const [heard, setHeard] = useState('')
  const [reply, setReply] = useState('')
  const [failure, setFailure] = useState('')
  const [seconds, setSeconds] = useState(0)
  const [handsFree, setHandsFree] = useState(false)
  const [awake, setAwake] = useState(false)
  const [inSpeech, setInSpeech] = useState(false)
  const playback = useRef('')
  const listening = useRef(false)
  const generation = useRef(0)
  const running = useRef<Phase>('ready')
  const unsubscribe = useRef<(() => void) | null>(null)

  const mic = useDictation((text) => void answer(text), !unavailable)
  const { play, silence } = mic
  const interrupt = useCallback(() => {
    generation.current++
    unsubscribe.current?.()
    unsubscribe.current = null
    if (running.current === 'thinking') void window.marvi.cancelChat()
    if (running.current === 'speaking') silence()
    running.current = 'ready'
    setPhase('ready')
  }, [silence])

  useEffect(() => () => interrupt(), [interrupt])

  const answer = useCallback(
    async (text: string) => {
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
          playback.current = speech
          setPhase('speaking')
          running.current = 'speaking'
          await play(speech)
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
    },
    [play]
  )
  useEffect(() => {
    if (!mic.active || handsFree) return
    setSeconds(0)
    const timer = setInterval(() => setSeconds((value) => value + 1), 1000)
    return () => clearInterval(timer)
  }, [mic.active, handsFree])

  const wake = (value: boolean): void => {
    listening.current = value
    setAwake(value)
  }

  // A question can start at the end of the follow-up window. Keep the
  // conversation open until that utterance or the current reply finishes.
  useEffect(() => {
    if (!awake || inSpeech || phase !== 'ready') return
    const timer = setTimeout(() => wake(false), 15000)
    return () => clearTimeout(timer)
  }, [awake, inSpeech, phase])

  function enableHandsFree(): void {
    setFailure('')
    setHandsFree(true)
    let overlap = ''
    void mic.start({
      reset() {
        interrupt()
        setInSpeech(false)
        wake(false)
      },
      closed() {
        interrupt()
        setHandsFree(false)
        setInSpeech(false)
        wake(false)
      },
      event(kind, text) {
        if (kind === 'speech') {
          overlap = running.current === 'speaking' ? playback.current : ''
          setInSpeech(true)
          if (listening.current && running.current !== 'ready') interrupt()
        }
        if (kind !== 'utterance') return
        setInSpeech(false)
        const command = voiceCommand(text, listening.current)
        if (command.kind === 'off') return mic.cancel()
        if (command.kind === 'ignore') return
        wake(command.kind !== 'standby')
        if (command.kind === 'send' && !repeatsPlayback(command.request, overlap)) {
          void answer(command.request)
        }
      }
    })
  }

  const busy = phase !== 'ready'
  const working = mic.starting || mic.transcribing
  const state =
    handsFree && busy ? phase : mic.active ? 'listening' : mic.transcribing ? 'thinking' : phase
  const status =
    handsFree && mic.active
      ? inSpeech
        ? 'Listening…'
        : phase === 'speaking'
          ? 'Speaking · Talk to interrupt'
          : phase === 'thinking'
            ? 'Thinking · Talk to interrupt'
            : awake
              ? 'Listening for a question'
              : 'Say “Hey Marvi”'
      : mic.active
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
  const error = unavailable || background.error || mic.error || failure
  if (armed) {
    const talking = background.phase === 'thinking' || background.phase === 'speaking'
    return (
      <section className="mac-voice" aria-label="Background voice">
        <div className="mac-field">
          <VoiceOrb
            active={true}
            level={0}
            phase={
              background.phase === 'speaking'
                ? 'speaking'
                : background.phase === 'thinking'
                  ? 'thinking'
                  : 'listening'
            }
          />
          <span className="mac-signal" role="status">
            {backgroundLabels[background.phase]}
          </span>
        </div>
        <div className="mac-transcript">
          <p>
            Background voice stays on when you hide this window. Say “Hey Marvi” to ask a question
            or “Stop listening” to turn off the mic.
          </p>
        </div>
        <div className="mac-actions">
          {talking && (
            <button onClick={() => void window.marvi.backgroundVoice('interrupt')}>
              Interrupt reply
            </button>
          )}
          <button className="mac-cancel" onClick={() => void window.marvi.backgroundVoice('stop')}>
            Stop background listening
          </button>
        </div>
      </section>
    )
  }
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
        {!heard && !error && !handsFree && (
          <p>
            Speak for up to 30 seconds. Finish to send the transcript to your Chat model and hear
            the reply.
          </p>
        )}
        {error && <p role="alert">{error}</p>}
      </div>
      <div className="mac-controls">
        {mic.active && (
          <p className="mac-device">
            {mic.device}
            {handsFree ? ' · Echo cancellation on' : ''}
          </p>
        )}
        <p className="mac-hint">
          {handsFree
            ? 'Mic on · Pause to send. Ask follow-ups within 15 seconds or say “Stop listening”.'
            : 'Hands-free listens here. Background listens even when hidden. Say “Hey Marvi” to send questions to your Chat model.'}
        </p>
        <div className="mac-actions">
          {handsFree ? (
            <>
              {busy && (
                <button onClick={interrupt}>
                  {phase === 'speaking' ? 'Stop speaking' : 'Cancel reply'}
                </button>
              )}
              <button className="mac-cancel" onClick={mic.cancel}>
                End hands-free
              </button>
            </>
          ) : busy ? (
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
            <>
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
              <button
                className="mac-cancel"
                disabled={working || Boolean(unavailable)}
                onClick={enableHandsFree}
              >
                Hands-free
              </button>
              <button
                className="mac-cancel"
                disabled={working || Boolean(unavailable)}
                onClick={() => void window.marvi.backgroundVoice('start')}
              >
                Background
              </button>
            </>
          )}
        </div>
      </div>
    </section>
  )
}

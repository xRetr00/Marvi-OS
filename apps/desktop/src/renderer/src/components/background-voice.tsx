import { backgroundLabels, type BackgroundState } from '../../../shared/background-voice'
import { AbstractIcon } from './abstract-icon'

export function MicIsland({ phase }: BackgroundState): React.JSX.Element {
  return (
    <section className="mic-island" aria-label="Background microphone">
      <AbstractIcon name="microphone" size={16} />
      <span role="status">{backgroundLabels[phase]}</span>
      {(phase === 'thinking' || phase === 'speaking') && (
        <button onClick={() => void window.marvi.backgroundVoice('interrupt')}>Interrupt</button>
      )}
      <button
        aria-label="Stop microphone"
        onClick={() => void window.marvi.backgroundVoice('stop')}
      >
        Mic off
      </button>
    </section>
  )
}

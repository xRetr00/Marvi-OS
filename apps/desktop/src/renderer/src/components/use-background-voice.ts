import { useEffect, useState } from 'react'
import { useStore } from '@nanostores/react'
import type { BackgroundState } from '../../../shared/background-voice'
import { $runtimeState } from '../store/voice-state'

export function useBackgroundVoice(): BackgroundState {
  const mac = Boolean(useStore($runtimeState).components.mac_voice)
  const [state, set] = useState<BackgroundState>({ phase: 'off' })
  useEffect(() => {
    if (!mac || !window.marvi?.onBackgroundVoice) return
    let changed = false
    const off = window.marvi.onBackgroundVoice((next) => {
      changed = true
      set(next)
    })
    void window.marvi.backgroundVoice().then((next) => {
      if (!changed && next) set(next)
    })
    return () => {
      changed = true
      off()
    }
  }, [mac])
  return state
}

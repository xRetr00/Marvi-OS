export const backgroundLabels = {
  off: 'Microphone off',
  starting: 'Opening microphone…',
  standby: 'Say “Hey Marvi”',
  listening: 'Listening',
  thinking: 'Thinking',
  speaking: 'Speaking'
}
export type BackgroundPhase = keyof typeof backgroundLabels
export interface BackgroundState {
  phase: BackgroundPhase
  error?: string
}
export type BackgroundAction = 'start' | 'stop' | 'interrupt'

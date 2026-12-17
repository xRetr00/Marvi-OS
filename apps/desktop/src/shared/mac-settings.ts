export interface MacPreferences {
  input: string
  backgroundInput: string
  voice: string
  onboarded: boolean
}
export const defaultMacPreferences: MacPreferences = {
  input: '',
  backgroundInput: '',
  voice: '',
  onboarded: false
}
export interface MacDiagnostics {
  permission: string
  inputs: { name: string; uid: string }[]
  voices: { name: string; locale: string }[]
  reducedTransparency: boolean
  helper: boolean
  preferences: MacPreferences
}

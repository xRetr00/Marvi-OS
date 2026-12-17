import { mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { expect, it } from 'vitest'
import { defaultMacPreferences } from '../shared/mac-settings'
import { MacSettings, parseVoices } from './mac-settings'

it('keeps localized and multiword system voice names separate from their examples', () => {
  expect(
    parseVoices('José (Enhanced)  es_ES  # Una prueba\nBad line\nSamantha en_US # Hi')
  ).toEqual([
    { name: 'José (Enhanced)', locale: 'es_ES' },
    { name: 'Samantha', locale: 'en_US' }
  ])
})

it('recovers from corrupt preferences and preserves choices across partial saves', () => {
  const home = mkdtempSync(join(tmpdir(), 'mac-settings-'))
  try {
    const file = join(home, 'mac-audio.json')
    writeFileSync(file, '{')
    const settings = new MacSettings(file, '')
    expect(settings.current).toEqual(defaultMacPreferences)
    settings.save({ input: 'device-id' })
    settings.save({ onboarded: true })
    expect(() => settings.save({ voice: 'missing' })).toThrow()
    expect(() => settings.save({ backgroundInput: 'missing' })).toThrow()
    expect(new MacSettings(file, '').current).toEqual({
      ...defaultMacPreferences,
      onboarded: true,
      input: 'device-id'
    })
    expect(settings.save({ input: '' }).input).toBe('')
  } finally {
    rmSync(home, { recursive: true, force: true })
  }
})

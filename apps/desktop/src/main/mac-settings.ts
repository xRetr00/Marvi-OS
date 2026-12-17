import { execFile } from 'node:child_process'
import { promisify } from 'node:util'
import { mkdirSync, readFileSync, renameSync, writeFileSync } from 'node:fs'
import { dirname } from 'node:path'
import { defaultMacPreferences, type MacPreferences } from '../shared/mac-settings'

export function parseVoices(output: string): { name: string; locale: string }[] {
  return output.split('\n').flatMap((line) => {
    const match = /^(.+?)\s+([a-z]{2,3}[_-][A-Za-z_]+)\s+#/.exec(line)
    return match ? [{ name: match[1].trim(), locale: match[2] }] : []
  })
}

function normalize(raw: Partial<MacPreferences>): MacPreferences {
  const string = (value: unknown): string =>
    typeof value === 'string' && value.length <= 512 && !/[\r\n\0]/.test(value) ? value : ''
  return {
    input: string(raw.input),
    backgroundInput: string(raw.backgroundInput),
    voice: string(raw.voice),
    onboarded: raw.onboarded === true
  }
}

export class MacSettings {
  current: MacPreferences
  private voices: string[] = []
  private devices: string[] = []
  constructor(
    private file: string,
    private helper: string
  ) {
    try {
      this.current = normalize(JSON.parse(readFileSync(file, 'utf8')))
    } catch {
      this.current = { ...defaultMacPreferences }
    }
  }

  save(patch: Partial<MacPreferences>): MacPreferences {
    const next = normalize({ ...this.current, ...patch })
    if (patch.voice && !this.voices.includes(patch.voice))
      throw new Error('Select an installed voice.')
    if (patch.backgroundInput && !this.devices.includes(patch.backgroundInput))
      throw new Error('Select a connected input.')
    mkdirSync(dirname(this.file), { recursive: true })
    writeFileSync(this.file + '.tmp', JSON.stringify(next), { mode: 0o600 })
    renameSync(this.file + '.tmp', this.file)
    this.current = next
    return next
  }

  async hardware(): Promise<{
    inputs: { uid: string; name: string }[]
    voices: ReturnType<typeof parseVoices>
    helper: boolean
  }> {
    const run = promisify(execFile)
    const [output, devices] = await Promise.all([
      run('/usr/bin/say', ['-v', '?'], { timeout: 5000 }).catch(() => null),
      run(this.helper, ['--inputs'], { timeout: 5000 }).catch(() => null)
    ])
    const voices = parseVoices(output?.stdout ?? '')
    const inputs: { uid: string; name: string }[] = devices ? JSON.parse(devices.stdout) : []
    this.voices = voices.map((v) => v.name)
    this.devices = inputs.map((v) => v.uid)
    return { voices, inputs, helper: !!devices }
  }
}

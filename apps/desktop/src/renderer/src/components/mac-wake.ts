// Only a leading wake phrase can start a conversation. Keep the original
// capitalization and punctuation of the request sent to the Chat provider.
type Command = { kind: 'ignore' | 'wake' | 'standby' | 'off' } | { kind: 'send'; request: string }

export function voiceCommand(text: string, awake: boolean): Command {
  const phrase = text.trim()
  const wake = /^hey[,\s]+marv(?:ie|i|y)\b[\s,.!?:—-]*/i.exec(phrase)
  const request = phrase.slice(wake?.[0].length ?? 0)
  if (/^stop listening[.!?]*$/i.test(request)) return { kind: 'off' } as const
  if (!awake && !wake) return { kind: 'ignore' } as const
  if (/^(?:stop|cancel)[.!?]*$/i.test(request)) return { kind: 'standby' } as const
  if (!request) return { kind: wake ? 'wake' : 'ignore' } as const
  return { kind: 'send', request } as const
}

// A system voice can leak through the speakers. Only compare speech that
// began during playback, so users can deliberately repeat a reply later.
export function repeatsPlayback(request: string, playback: string): boolean {
  const words = (s: string): string =>
    s
      .toLowerCase()
      .replace(/[^\p{L}\p{N}]+/gu, ' ')
      .trim()
  const heard = words(request)
  return Boolean(heard && (' ' + words(playback) + ' ').includes(' ' + heard + ' '))
}

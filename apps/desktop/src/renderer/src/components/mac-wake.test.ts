import { describe, expect, it } from 'vitest'
import { repeatsPlayback, voiceCommand } from '../../../shared/mac-wake'

describe('Mac hands-free wake rules', () => {
  it('does not send background speech or embedded wake phrases', () => {
    for (const phrase of ['How are you?', 'I said Hey Marvi', 'Hey Marvin']) {
      expect(voiceCommand(phrase, false).kind).toBe('ignore')
    }
  })

  it('accepts separate and combined wake phrases', () => {
    expect(voiceCommand('Hey, Marvi!', false).kind).toBe('wake')
    expect(voiceCommand('Hey Marvie, What is MLX?', false)).toEqual({
      kind: 'send',
      request: 'What is MLX?'
    })
  })

  it('suppresses matching playback fragments without matching a new question', () => {
    expect(repeatsPlayback('The capital of France.', 'The capital of France is Paris.')).toBe(true)
    expect(
      repeatsPlayback('What is the capital of France?', 'The capital of France is Paris.')
    ).toBe(false)
    expect(repeatsPlayback('Go', 'Going home')).toBe(false)
  })

  it('keeps local controls out of the conversation', () => {
    expect(voiceCommand('Stop listening', false).kind).toBe('off')
    expect(voiceCommand('Stop.', true).kind).toBe('standby')
    expect(voiceCommand('Hey Marvi, stop listening.', false).kind).toBe('off')
    expect(voiceCommand('Stop listening!', true).kind).toBe('off')
    expect(voiceCommand('Stop the timer', true).kind).toBe('send')
    expect(voiceCommand('', true).kind).toBe('ignore')
  })
})

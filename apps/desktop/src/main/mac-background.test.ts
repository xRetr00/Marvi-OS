import { EventEmitter } from 'node:events'
import { PassThrough } from 'node:stream'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { MacBackground } from './mac-background'

const spawn = vi.hoisted(() => vi.fn())
vi.mock('node:child_process', () => ({ spawn }))

const harness = vi.fn(() => {
  const child = Object.assign(new EventEmitter(), {
    stdout: new PassThrough(),
    stderr: new PassThrough(),
    stdin: new PassThrough(),
    kill: vi.fn()
  })
  spawn.mockReturnValue(child)
  const permission = vi.fn(async () => true)
  let next = { kind: 'partial', text: '' }
  const request = vi.fn(async (path: string) => {
    if (path === '/chat/dictation') return Response.json({ id: 'test' })
    if (path.endsWith('/audio')) return Response.json(next)
    if (path === '/chat') return Response.json({ active_thread: 'default', threads: [] })
    if (path === '/chat/stream') return new Response('data: {"done":true,"reply":"Paris"}\n\n')
    if (path === '/speech/render') return new Response('wav')
    return Response.json({})
  })
  const service = new MacBackground({ helper: 'fixture', request, permission, publish: vi.fn() })
  const feed = async (kind: string, text = ''): Promise<void> => {
    next = { kind, text }
    child.stdout.write('audio AAAA\n')
    await vi.advanceTimersByTimeAsync(0)
  }
  return { child, service, permission, request, feed }
})

describe('Mac background microphone', () => {
  afterEach(() => {
    vi.clearAllMocks()
    vi.useRealTimers()
  })

  it('never starts capture after a refusal or stop during permission', async () => {
    const { permission, service, request } = harness()
    permission.mockResolvedValueOnce(false)
    await service.start()
    expect(service.state.error).toMatch(/microphone/)
    const opening = service.start()
    service.stop()
    await opening
    expect(service.state.phase).toBe('off')
    expect(request).not.toHaveBeenCalled()
    expect(spawn).not.toHaveBeenCalled()
  })

  it('discards a delayed session and never launches a stale helper', async () => {
    const { service, request } = harness()
    request.mockImplementationOnce(async () => {
      service.stop()
      return Response.json({ id: 'late' })
    })
    await service.start()
    expect(request).toHaveBeenLastCalledWith(
      '/chat/dictation/late',
      expect.objectContaining({ method: 'DELETE' })
    )
    expect(spawn).not.toHaveBeenCalled()
  })

  it('gates turns, interrupts playback and expires follow-ups', async () => {
    vi.useFakeTimers()
    const { service, request, child, feed } = harness()
    await service.start()
    await service.start()
    expect(spawn).toHaveBeenCalledTimes(1)
    child.stdout.write('ready\n')
    await feed('utterance', 'private discussion')
    expect(request.mock.calls.some(([path]) => path === '/chat')).toBe(false)
    await feed('utterance', 'Hey Marvi, capital of France?')
    expect(service.state.phase).toBe('speaking')
    await feed('speech')
    expect(child.stdin.read().toString()).toContain('stop\n')
    await feed('utterance', 'Paris')
    expect(service.state.phase).toBe('listening')
    for (let i = 0; i < 3; i++) {
      await vi.advanceTimersByTimeAsync(5100)
      await feed('partial')
    }
    expect(service.state.phase).toBe('standby')
    await feed('utterance', 'Stop listening.')
    expect(service.state.phase).toBe('off')
    expect(child.kill).toHaveBeenCalledOnce()
  })

  it('fails closed when the helper stalls', async () => {
    vi.useFakeTimers()
    const { service, child } = harness()
    await service.start()
    await vi.advanceTimersByTimeAsync(10001)
    expect(service.state.phase).toBe('off')
    expect(child.kill).toHaveBeenCalledOnce()
  })
})

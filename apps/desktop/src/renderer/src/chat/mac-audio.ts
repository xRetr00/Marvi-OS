import captureUrl from './mac-capture.ts?worker&url'

/** One graph owns both the output and the exact reference sent to the worker. */
export async function macAudio(
  context: AudioContext,
  source: MediaStreamAudioSourceNode,
  receive: (mic: Float32Array, rate: number, reply?: Float32Array) => void,
  failed: () => void
): Promise<{ close: () => void; play: (text: string) => Promise<void>; silence: () => void }> {
  await context.audioWorklet.addModule(captureUrl)
  const node = new AudioWorkletNode(context, 'marvi-capture', {
    numberOfInputs: 2,
    outputChannelCount: [1],
    channelCount: 1,
    channelCountMode: 'explicit'
  })
  node.onprocessorerror = failed
  node.port.onmessage = ({ data }) => receive(data.mic, context.sampleRate, data.reply)
  source.connect(node, 0, 0)
  node.connect(context.destination)
  let generation = 0
  let finish: (() => void) | undefined
  function silence(): void {
    generation++
    finish?.()
  }
  return {
    silence,
    close() {
      silence()
      node.port.close()
      node.disconnect()
    },
    async play(text) {
      silence()
      const turn = generation
      const audio = await window.marvi.renderMacSpeech(text)
      if (turn !== generation) return
      const buffer = await context.decodeAudioData(audio)
      if (turn !== generation) return
      const reply = context.createBufferSource()
      reply.buffer = buffer
      reply.connect(node, 0, 1)
      await new Promise<void>((resolve) => {
        finish = () => {
          finish = undefined
          reply.onended = null
          reply.stop()
          reply.disconnect()
          resolve()
        }
        reply.onended = finish
        reply.start()
      })
    }
  }
}

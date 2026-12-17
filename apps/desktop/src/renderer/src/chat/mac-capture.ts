// AudioWorkletGlobalScope is separate from the DOM's Window.
declare class AudioWorkletProcessor {
  readonly port: MessagePort
}
declare function registerProcessor(name: string, processor: typeof AudioWorkletProcessor): void

// Both inputs share a 16 kHz render clock. Output only the reply, never
// monitor the microphone. Batch four WebRTC frames per IPC request.
class MarviCapture extends AudioWorkletProcessor {
  private offset = 0
  private mic = new Float32Array(1280)
  private reply = new Float32Array(1280)

  process(inputs: Float32Array[][], outputs: Float32Array[][]): boolean {
    const mic = inputs[0][0]
    const reply = inputs[1][0]
    const out = outputs[0][0]
    if (reply) out.set(reply)
    if (!mic) return true
    for (let i = 0; i < mic.length; i++) {
      this.mic[this.offset] = mic[i]
      this.reply[this.offset++] = reply?.[i] ?? 0
      if (this.offset === this.mic.length) {
        this.port.postMessage({ mic: this.mic, reply: this.reply })
        this.offset = 0
      }
    }
    return true
  }
}

registerProcessor('marvi-capture', MarviCapture)

export {}

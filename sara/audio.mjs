// 16 kHz mono PCM16, little-endian, converted to Whisper's Float32 waveform.
export function decodePCM(buffer) {
  if (buffer.length % 2) throw new Error('Invalid PCM16 byte count');
  const n = buffer.length / 2;
  if (n < 5600 || n > 960000) throw new Error('Audio must be 0.35 to 60 seconds');
  const audio = new Float32Array(n);
  let mean = 0, energy = 0;
  for (let i = 0; i < n; i++) {
    const value = buffer.readInt16LE(i * 2) / 32768;
    audio[i] = value;
    const delta = value - mean;
    mean += delta / (i + 1);
    energy += delta * (value - mean);
  }
  if (Math.sqrt(Math.max(0, energy / n)) < 0.000001) throw new Error('No audible signal. Check your microphone.');
  return audio;
}

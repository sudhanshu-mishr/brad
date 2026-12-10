import test from 'node:test';
import assert from 'node:assert/strict';
import { decodePCM } from './audio.mjs';
test('PCM normalization preserves sample values', () => {
  const buf = Buffer.alloc(16000 * 2);
  buf.writeInt16LE(-32768, 0);
  buf.writeInt16LE(16384, 2);
  const samples = decodePCM(buf);
  assert.equal(samples.length, 16000);
  assert.equal(samples[0], -1);
  assert.equal(samples[1], 0.5);
});
test('reject silence, DC offset and malformed PCM', () => {
  assert.throws(() => decodePCM(Buffer.alloc(32000)), /No audible/);
  assert.throws(() => decodePCM(Buffer.alloc(32000, 1)), /No audible/);
  assert.throws(() => decodePCM(Buffer.alloc(3)), /byte count/);
  assert.throws(() => decodePCM(Buffer.alloc(2)), /seconds/);
});

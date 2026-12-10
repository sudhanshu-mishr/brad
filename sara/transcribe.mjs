// Adapted from SARA's pinned Swift browser worker (see SARA.md).
// Native ONNX CPU runtime, no browser or external inference request.
import { readFile, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { env, pipeline, LogitsProcessor, LogitsProcessorList } from '@huggingface/transformers';
import { decodePCM } from './audio.mjs';

const MODEL = 'sara-hinglish-swift-6118804';
const REVISION = '6118804d83d1b63f01f57654f1d9809174e7d7fe';
env.allowLocalModels = true;
env.allowRemoteModels = false;
env.localModelPath = fileURLToPath(new URL('../models/', import.meta.url));
env.useFSCache = false;
env.useBrowserCache = false;

class CheckpointSuppressTokens extends LogitsProcessor {
  constructor(ids, vocabSize) { super(); this.ids = ids; this.vocabSize = vocabSize; }
  _call(inputIds, logits) {
    const data = logits.data;
    if (logits.dims.at(-1) !== this.vocabSize ||
        data.length !== inputIds.length * this.vocabSize ||
        !(data instanceof Float32Array || data instanceof Float64Array)) {
      throw new Error('Incompatible checkpoint logits');
    }
    for (let batch = 0; batch < inputIds.length; batch++) {
      for (const id of this.ids) data[batch * this.vocabSize + id] = -Infinity;
    }
    return logits;
  }
}

let engine;
try {
  const [input, output] = process.argv.slice(2);
  if (!input || !output) throw new Error('Usage: node transcribe.mjs input.pcm output.json');
  const audio = decodePCM(await readFile(input));
  engine = await pipeline('automatic-speech-recognition', MODEL, {
    revision: REVISION, local_files_only: true, device: 'cpu',
    dtype: {encoder_model: 'fp32', decoder_model_merged: 'q8'},
  });
  const ids = engine.model.generation_config.suppress_tokens ?? [];
  const vocab = engine.model.config.vocab_size;
  if (!Number.isInteger(vocab) || !Array.isArray(ids) ||
      ids.some(id => !Number.isInteger(id) || id < 0 || id >= vocab)) {
    throw new Error('Invalid Swift checkpoint suppression settings');
  }
  const processors = new LogitsProcessorList();
  if (ids.length) processors.push(new CheckpointSuppressTokens(ids, vocab));
  const raw = await engine(audio, {
    task: 'transcribe', language: 'english', logits_processor: processors,
    chunk_length_s: 30, stride_length_s: 5, return_timestamps: false,
    max_new_tokens: 256, do_sample: false, num_beams: 1,
  });
  const result = Array.isArray(raw) ? raw[0] : raw;
  if (typeof result?.text !== 'string' || !result.text.trim()) throw new Error('No speech recognized');
  await writeFile(output, JSON.stringify({text: result.text.trim(), model: MODEL, revision: REVISION}));
} catch (error) {
  console.error('SARA:', error instanceof Error ? error.message : String(error));
  process.exitCode = 1;
} finally {
  if (engine) await engine.dispose();
}

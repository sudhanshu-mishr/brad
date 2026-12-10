# SARA x BRAD

BRAD now uses the same pinned Hinglish Swift checkpoint as SARA's Hindi/Hinglish mode instead of Vosk. The integration reads microphone samples locally and runs Transformers.js 3.8.1 with native ONNX CPU inference. No cloud speech API, API key or audio upload.

## Source and model identity
- SARA source: https://github.com/sudhanshu-mishr/sara.ai/tree/dcf214387976ff77037886bdcd6c06c23ecb4cab/web
- Asset manifest: https://github.com/sudhanshu-mishr/sara.ai/blob/dcf214387976ff77037886bdcd6c06c23ecb4cab/web/speech-assets/swift-pinned.json
- Upstream weights: https://huggingface.co/di12355/whisper-hinglish-swift-onnx/tree/6118804d83d1b63f01f57654f1d9809174e7d7fe
- 139,555,594 bytes of pinned assets, including license and notices. The installer verifies every SHA-256 and size. No retraining is claimed.
- Original Swift decoder behavior: fp32 encoder, q8 merged decoder, explicit English transcription token (intentional for this checkpoint), checkpoint suppression tokens, greedy decoding, 256 generated tokens. The native CPU runtime is not the original browser WASM runtime; parity must be measured.
- Swift directly targets Roman Hinglish. SARA Roman V1's separate neural transliteration model is not bundled in this change. Recognition errors or occasional non-Roman text are possible.

## Install once while online
From the BRAD repo root, with Python dependencies installed and Node 22.12+:
```sh
npm install --prefix sara
python sara/install_model.py
npm --prefix sara test
npm --prefix sara run check
python -m unittest discover -s tests
```

## Test without controlling the PC
```sh
python sara_voice.py
# Or test a 16 kHz mono PCM16 recording:
python sara_voice.py --wav recording.wav
```
Speak "BRAD, Chrome kholo aur GPU architecture search karo". Compare the output with your speech. Try names, mixed English/Hindi and other everyday phrases. Audio is temporary, not saved as training data.

## Use in BRAD
```sh
python brad.py
```
Enter /voice, speak, then review the transcript: y uses it, e lets you edit it, Enter cancels it. BRAD passes the accepted transcript to the local Ollama language model. Desktop actions still require separate explicit confirmation. Default recording time is 10 seconds; set BRAD_VOICE_SECONDS to 1–30 seconds as needed.

After installing dependencies, speech recognition is offline; model fetching is disabled in the inference process. The PC still needs internet to access external websites. The model is loaded per utterance, which may be slow on CPU. Wake word, continuous voice and Hinglish TTS improvements are not included. Actual microphone and native model inference need testing on the target machine.

For a disconnected acceptance test, see [OFFLINE.md](OFFLINE.md).

## Desktop release candidate update
The local worker now keeps the loaded SARA ONNX pipeline alive across utterances. Microphone capture stops after speech and roughly one second of silence (energy threshold, not a trained VAD); default maximum 15 seconds. The GUI places the transcript in the editable composer. The earlier per-utterance load note no longer applies to this branch. See [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md) for testing and tuning.

# BRAD 0.6.1 engineering acceptance

## Audit baseline
Commit c2c3a50d86ef812d97506af42f06701e64d85fee: 48 Python unit tests, four release-tool tests, two SARA JavaScript tests and one Chrome command test passed. Windows/macOS/Linux matrix and source-bootstrap packaging passed (94,655-byte GitHub artifact). Android failed with illegal forward reference to foreground in MainActivity's idle-release lambda. Version 0.6.1 moves the field before the initializer, rejects cancelled mobile agent/LAN results, improves automatic routing for personal file tasks and detailed questions, and includes read_file in reviewed routine batches.

## Regression gates
- Python suite: python -m unittest discover -s tests -v
- Real HTTP loopback integration with a simulated model: tests/test_integration.py. Exercises streaming, one-shot action review, cancellation, truncated responses, actual temporary files and parallel reads.
- Actual Tk window with controlled fixture on Linux: xvfb-run -a python qa/desktop_smoke.py. Does not launch real apps or infer with a model.
- Platform matrix, JS tests, Android compile, APK permission and native alignment, archive checksums.
- No fabricated timing or model-quality claims from fixtures.

## Required physical-device tests before production
1. Fresh Windows/macOS/Linux install, launch, local inference, SARA microphone, offline TTS, browser native host, quit/relaunch. Record installer setup time, disk use, peak RAM/VRAM, crash logs.
2. Both Android variants on low/mid/high-tier physical devices; model import and guided download, first-generation smoke, airplane mode, CPU/GPU selection, live voice, rotation, background, stop, memory pressure, 16 KiB runtime, corrupt model and recovery. Test both quantization paths with compatible weights. Verify no cloud inference.
3. Real Chrome extension install, local model capability detection, text streaming, tab workflow, page element revalidation, hostile page text, cancellation, restricted controls. Test on supported Chrome versions.
4. Local benchmark: while BRAD's engine is running, use .venv/bin/python benchmark_brad.py --model gemma3:4b --runs 3 --cold (Windows .venv/Scripts/python.exe). Repeat Q4 and Q8 installed tags; record hardware, model, actual TTFT, tok/s, cold/warm runs, memory. Use a separate idle test session and don't evict another active app's model.
5. Real tasks: score final application/file state, not the agent's claim. Use identical prompts, clean fixture state, permission rules and step/time budget. Count success, partial completion, failed/incorrect actions, confirmation burden, latency, memory and offline availability. Compare with Open Interpreter local profile, ChatGPT Work/dot and Claude computer-use on supported tasks. For broader independent comparison, use OSWorld 2.0 offline subset and report its exact version/configuration. Do not compare unit-test pass rate to agent benchmark accuracy.
6. Remaining blockers: universal screen-grounded execution/recovery, iOS, signed native desktop installers, mobile SARA, NPU, real-device benchmarks, Play signing and reporting policy. No global best-agent claim until controlled comparative evidence exists.

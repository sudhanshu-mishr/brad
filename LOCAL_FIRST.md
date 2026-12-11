# BRAD local-first product contract

Core functionality must work with external internet disconnected after explicit setup, with no paid remote inference, mandatory account, cloud failover, analytics or remote model fetching by BRAD during ordinary chat. Initial software/model acquisition may require internet, but model files can be transferred offline where supported. External websites are inherently online; offline mode must not pretend to search them.

| Interface | Local reasoning | Speech | Device independence |
| --- | --- | --- | --- |
| Desktop | installed Ollama model | pinned SARA ONNX + offline eSpeak | PC only |
| Chrome | installed Chrome Prompt API model on supported devices; optional native local Ollama | device speech packs, optional SARA host | browser-only if supported |
| Android Offline | imported LiteRT-LM .litertlm, CPU | on-device Android recognizer and offline voice where available | phone only, no INTERNET permission |
| Android LAN | same phone model, optional explicitly selected PC | same device speech, optional SARA/PC | LAN optional |

Models do not magically gain current information while offline. External services, OS keyboards/document providers, Chrome and other applications can independently use network access. Desktop and Chrome do not have OS-level network isolation; test physically disconnected. Browser's model provisioning is explicitly authorized, browser-managed, and conditional on availability. Android model import does not automatically download. Independent SARA on mobile/browser, universal low-memory local models, unrestricted automation, iOS and signed distribution are future work.

UI design system: graphite background, restrained mint accents, visible local-mode indicators, responsive controls, short state feedback, no animation on reduced-motion Chrome settings. Android activity orb runs only during tasks and respects animator settings. Native desktop keeps its lightweight Tk implementation. No remote fonts, CDN, assets or theme service. Do not equate illustrative designs with device-tested screenshots.

Release checklist: build both Android APKs and assert offline manifest lacks INTERNET; real Android import/generation and airplane-mode tests; Chrome local model setup and offline streaming test on supported hardware; native desktop disconnected SARA, model, memory and automation tests. Test failure/recovery, CPU/RAM, model latency and UI responsiveness. No production guarantee until measured on target devices.

# Play release gate — BRAD 0.4.0

The primary Android app ID is ai.brad.mobile (LAN flavor). It defaults to phone-local inference, has explicit setup/download and optional private PC connectivity. The offline app ID is ai.brad.mobile.offline. Do not upload debug builds. Target and compile API 36, min API 31, AGP 8.13.2, Gradle 8.13, JDK 17. This choice follows Google's August 31, 2026 target API requirement for new phone apps: https://support.google.com/googleplay/android-developer/answer/11926878 .

## Build and sign
CI creates debug APKs and an unsigned LAN release AAB. For a signed release, install SDK 36 + build-tools 35.0.0 and Gradle 8.13. Use your own protected upload keystore. Set BRAD_KEYSTORE (absolute path), BRAD_STORE_PASSWORD, BRAD_KEY_ALIAS and BRAD_KEY_PASSWORD in a secure local environment, never in Git. Run bash release/build-play.sh. It checks ELF alignment, APK zip alignment, APK signing, and AAB signature. Keep the upload key backed up securely. Enable Play App Signing. Source packaging does not generate or store a production key.

## Binary gates
- Both APK flavors compile and the offline APK declares no INTERNET permission.
- Native LiteRT libraries support 16 KiB ELF LOAD alignment; APK zipalign check also passes. Test runtime on an actual 16 KiB device or emulator. See https://developer.android.com/guide/practices/page-sizes .
- Install on API 31, API 35 and API 36 devices, including low-memory phones and tablets. Test rotation, keyboard, TalkBack, permissions, large text, thermal/memory behavior, background/foreground, stop and retry. Offline test: airplane mode, model inference, notes, commands, voice if installed. LAN tests: failed token/pin, expiry, WAN disconnected, untrusted network, file bounds. Download tests: resume, interrupted network, storage full, invalid hash and prior model preservation.
- Model setup must validate actual model initialization and output quality on hardware; measure first-token/response time, memory and crashes. Do not claim universal device compatibility.

## Policy and store submission
- Publish a final public privacy policy with developer contact; add the URL to Play Console and accurate Data safety disclosures. Draft is PRIVACY_DRAFT.md. Verify model/SDK licenses and dependencies. See https://support.google.com/googleplay/android-developer/answer/10144311 .
- Generative AI content safeguards and **in-app reporting to the developer** are required. Current model instruction is only a first guard and local flagging does not satisfy delivery. Implement and test an explicit report submission flow, with privacy disclosure and a real receiving/moderation process; no automatic uploads. Audit model outputs for prohibited content and abuse. See https://support.google.com/googleplay/android-developer/answer/18265346 .
- No Accessibility Service or unrestricted cross-app agent in this build. Review the relevant Android and Play automation/permissions policies before extending scope. Do not advertise unsupported actions.
- Provide support contact, content rating, accurate listing, screenshots from actual devices, reviewer setup instructions and model setup/network details. Sign the AAB with the developer upload key; use Play Console internal testing first. If a personal developer account was created after November 13, 2023, the applicable closed-test gate is at least 12 testers opted in continuously for 14 days, then production access application: https://support.google.com/googleplay/android-developer/answer/14151465 .
- Do not submit as final production until real-device offline inference, UX, reliability and policy gates are complete. No signing key, store account, public policy URL, content-report backend, independent mobile SARA, universal agent, or final approval is provided by this code change.

## 0.4.1 release workflow
Transient dependency failures receive up to three attempts using the existing trusted Gradle repositories; no arbitrary mirror fallback. CI verifies the package contents and SHA-256 manifest. Android versionCode 5 / versionName 0.4.1. A successful build is not a signed or store-approved release.

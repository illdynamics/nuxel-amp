# Changelog

## 0.3.3 — 2026-12-11
- Build a real iOS device IPA (`nuxel-amp-v0.3.3-ios.ipa`) from the native SwiftUI/AVFoundation companion instead of the simulator-only zip preview.
- Add `ios/build-ipa.sh` to generate the Xcode project, compile for a generic iOS device (arm64), validate the Mach-O executable and Info.plist version, and package the standard `Payload/Nuxel Amp.app` layout.
- Update the GitHub Actions iOS job to produce and upload the device IPA, and extend release verification to require the IPA, `org.nuxel.Amp`, the source version and a matching SHA-256 hash.
- Bump version metadata, tests, AppStream metadata, iOS target metadata and documentation to 0.3.3.
- Keep the v0.3.2 Android companion build in the matrix, now published as `nuxel-amp-v0.3.3-android.apk`.
- Extend the owner-approved developer-preview exception to v0.3.3 while keeping all native build, install, signature, hash and artifact gates.

## 0.3.2 — 2026-12-11
- Add a native Android companion app (`android/`) built with Gradle and the Android SDK.
- Ship `nuxel-amp-v0.3.2-android.apk`, signed with an ephemeral CI developer key and verified with `apksigner`.
- Add the Android APK job to the unified GitHub Actions matrix and require the APK in release verification.
- Bump version metadata, tests, AppStream metadata, iOS target metadata and documentation to 0.3.2.
- Extend the owner-approved developer-preview exception to v0.3.2 while keeping all build, signature, hash and artifact gates.

## 0.3.1 — 2026-12-11
- Expand the release workflow to nine explicit jobs: Linux desktop RPM x86_64/arm64, Linux desktop DEB x86_64/arm64, Nuxel RPM arm64, Windows EXE x86_64, macOS DMG x86_64/arm64, and iOS.
- Add Debian desktop packaging (`packaging/linux/build-deb.sh`) and a native SwiftUI/AVFoundation iOS companion target.
- Split desktop Linux packaging from the Nuxel mobile OS packaging; the Nuxel RPM is now `nuxel-amp-nuxel` and installs the optional lock-screen companion and launcher registry helper.
- Make Windows release EXE-only and macOS release DMG-only to match the v0.3.1 matrix.
- Use `v0.3.1` in every release artifact filename; Linux RPM/DEB names include `linux` and the Nuxel RPM name includes `nuxel`.
- Bump version metadata, tests, AppStream release metadata and documentation to 0.3.1.
- Add an owner-approved v0.3.1 unsigned developer-preview exception while retaining all native build, install, hash and artifact gates.

## 0.3.0 — 2026-12-03
- Isolate Mac pipeline position queries and native MediaPlayer IPC from GTK, preserve acknowledged metadata and real 5 Hz/5 FPS gate, add bounded worker regression tests.
- Main-only release publication stages and validates uploaded assets before publishing; fail clearly on tag conflicts and resume incomplete same-commit drafts.
- Fix Mac cadence retry: split PCM before the leaky tee, clock only the main audio path, use GTK's native renderer selection, correct slider margins and report measured PCM/render/timer cadence. Keep the 5 Hz / 5 FPS minimum.
- Owner-approved v0.3.0-only unsigned preview release exception; missing signing identities warn, installed payload/hash/runtime checks remain required and configured signing remains strict.
- Always enqueue dropped files, playlists and recursive folders, including native OS open events; retire stale autoplay-on-drop preference.
- Pace Mac PCM into 20 ms chunks, reduce audio queue lead, cache bounded-resolution fullscreen rasterization and enforce sustained mapped draw/PCM cadence in native tests.
- Require explicit Cairo, GTK4, HarfBuzz and complete PE signature evidence, and accepted Developer ID notarization plus both installed payload checks on each Mac architecture.
- Derive release tag from source version; preserve main-only release creation, immutable tags, four native jobs, install tests and unsigned developer CI artifacts.
- Public signing credentials are external prerequisites; no public-trust release claimed before verified native signing.

## 0.2.9 — 2026-12-03
- Force the audio DSP filter on native sinks; explicit master gain and bounded streaming PCM capture.
- Fullscreen visuals rather than fullscreen player; scaled canvas, reveal-on-motion controls and exit button.
- Enqueue dropped files by default; optional persisted select/autoplay setting.
- Validate real output gain/mute and live mapped Studio redraws on native CI. Preserve all 14 presets.
- Optional Developer ID application/installer signing, notarization, stapling and Gatekeeper checks on main.
- Retain the unified four-platform CI and v0.2.9 main release gate.


## 0.2.8 — 2026-12-02
- Add optional owner-provisioned Azure Artifact Signing via OIDC on main, verify all PE signatures/timestamps and both installed payload hashes, and block unsigned Windows release assembly without blocking developer CI artifacts.
- Stabilize macOS Studio entry: explicit native fullscreen toggle, default Cairo renderer (override supported), clocked PCM tap and normal GTK-loop runtime probe with live-frame evidence in fullscreen.
- Avoid duplicate branch-push/PR builds: PRs, main, version tags and manual dispatch retain the complete four-platform matrix.
- Fix frozen visualizers with a real PCM FFT and independent 20 Hz update timer on all platforms.
- Native local file drag/drop on playlist; fullscreen button, F11, Ctrl+F11 Studio and Escape.
- Normalize macOS app and PKG payload permissions, resolve copied GStreamer dylib dependencies.
- Unified CI and immutable v0.2.8 draft release gate; native builds pending.
- Add optional Windows signing and binary trust evidence. Trusted signing requires owner credentials.
- Repair corrupted PowerShell signing block and preflight its parser; fix macOS versioned dylib resolution, optional curl plugin handling and nested code-signing order.


## 0.2.7 — 2026-12-02
- Add Windows C++/WinRT SMTC and macOS Objective-C++ Now Playing bridge sources.
- Add native sleep prevention and per-user desktop data lock.
- Add native Actions matrix, installed-bundle probes and gated draft releases.
- Preserve Linux engine, Nuxel integration and all 14 Studio presets.
- Fedora and Windows native CI passed on 5743714. Intel DMG verified; PKG install destination failed; ARM64 cancelled on that run.
- Disable macOS PKG relocation, check real installation destination and receipt, capture installer diagnostics, and create the v0.2.7 draft from a green main build without replacing tags.
- Consolidate Fedora, Windows x64 and both macOS architectures into one Actions run; tag-only draft assembly remains gated.
- Fix desktop smoke playback pacing and PCM sampling; retain real waveform assertion and installer gates.
- Developer ID/Authenticode signing and physical hardware testing remain pending.

## 0.2.6 — 2026-12-02
- Add Windows and macOS desktop portability boundary and frozen app entry point.
- Handle Windows drive letters, local file URIs and Unicode playlists.
- Preserve Linux chrome, MPRIS, lock-screen companion, DSP and all 14 Studio presets.
- Add native desktop window controls, focused media-key handling and data directories.
- Add PyInstaller, Inno Setup, WiX MSI, macOS DMG/PKG build recipes and runtime probe.
- Add cross-platform tests and a CI implementation prompt. Native desktop builds,
  signing, global media controls and physical testing remain pending.

## 0.2.5 — 2026-12-02
- Add six original fullscreen Studio presets: Event Horizon, Cyber Grid,
  Quantum Bloom, Gravity Well, Acid Kaleidoscope and Pulse Nebula.
- Keep all eight previous Studio presets and five compact modes, preserving IDs.
- Extend the optional lock-screen renderer and host allowlist to all 14 presets.
- Add a v0.2.4-to-v0.2.5 OS companion upgrade patch, geometry regression tests,
  reproducible rendered previews and updated RPM/AppStream metadata.
- No changes to authentication, audio routing, playback engine or suspend policy.

## 0.2.4 — 2026-12-02
- Dedicated fullscreen Visualizer button and F11/Escape navigation.
- Eight original FFT/PCM-reactive presets and bounded waveform history.
- Auto-hiding playback/seek controls, persistent preset and settings.
- Optional lock-screen visualization via session-bus frame lease, updated
  Nuxel Home companion and no automatic OS changes from RPM.
- Extended runtime smoke tests; release metadata and packaging updated.
- Based on available 0.2.2 source; no independent 0.2.3 changes merged.

## 0.2.2 — 2026-12-02

- Add five real-spectrum visualizers, Off, a larger VIS panel, and mode persistence.
- Keep playback alive while hidden; improve MPRIS status and control updates.
- Configurable playback-only suspend inhibition; no idle or lock inhibitor.
- Add optional Nuxel Home lock-screen play/pause companion patch, not automatically installed.
- Add seven unit tests and a Fedora GTK/GStreamer/MPRIS runtime smoke gate.
- Preserve the undecorated main window and existing library.
- Bump RPM, application, AppStream and native-manifest metadata.

The on-device lock screen, suspend behavior and graphical runtime still need verification.

## 0.2.1 — 2026-12-02

### Fixed
- Removed GTK/compositor decorations from the main application window.
- Removed the redundant internal player title strip and its minimize/hide buttons, leaving more vertical room for playback controls and playlists.
- Kept the Equalizer and Playlist headers and the existing bottom navigation safe area.

### Packaging
- Updated all active release version metadata to 0.2.1.
- Retained the Fedora 43 GitHub Actions RPM/SRPM build workflow.
- Added two source-level window-decoration regression tests.

No playback, media library, configuration format or application ID changes.
Use MENU → Quit Nuxel Amp or Ctrl+Q to exit. Actual screen fit remains subject to device/window-manager verification.

## 0.2.0

Adaptive mobile and desktop player, seven-segment clock, virtualized 20,000-track playlist, SQLite FTS5, metadata scanning and optional call-state observer. See README.md and BUILD-REPORT.md for details and limitations.

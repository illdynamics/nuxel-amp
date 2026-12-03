# Nuxel Amp v0.3.0 — autonomous native release validation task

You are working in the owner's real Nuxel Amp repository after extracting the
v0.3.0 source archive. Build and verify actual installers for all three OSes.
Do not overwrite live-only changes; inspect git status/diff and integrate safely.
Do not claim that existing recipes prove a native build. No new version bump
without owner approval; all versioned release artifacts must be 0.3.0.

## Source and CI
Read README, CHANGELOG, BUILD-REPORT, packaging/desktop/README, all three
workflows and the native bridge sources. The consolidated `.github/workflows/desktop.yml` contains all four build jobs and release assembly. Verify the actual runs. Review and fix action versions, runner labels, conda-forge platform
availability, SDK and installer tooling, dependency collection and shell
activation. Pin dependencies once the solve is working; store exact lockfiles
and SBOM/redistributable notices. Avoid introducing browser/Android runtimes or
rewriting the player. Preserve existing Linux behavior and all 14 Studio presets.

## Windows x64
- Use a native Windows 10/11-compatible x64 build runner, MSVC and Windows SDK
  C++/WinRT. Compile packaging/desktop/native/windows.cpp, verify DLL bitness,
  exported ABI and dependency load. Test SMTC registration with the GTK HWND;
  confirm media flyout metadata, state, play/pause, next/previous, seek and cleanup.
  Test actual physical media keys and hardware audio on a suitable Windows host.
- Build PyInstaller onedir bundle using the conda environment; check GTK4,
  typelib, GLib/GIO, Cairo, GStreamer plugin scanner, codecs and DLL relocation.
  No end-user conda or dev environment required. Ensure scanner executable and
  plugin search paths are self-contained; exercise MP3, WAV, FLAC, Ogg, AAC where
  licensed/available. Validate WASAPI/native sink and output device changes.
- Build EXE installer via Inno and MSI via WiX. Install and uninstall each on
  a disposable runner using verify-install.ps1, then clean Windows VM without
  development software. Test upgrade, uninstall, data retention and document
  EXE/MSI switching limitations. Test native idle sleep inhibition release.
- Complete file association and authenticated per-user activation forwarding
  if requested; never allow arbitrary external commands or overwrite the user's
  library. Current desktop lock rejects secondary launches, not forwards.

## macOS (native Apple Silicon and Intel)
- Use macOS-15 arm64 and macOS-15-intel or supported native runners, verify actual
  architecture. Compile packaging/desktop/native/macos.mm with Foundation,
  MediaPlayer and IOKit. Verify dylib architecture, exported functions and signing.
  Confirm Now Playing eligibility, metadata, transport events, cleanup and native
  idle sleep assertion lifecycle on interactive macOS hosts. The GTK/GStreamer
  pipeline is not AVPlayer; validate actual OS integration, do not infer it from
  successful API calls. Fix as necessary without duplicating playback.
- Build, relocate and verify frozen .app on each architecture. Inspect otool
  dependency paths, plugin scanner, typelibs, GStreamer codecs and app bundle
  signatures. Test CoreAudio output on real hardware. Build DMG/PKG and use
  verify-install.sh on disposable runners. Install/run on clean Macs. Confirm
  minimum macOS versions, file handling, upgrade and preserved user data.
- Owner credentials required for Developer ID signing/notarization. Do not invent
  credentials or disable Gatekeeper. For a public release, sign nested code and
  app, sign installer, notarize and staple; verify Gatekeeper assessment.

## Fedora and Nuxel
- Run original unit/runtime tests with real GTK/GStreamer, conventional Fedora
  43 rpmbuild, RPM integrity checks, install and launch on clean Fedora.
- Test S10+ audio, phone calls, screen-off, lockscreen controls, Studio presets
  and battery performance. Apply OS companion only via Nuxel's own reviewed
  build/update workflow; never alter authentication or audio policy silently.
- Verify exact current call-state ABI before enabling telephony adapter. Native
  .nuxel/Flatpak distribution and Rust migration are separate unfinished work.

## Release gates
Run all workflows, inspect real logs, fix errors, rerun until green or record a
specific external blocker. No fake artifacts, skipped tests or success labels
for source-only builds. On a successful reviewed main build the gated draft workflow creates v0.3.0 and expects:
- nuxel-amp-0.3.0-windows-x64-setup.exe and .msi (MSI omits -setup)
- nuxel-amp-0.3.0-macos-arm64.dmg and .pkg
- nuxel-amp-0.3.0-macos-x86_64.dmg and .pkg
- Fedora noarch RPM and SRPM (release may include .fc43)
- SHA256SUMS.txt, dependency manifests, test logs and actual release evidence.
Use branch builds first. Create the tag only once reviewed; do not delete or
force-move existing tags or publish without authorization. The included release
workflow makes a prerelease draft, not a public release. Signing,
notarization, redistribution obligations and physical tests must be reported
separately. If CI has no interactive session, use a suitable authorized native
runner instead of disabling the runtime gate. Report exactly what succeeded,
what failed, files changed and remaining blockers. Update documentation and
compatibility matrix with measured results rather than estimates.


v0.3.0 additionally requires enqueue-only and opt-in autoplay drag/drop, dedicated fullscreen Studio with exit control, real output PCM gain/mute and mapped draw progress. Preserve the trusted Windows release gate and run release assembly on main. Optional Mac Developer ID/notary setup is documented in packaging/desktop/README.md; do not invent credentials or mark ad-hoc builds notarized.


v0.3.0 release trust gate requires trusted timestamped Windows PE signatures including Cairo/GTK4/HarfBuzz and Apple Developer ID notarization evidence for both Mac architectures. All platform jobs remain; main assembly must run and report missing credentials, never bypass. Recursive folder drops must enqueue without selection/playback; require sustained Mac PCM and mapped render cadence.


**v0.3.0 release-policy exception (owner authorized):** missing Windows public-trust credentials and missing Mac Developer ID/notarization are warnings for this version's explicitly labeled developer preview, not blockers. The main workflow still requires all four native jobs, both installer probes on each desktop target, required DLL inventory and exact installer hashes. Configured signing must still succeed; false or inconsistent trust evidence fails. The release includes release-trust-status.json and accurate release notes, and publishes a prerelease from main. Subsequent versions retain strict signing by default. No Windows/macOS security controls are modified.

Mac cadence retry keeps 5 Hz analyzed PCM and 5 FPS mapped redraw acceptance, logs both alongside packet and timer rates, and moves the 20 ms splitter before the tee. Native verification pending.

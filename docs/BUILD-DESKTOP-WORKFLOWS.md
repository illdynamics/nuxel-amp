# Nuxel Amp v0.3.3 — autonomous native release validation task

You are working in the owner's real Nuxel Amp repository for the v0.3.3 release.
Build and verify actual installers for every target in the release matrix. Do not
overwrite live-only changes; inspect git status/diff and integrate safely. Do not
claim that existing recipes prove a native build. No new version bump without
owner approval; all release artifact filenames must use the `v0.3.3` prefix
(while the internal package version remains 0.3.3).

## Release matrix

The consolidated `.github/workflows/desktop.yml` contains the build and release
jobs. The v0.3.3 release expects:

| Target | Artifact |
| --- | --- |
| Linux RPM x86_64 | `nuxel-amp-v0.3.3-linux-x86_64.rpm` |
| Linux RPM arm64 | `nuxel-amp-v0.3.3-linux-aarch64.rpm` |
| Linux DEB x86_64 | `nuxel-amp-v0.3.3-linux-amd64.deb` |
| Linux DEB arm64 | `nuxel-amp-v0.3.3-linux-arm64.deb` |
| Nuxel RPM arm64 | `nuxel-amp-v0.3.3-nuxel-aarch64.rpm` |
| Windows EXE x86_64 | `nuxel-amp-v0.3.3-windows-x64-setup.exe` |
| macOS x86_64 DMG | `nuxel-amp-v0.3.3-macos-x86_64.dmg` |
| macOS arm64 DMG | `nuxel-amp-v0.3.3-macos-arm64.dmg` |
| iOS | `nuxel-amp-v0.3.3-ios.ipa` |
| Android | `nuxel-amp-v0.3.3-android.apk` |

The Linux desktop RPM/DEB packages contain the desktop player only. The Nuxel
RPM is the mobile Fedora OS variant and also installs the optional lock-screen
companion and launcher registry helper.

## Windows x64

Use a native Windows 10/11-compatible x64 build runner, MSVC and Windows SDK
C++/WinRT. Compile `packaging/desktop/native/windows.cpp`, build the PyInstaller
onedir bundle, relocate GStreamer, build the Inno Setup EXE, and run
`packaging/windows/verify-install.ps1` on a disposable runner. Validate SMTC
registration with the GTK HWND and installed-bundle payload hashes. The v0.3.3
release gate accepts unsigned Windows artifacts only under the owner-approved
preview exception; trusted Authenticode/Artifact Signing remains an external
prerequisite.

## macOS (native Apple Silicon and Intel)

Use native macOS-15 runners for arm64 and Intel. Compile
`packaging/desktop/native/macos.mm`, build/relocate/sign the `.app`, build the
DMG, and run `packaging/macos/verify-install.sh`. The v0.3.3 release matrix uses
DMG only; PKG was removed. Developer ID signing/notarization remain external
prerequisites and the preview is ad-hoc signed until credentials are configured.

## Fedora, Nuxel and Debian

- Desktop Fedora RPMs: `packaging/nuxel-amp.spec`, built for x86_64 and aarch64.
- Nuxel mobile OS RPM: `packaging/nuxel/nuxel-amp.spec`, built for aarch64.
- Desktop DEBs: `packaging/linux/build-deb.sh`, built for amd64 and arm64.

Run unit tests, `desktop-file-validate`, `rpm -K`/`dpkg-deb` inspection and the
source-level GTK/GStreamer runtime smoke where available. Physical Nuxel device
audio, calls, screen-off, lockscreen and battery checks remain pending.

## iOS

The GTK4/GStreamer player cannot run directly on iOS. `ios/` is a native
SwiftUI/AVFoundation companion that imports and plays local audio files.
`ios/build-ipa.sh` generates the Xcode project, compiles for a generic iOS
device (`arm64`) without code signing, validates the Mach-O executable and
Info.plist version, and packages the standard `Payload/Nuxel Amp.app` layout as
`nuxel-amp-v0.3.3-ios.ipa`. A signed/App Store distribution requires Apple
Developer signing and provisioning, which are external and not configured.

## Android

The GTK4/GStreamer player cannot run directly on Android. `android/` is a native
Java companion that imports local audio through the Storage Access Framework and
plays it with the platform MediaPlayer. The workflow installs Java 17, the
Android SDK, platform 35 and build-tools 35.0.0, then runs
`android/build-apk.sh`. That script performs a Gradle release build, signs with
an ephemeral JKS developer key unless an owner keystore is supplied through
`NUXEL_ANDROID_*` variables, verifies the APK with `apksigner`, checks
`org.nuxel.amp` and the source version with `aapt`, and emits
`android-release-trust.json`. The artifact is
`nuxel-amp-v0.3.3-android.apk`.

## Release gates

Run all workflows, inspect real logs, fix errors, rerun until green or record a
specific external blocker. No fake artifacts, skipped tests or success labels for
source-only builds. On a successful reviewed main build the gated release job
creates `v0.3.3` and expects the complete matrix above plus `SHA256SUMS.txt`,
dependency manifests, test logs and release trust evidence. Use branch builds
first. Create the tag only once reviewed; do not delete or force-move existing
tags or publish without authorization. The included release workflow creates a
draft, verifies the complete asset set, then publishes it as the Latest release.

**v0.3.3 release-policy exception (owner authorized):** missing Windows
public-trust credentials, missing Mac Developer ID/notarization, the unsigned
iOS device IPA and the ephemeral Android CI developer key are warnings for this
version's explicitly labeled developer preview, not blockers. The main workflow
still requires every native build job, installer/probe check, APK
signature/metadata check, iOS IPA bundle/hash check, required DLL inventory and
exact artifact hashes. Configured signing must still succeed; false or
inconsistent trust evidence fails. The release includes release-trust-status.json
and accurate release notes, and publishes v0.3.3 as the Latest release from main.
Subsequent versions retain strict signing by default. No
Windows/macOS/Android/iOS security controls are modified.

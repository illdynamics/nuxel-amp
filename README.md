<p align="center">
  <img src="assets/org.nuxel.Amp.png" alt="Nuxel Amp logo" width="192">
</p>

# Nuxel Amp v0.3.3 — Cross-platform developer preview

Native GTK4 classic-cyan audio player for Fedora desktop Linux, the Nuxel mobile
Fedora OS, Windows and macOS, with a native SwiftUI iOS device build and a
native Android companion target. This preview retains Python/PyGObject with
native GTK/GStreamer on the desktop; Rust migration is **not completed** because
this build environment has no Rust toolchain. There is no PWA/browser runtime;
the desktop matrix keeps no Android/iOS userspace dependency, and the mobile
artifacts are self-contained native platform shells.

## v0.3.3 release matrix

| Platform | Architecture | Artifact |
| --- | --- | --- |
| Linux RPM (desktop) | x86_64 | `nuxel-amp-v0.3.3-linux-x86_64.rpm` |
| Linux RPM (desktop) | arm64 | `nuxel-amp-v0.3.3-linux-aarch64.rpm` |
| Linux DEB (desktop) | x86_64 | `nuxel-amp-v0.3.3-linux-amd64.deb` |
| Linux DEB (desktop) | arm64 | `nuxel-amp-v0.3.3-linux-arm64.deb` |
| Nuxel RPM (mobile Fedora OS) | arm64 | `nuxel-amp-v0.3.3-nuxel-aarch64.rpm` |
| Windows EXE | x86_64 | `nuxel-amp-v0.3.3-windows-x64-setup.exe` |
| macOS DMG | x86_64 | `nuxel-amp-v0.3.3-macos-x86_64.dmg` |
| macOS DMG | arm64 | `nuxel-amp-v0.3.3-macos-arm64.dmg` |
| iOS | arm64 device IPA | `nuxel-amp-v0.3.3-ios.ipa` |
| Android | arm64 / x86_64 / x86 APK | `nuxel-amp-v0.3.3-android.apk` |

Linux desktop RPM/DEB packages contain the desktop player only. The Nuxel RPM
additionally installs the optional Nuxel Home lock-screen companion files and the
launcher registry helper for the Nuxel mobile Fedora OS. The iOS target is a
real unsigned device IPA (a standard `Payload/Nuxel Amp.app` container compiled
for `iphoneos`); installing it on a stock iPhone requires an Apple Developer
signing identity and sideloading tooling, which are not configured in this
repository. The Android APK is signed with an ephemeral CI developer key so it
installs directly; it is not a Play Store or production-signed build.

## Install

Fedora desktop x86_64:
```bash
sudo dnf install ./nuxel-amp-v0.3.3-linux-x86_64.rpm
nuxel-amp
```

Fedora desktop arm64:
```bash
sudo dnf install ./nuxel-amp-v0.3.3-linux-aarch64.rpm
nuxel-amp
```

Debian/Ubuntu desktop:
```bash
sudo apt install ./nuxel-amp-v0.3.3-linux-amd64.deb   # x86_64
sudo apt install ./nuxel-amp-v0.3.3-linux-arm64.deb   # arm64
nuxel-amp
```

Nuxel mobile Fedora OS (arm64):
```bash
sudo dnf install ./nuxel-amp-v0.3.3-nuxel-aarch64.rpm
nuxel-amp
```

Windows: download `nuxel-amp-v0.3.3-windows-x64-setup.exe`, run it, and accept
the administrator elevation. The player installs per-machine; no Conda/GTK
runtime is required on the target machine.

macOS: open the matching `nuxel-amp-v0.3.3-macos-<arch>.dmg` and drag
`Nuxel Amp.app` to Applications. The v0.3.3 preview is ad-hoc signed; Gatekeeper
may require the owner to review the unsigned status.

iOS: `nuxel-amp-v0.3.3-ios.ipa` is a device IPA compiled for arm64. The
SwiftUI/AVFoundation app imports local audio through the system file importer
and plays it with `AVPlayer`. It is unsigned by default: install it through an
Apple Developer signing/sideloading flow or rebuild `ios/build-ipa.sh` with
your signing team configured.

Android: install `nuxel-amp-v0.3.3-android.apk` (Android 7.0/API 24 or newer).
The app imports local audio through the system document picker and plays it with
the platform MediaPlayer. Allow installs from the file manager or browser used
to download the APK; the CI developer key is not a Play Store signing identity.

Nuxel only, optional launcher registration:
```bash
python3 /usr/share/nuxel-amp/register-nuxel-launcher.py
sudo python3 /usr/share/nuxel-amp/register-nuxel-launcher.py --apply
```
Only apply if the dry run identifies the expected launcher registry. This does
not modify the security registry or audio policy. If a previous release was
registered, the existing registration remains usable.

## What changed in v0.3.3

- The iOS target now builds a real unsigned device IPA
  (`nuxel-amp-v0.3.3-ios.ipa`) from the native SwiftUI/AVFoundation app instead
  of the simulator-only zip preview.
- Added `ios/build-ipa.sh`, which generates the Xcode project, compiles for a
  generic iOS device (`arm64`), validates the Mach-O executable and Info.plist
  version, and packages the standard `Payload/Nuxel Amp.app` layout.
- The GitHub Actions iOS job builds and uploads the device IPA, and
  `packaging/verify-release.py` now requires the IPA, bundle id `org.nuxel.Amp`,
  the source version and a matching SHA-256 hash before publication.
- Version metadata, tests, AppStream metadata, changelog and documentation are
  bumped to v0.3.3.
- The v0.3.3 owner-approved unsigned-preview exception covers the still-unsigned
  Windows, macOS and iOS artifacts and the ephemeral CI Android key while all
  native build, install, signature, hash and artifact gates still run.

The v0.3.2 baseline remains: native Android APK target, signed-and-verified
Gradle release build, and Android release trust evidence. The v0.3.1 baseline
remains: nine-target matrix groundwork, Debian and iOS packaging, split
desktop/Nuxel Linux RPMs, EXE-only Windows and DMG-only macOS artifacts, and
`v`-prefixed release filenames.

## Feature summary

- Shared GTK4 playback engine, ten-band equalizer, stereo balance, playlist,
  metadata scan, SQLite library, MPRIS (Linux) and 14 Visualizer Studio presets.
- Drag local audio files, playlists or entire folders to append compatible
  tracks in deterministic order. Folders are scanned recursively off the GTK
  thread; symlink directories and unsupported files are skipped. Dropping does
  not change selection or playback.
- Mac visualizers use clocked 20 ms PCM chunks, a shorter main audio queue, and
  bounded-resolution cached Studio rasterization. Native tests require at least
  5 analyzed frames and 5 mapped draws per second over five seconds.
- Windows SMTC and macOS Now Playing native bridge sources publish track, status
  and position and queue transport commands for the GTK main thread.
- Optional native system-idle sleep prevention while playing (Windows/macOS);
  display sleep is not inhibited. Linux MPRIS and suspend policy remain intact.
- F11 toggles fullscreen Studio, Escape exits, Ctrl+F11 opens windowed Studio.
- All fourteen Studio presets, five compact modes, DSP, library and Nuxel
  lock-screen companion (Nuxel RPM only) are preserved.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

Build desktop RPMs on Fedora using the included specs:
```bash
mkdir -p ~/rpmbuild/{SOURCES,SPECS}
cp nuxel-amp-0.3.3.tar.gz ~/rpmbuild/SOURCES/
cp packaging/nuxel-amp.spec ~/rpmbuild/SPECS/
rpmbuild -ba ~/rpmbuild/SPECS/nuxel-amp.spec
```

Build a desktop DEB on Debian/Ubuntu:
```bash
ARCH=amd64 bash packaging/linux/build-deb.sh   # or ARCH=arm64
```

Build the Android APK (Android SDK command-line tools and Java 17+ required):
```bash
export ANDROID_SDK_ROOT="$HOME/Android/Sdk"   # or your SDK location
bash android/build-apk.sh
# unsigned-by-default manual Gradle build:
android/gradlew -p android assembleRelease
```

Build the unsigned iOS device IPA on macOS:
```bash
brew install xcodegen
bash ios/build-ipa.sh
```
`ios/build-ipa.sh` produces `artifacts/nuxel-amp-v0.3.3-ios.ipa` plus
`ios-release-trust.json` and `SHA256SUMS-ios.txt`. To produce a signed IPA,
remove the `CODE_SIGNING_ALLOWED=NO`/`CODE_SIGNING_REQUIRED=NO`/
`CODE_SIGN_IDENTITY=""` overrides in that script and provide your Apple
Developer team, provisioning profile, and signing identity.

## GitHub Actions

Push this source tree (including `.github/workflows/`) to the repository.
Pull requests run all ten build jobs and upload native artifacts when they
succeed. The green merged `main` build verifies the complete release matrix,
creates the immutable `v0.3.3` tag, and publishes it as the non-prerelease
Latest release only if every required job and artifact gate passes. A manual/tag rerun cannot move an
existing tag or overwrite an existing release.

The workflow includes:
- Fedora 43 RPM jobs for x86_64 and arm64 with unit tests, a private-session
  D-Bus/Xvfb GTK/GStreamer smoke test, `desktop-file-validate`, `rpmbuild`,
  `rpm -K` integrity checks and checksums.
- Ubuntu DEB jobs for amd64 and arm64 with unit tests, `dpkg-deb` package
  inspection and checksums.
- A Nuxel RPM arm64 job using the Nuxel-specific spec.
- A Windows x64 job that compiles the native SMTC bridge, builds the Inno Setup
  EXE, installs/probes it on a disposable runner, and emits PE trust evidence.
- macOS arm64 and Intel jobs that compile the native Now Playing bridge, build
  and verify a DMG, and emit notarization/Gatekeeper evidence when configured.
- An iOS job that generates and builds the SwiftUI/AVFoundation device app and
  packages it as an unsigned device IPA with Mach-O, bundle-id, version and
  checksum validation.
- An Android job that installs the Android SDK, builds the Gradle release APK,
  signs it with an ephemeral CI key, verifies it with `apksigner`, checks the
  package/version metadata and emits Android trust evidence.

## Signing and trust

No public signing credentials are stored in this repository. Development
artifacts remain available without them. Windows Authenticode/Artifact Signing,
macOS Developer ID/notarization, iOS device signing and a stable Android release
key are external prerequisites. The v0.3.3 preview exception reports missing
public identities, the unsigned iOS device IPA and the ephemeral Android CI key
as warnings while still requiring every build, installer probe, signature
verification, payload hash and artifact integrity check. No security controls are
disabled. See
[Windows signing setup](packaging/desktop/README.md#windows-release-signing) and
[macOS signing setup](packaging/desktop/README.md#macos-release-signing).

## Still open

Rust/Cargo/Meson conversion, exact visual comparison, physical Android/iOS
phone and desktop hardware tests, screen-off/suspend behavior, signed native
`.nuxel`, signed iOS device builds, Play Store production signing, Flatpak build,
album artwork cache, event-driven filesystem monitoring, interchangeable skins,
radio streaming, startup voiceover and performance measurements. No performance target or physical-device outcome is
asserted as measured.

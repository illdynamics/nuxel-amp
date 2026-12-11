# Nuxel Amp v0.3.3 — build report

## v0.3.3 iOS device IPA target

v0.3.3 replaces the previous iOS simulator zip with a real unsigned device IPA.
The GTK4/GStreamer desktop player cannot run on iOS, so `ios/` remains the
native SwiftUI/AVFoundation companion that imports local audio with the system
file importer and plays it with `AVPlayer`.

`ios/build-ipa.sh` reads the version from `nuxelamp/__init__.py`, generates the
Xcode project with XcodeGen, compiles for a generic iOS device (`arm64`) with
`CODE_SIGNING_ALLOWED=NO`, validates the Info.plist version and the Mach-O
executable, and packages the standard `Payload/Nuxel Amp.app` layout into
`artifacts/nuxel-amp-v0.3.3-ios.ipa`. It emits `ios-release-trust.json` with
`Format: unsigned-device-ipa`, `PackageName: org.nuxel.Amp`, `Signed: false`,
and the IPA SHA-256, plus `SHA256SUMS-ios.txt`.

The GitHub Actions `ios` job now runs `bash ios/build-ipa.sh` on `macos-15` and
uploads `nuxel-amp-ios`. `packaging/verify-release.py` requires
`nuxel-amp-v0.3.3-ios.ipa`, bundle id `org.nuxel.Amp`, source version 0.3.3, the
`unsigned-device-ipa` format and a matching SHA-256 hash before release
publication. The iOS IPA is unsigned and therefore remains under the
owner-approved v0.3.3 developer-preview exception; normal device installation
still requires an Apple Developer signing identity.

Local validation: Python unit tests and shell syntax checks pass; the device IPA
itself is built and verified by the macOS GitHub Actions runner after the feature
branch is pushed.

The v0.3.3 release matrix still includes the native Android companion
(`nuxel-amp-v0.3.3-android.apk`) from the v0.3.2 workflow, so the complete
validated matrix is ten artifacts: nine desktop/Nuxel artifacts plus the iOS
device IPA and the Android APK.

## Historical v0.3.2 report — Android APK target


v0.3.2 adds a native Android companion target under `android/`. The GTK4/
GStreamer desktop player cannot run on Android, so the Android app is a
dependency-free Java shell that imports local audio through the Storage Access
Framework and plays it with the platform MediaPlayer.

The complete APK build process is `android/build-apk.sh`: it reads the version
from `nuxelamp/__init__.py`, generates an ephemeral JKS developer key (or uses an
owner-provided keystore through `NUXEL_ANDROID_*` environment variables), runs
the Gradle release build, copies the APK into `artifacts/`, verifies it with
`apksigner`, checks package/version metadata with `aapt dump badging`, and emits
`android-release-trust.json` plus `SHA256SUMS-android.txt`.

The GitHub Actions matrix now has ten explicit jobs; the new `android` job
installs Java 17 and the Android SDK, builds the APK, and uploads the artifact.
`packaging/verify-release.py` requires
`nuxel-amp-v0.3.2-android.apk`, package `org.nuxel.amp`, source version 0.3.2, a
signed APK and a matching SHA-256 hash before release publication. All version
metadata, tests, AppStream metadata, iOS metadata and current documentation were
bumped to 0.3.2.

Local validation: Gradle 8.9 / Android Gradle Plugin 8.7.3 with compileSdk 35
and build-tools 35.0.0 built, signed and verified the APK; GitHub Actions
validation is performed after the feature branch is pushed.

## Historical v0.3.1 report

### v0.3.1 release-matrix expansion

v0.3.1 expands the release workflow from four targets to nine explicit release
jobs: Linux desktop RPM x86_64/arm64, Linux desktop DEB x86_64/arm64, Nuxel RPM
arm64, Windows EXE x86_64, macOS DMG x86_64/arm64, and an unsigned iOS simulator
preview. Debian packaging (`packaging/linux/build-deb.sh`) and a native
SwiftUI/AVFoundation iOS companion (`ios/`) were added. Desktop Linux packaging
is now split from the Nuxel mobile OS packaging: `packaging/nuxel-amp.spec`
produces desktop RPMs, while `packaging/nuxel/nuxel-amp.spec` produces
`nuxel-amp-nuxel` with the optional lock-screen companion and launcher helper.
Windows release is EXE-only and macOS release is DMG-only for this matrix.
All version metadata, tests, AppStream metadata and docs were bumped to 0.3.1.
No signing credentials are configured, so Windows/macOS/iOS artifacts remain
unsigned developer previews under the owner-approved v0.3.1 exception.

## Historical v0.3.0 report


Verified v0.2.9 PR run 46998551989 at c5fde4d: all four native jobs passed; release correctly skipped on PR. Main v0.2.8 run 46996730219 passed all four jobs but release trust gate failed because no trusted Windows signing provider was configured. Owner reports Windows blocking cairo.dll and gtk-4-1.dll; this is consistent with the earlier HarfBuzz publisher-trust failure. Owner reports Mac visualizer moving only every few seconds and real playlist drops autoplaying. Changes: clocked fixed-size PCM chunks and bounded raster rendering; FIFO recursive enqueue worker with no autoplay path; installed bundle trust gate explicitly includes those DLLs and accepted notarization/installation evidence for both Mac architectures. Native tests now check sustained cadence and recursive enqueue; no local builds. External owner-provisioned public signing credentials, signed native CI, and physical protected-PC/Mac retests remain blockers. No claim that these have passed.

## Historical report
# Nuxel Amp v0.2.9 — build report

Verified baseline e57c8d2, run 46994313091: all four native CI platform jobs passed; release intentionally skipped on PR. Owner reported frozen Mac visuals and ineffective volume on real hardware. GStreamer applies the audio-filter best-effort unless FORCE_FILTERS is set; old flags enabled only audio. Explicit forced DSP/master gain and streaming PCM capture, fullscreen Studio, enqueue-first drops and actual sample-level gain/mapped-render tests implemented. Optional main-only Developer ID signing, notarization and Gatekeeper verification use an ephemeral keychain. Native v0.2.9 validation pending; no local builds. Existing trusted Windows signing requirement remains. Physical playback/visuals and signed Mac build require verification; owner credentials are not supplied.

## Historical report
# Nuxel Amp v0.2.8 — build report

v0.2.7 unified run 46975695821: Fedora and Windows passed, both macOS targets failed after PKG installation with permission denied. The macOS visualizer depended on a GStreamer spectrum message type not reliably boxed by PyGObject. v0.2.8 uses PCM FFT and independent timer, adds drag/drop and fullscreen, and tightens live UI smoke checks. PKG payload permissions and Mach-O relocation fixed in source. No local builds performed; native verification pending. Windows trusted signing and physical audio/media keys, Nuxel hardware, Apple notarization and redistribution review remain open.

## Historical report
# Nuxel Amp v0.2.7 — build report

Base: supplied v0.2.6 GitHub-ready ZIP, not the live repository. Merge live-only
changes first. All 14 Studio presets, compact visualizer, GStreamer engine,
MPRIS and Nuxel companion patch preserved. Linux startup does not load native
Windows/macOS bridges. Desktop native source adds SMTC (C++/WinRT HWND interop),
Now Playing (Objective-C++ MediaPlayer), bounded command queue, track metadata
and timeline, idle sleep prevention (Windows ES_SYSTEM_REQUIRED / macOS IOPM),
and per-user data lock. Secondary launch is rejected; activation forwarding
and file associations are still pending. Native bridges are candidate source,
not compiled or verified in this environment. Native application startup can
continue if a bridge fails; native CI probes deliberately require it.

Added Windows and dual-architecture macOS CI, installed EXE/MSI/DMG/PKG probes,
version-checked draft release assembly and agent validation prompt. Existing
Fedora workflow retains conventional rpmbuild and adds reusable invocation.
All workflow/installer scripts require actual execution. No native EXE/MSI,
DMG/PKG, signed builds or Apple notarization produced here. No Windows/macOS
SDK, native runner access or signing credentials in this environment. No live
GitHub repository changes made. No claim of complete cross-platform support.

Validation: 42 Python unit tests passed (including 4 new native bridge logic and
file lock tests); Python syntax, shell syntax, XML/YAML parsing; native C++ and
Objective-C++ sources not compiled. RPM built with existing portable builder,
not conventional rpmbuild; 41/41 entries independently extracted with libarchive and matched byte-for-byte; RPM header and compressed/uncompressed payload SHA256 verified.
Actual DNF install, GTK/GStreamer runtime, native audio, hardware media keys,
physical Nuxel screen-off and lock-screen validation remain pending.

The requested native installers can only be delivered after native workflow
execution. Public distribution also needs dependency/license review, actual
platform compatibility and signing. Flatpak, signed .nuxel, Rust migration,
advanced library features and other historical roadmap items not completed.

## Live GitHub CI follow-up (2026-12-02)

Branch `fix/v0.2.7-native-ci`, baseline `5cb10d5`: Fedora run 46968490288 passed. Desktop run 46968490362 failed: Windows frozen probe timed out at 90 s; both macOS probes reached end of 12 s WAV before PCM evidence. Clocked 90 s fixture, bounded phase waits, progress reporting and consolidated four-platform workflow added. The new commit requires CI verification. macOS CI now requires actual installation rather than payload-only expansion. No local builds performed for this follow-up. Public signing and physical hardware tests remain open.

## Unified run 46971546599 follow-up

Commit 5743714: Fedora and Windows passed, Intel macOS failed after DMG verification when PKG Installer returned success but `/Applications/Nuxel Amp.app` was absent. ARM64 job was cancelled. The probable cause is default PKG bundle relocation to a registered build/DMG copy. Set explicit non-relocatable component metadata, verify payload/receipt and installed executable, isolate system installer environment, and include installer evidence in the draft. These changes are not yet native-verified. No local builds, tag movement, public release, or test bypass performed.

## v0.2.8 packaging follow-up

Runs 46980810602 and 46980821388 at 4dd49ee: Fedora passed; Windows failed PowerShell parsing because a replacement inserted a duplicate script into the regex; ARM64 failed resolving @rpath/libcurl.4.dylib; Intel failed sealing the app with unsigned libavdevice.63.dylib. Repaired script, added parser gate, limited omission to optional curl network plugin when ABI alias missing, improved exact install-ID dependency lookup and explicit nested Mach-O signature verification. Native retest pending. No local builds, test bypasses, signing credentials or release tag movement.

## v0.2.8 Mac runtime retry

Runs 46987071179 and 46987080070 at 5b4e884: Windows/Fedora succeeded both times; Intel PR succeeded and Intel push signed 589 Mach-O files then timed out in live Studio PCM/phase after fullscreen. ARM64 cancelled on both; logs unavailable, cause unverified. Mac Studio now opens without an automatic Space switch; explicit F11/Fullscreen stays available and tested. Default Cairo renderer with override, clocked PCM tap, monotonic live frame count and non-reentrant GTK-loop probe exercise actual live compact and fullscreen Studio data. Single PR matrix avoids duplicate native runners; no runtime or installer gate removed. Main/tag release requires all four jobs. Version remains 0.2.8; fresh CI pending.

## Windows 0xc0e90002 follow-up

Owner reported HarfBuzz Bad Image on both MSI and EXE on a protected Windows PC. Earlier Windows Security popup and code are consistent with application-control trust rejection; exact affected-machine Code Integrity events remain uncollected. Existing hosted CI has no proven trusted signing identity. Added Azure Artifact Signing preparation, full PE signing inventory, installed byte/signature verification, and fail-closed release trust gate. Signing identity provisioning and protected PC retest remain external blockers; no local builds or security changes. The existing macOS/Fedora recipes are unchanged.

## Mac cadence retry and release policy

Run 47003685198 at 808a083: Windows/Fedora succeeded; both Mac frozen runtime probes failed PCM analysis below 5 Hz. Slider geometry warnings are separate. Move fixed-duration splitter before tee; unsynchronize the visual appsink and bound main queue to 80 ms, let GTK select native renderer, fix slider margins, avoid repeated Studio layout changes, and log separate PCM packet/UI timer/analysis/draw rates. The existing sustained 5 Hz/5 FPS gate remains. Native retest pending.

**v0.3.0 release-policy exception (owner authorized):** missing Windows public-trust credentials and missing Mac Developer ID/notarization are warnings for this version's explicitly labeled developer preview, not blockers. The main workflow still requires all four native jobs, both installer probes on each desktop target, required DLL inventory and exact installer hashes. Configured signing must still succeed; false or inconsistent trust evidence fails. The release includes release-trust-status.json and accurate release notes, and publishes a prerelease from main. Subsequent versions retain strict signing by default. No Windows/macOS security controls are modified.

## Latest Mac retry

Latest retry 47006382824: ARM64 delivered 49.81 PCM packets/s but GTK timer/analysis ran at 0.43 Hz and actual draws at 0.21 FPS. Intel timed out registering MediaPlayer. Keep audio splitter before tee; move Mac GStreamer position/duration queries to generation-guarded cache worker and MediaPlayer registration, publication and sleep assertions to bounded serial worker with retry/ack and actual error reporting. GTK reads snapshots, dispatches controls and draws without native IPC; restore Cairo window renderer default, shrink raster to 720×405, avoid hidden player redraw/layout work. Require actual ≥5 Hz analysis and ≥5 FPS mapped redraws over five seconds after fullscreen settles; native MediaPlayer registration/publication remains required. Worker regression tests added. Native CI and physical retest pending. Main-only release assembly verifies all four targets, then creates the tag on the validated main commit, stages a draft, verifies uploaded asset manifest and publishes; interrupted drafts on that same commit may resume. No existing v0.3.0 tag/release found at inspection. Owner-approved unsigned v0.3.0 preview exception remains; OS trust issues are not fixed.

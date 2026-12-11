# Desktop, iOS and Android build guide — 0.3.3

**Status: v0.3.3 iOS device IPA addition.** The unified workflow builds Linux RPM/DEB, Windows EXE, macOS DMG, a real unsigned iOS device IPA and a signed Android APK. No public signing, Play Store signing, iOS device signing or hardware validation is claimed.

## Common source

One application (`nuxelamp/`) and one version (`nuxelamp/__init__.py`). No fork or
web runtime. GTK4 uses its Win32/Quartz backends, GStreamer selects available
system audio sinks (WASAPI/CoreAudio where available). Do not require PipeWire,
D-Bus, the Nuxel bridge, or the Nuxel companion patch on these platforms.

Conda-forge has platform builds of GTK4, PyGObject, GStreamer and plugin sets.
Use Miniforge/conda on the build machine, not on end-user systems. The supplied
`environment.yml` is an initial solver input, not a tested lockfile. Resolve and
record exact dependencies on each architecture; verify codec plugin availability.
References: https://pygobject.gnome.org/getting_started.html ;
https://pyinstaller.org/en/stable/hooks-config.html ;
https://anaconda.org/conda-forge/gtk4 ;
https://anaconda.org/conda-forge/pygobject ;
https://anaconda.org/conda-forge/gstreamer .

From repository root, with the native conda installation:

```
conda env create -f packaging/desktop/environment.yml
conda activate nuxel-amp-build
python -m unittest discover -s tests -v
python -m nuxelamp.app
```

GTK4 and GStreamer are required even for source-mode startup. Source mode may
need a configured native GI/GStreamer search path for the chosen environment.
The frozen PyInstaller build should collect all installed GStreamer plugins and
GTK4 typelibs through GI hooks; verify this with the frozen executable rather than
assuming that the build alone proves it. If needed, add native hook paths for
plugin scanner, typelibs, GTK resources, and shared libraries. Do not copy entire
build-tool environments into installers. Include all redistributable notices and
corresponding source/license obligations for bundled dependencies before release.

## Windows (x86-64, Windows 10/11 target)

Install Inno Setup 6 (ISCC), WiX CLI 5+, Visual Studio C++ build tools and Windows SDK with C++/WinRT headers. Run in an x64 MSVC developer environment. From the
activated conda environment, in PowerShell:

```
powershell -NoProfile -File packaging/windows/build.ps1 -Iscc 'C:\Program Files (x86)\Inno Setup 6\ISCC.exe' -Wix wix.exe
```

Outputs if the build succeeds:
- `dist/Nuxel Amp/Nuxel Amp.exe` plus its `_internal` runtime (not a standalone single-file executable).
- `artifacts/nuxel-amp-v0.3.3-windows-x64-setup.exe` (Inno installer).

The EXE installs per-machine and requires administration at install time, not
runtime. Application settings are under `%LOCALAPPDATA%\Nuxel Amp`. Uninstall
should not delete user playlists/settings.
Authenticode signing is not configured. Test on a clean Windows machine without
Conda/GTK/GStreamer or developer tools installed before publication.

## macOS (separate arm64 and Intel builds)

Use native Apple Silicon or Intel runners and Xcode command line tools. Build
from each matching activated native conda environment:

```
bash packaging/macos/build.sh
```

Outputs if the build succeeds:
- `dist/Nuxel Amp.app` (native bundle; keep contents intact).
- `artifacts/nuxel-amp-v0.3.3-macos-<arch>.dmg` (drag app to Applications).

The app stores user data in `~/Library/Application Support/Nuxel Amp`. The build
script verifies ad-hoc app signing, not Developer ID or notarization. Public
release requires signing nested code, signing the DMG, notarizing and
stapling as appropriate, with owner-provided Apple credentials. Do not instruct users to
turn off Gatekeeper. Do not claim compatibility with older macOS releases until
build dependency deployment targets and actual runtime are tested.

## Features and lifecycle

- Shared playback, EQ, stereo balance, playlist, metadata scan and 14 Studio presets.
- Native desktop title bar on Windows/macOS only. Minimize keeps playback alive;
  closing quits, preventing a hidden process that cannot be raised via MPRIS.
- Focused media-key handling where GTK delivers the key event; Windows SMTC and macOS Now Playing native bridges are implemented in source, pending compilation and OS-level validation. Playback-only idle sleep prevention uses the native APIs. Per-user locking prevents concurrent writers; file associations and forwarding to an existing instance remain pending.
- Linux retains existing MPRIS and optional Nuxel OS companion, unchanged presets.
- Desktop data are separate from Linux and there is no cross-OS library sync.
- `--self-test REPORT` on the frozen executable runs the isolated WAV/GTK/spectrum/
  waveform/Studio lifecycle probe with a fake sink. It does not prove actual speaker
  playback, MP3/AAC/FLAC decoder support, install/uninstall, signing or native media keys.
- Multiple desktop instances using the same data directory are rejected; forwarding activation remains pending.
- CI installs and probes each installer independently with build environment paths removed. These are candidate gates, not evidence that native tests passed.
- The main workflow creates the version tag and publishes a Latest release only after the complete native matrix validates; signing and public trust still require release-owner review.

### v0.2.8 installer validation

Run 46971546599 passed Windows and Fedora, failed Intel PKG destination verification after passing the DMG stage, and cancelled ARM64. PKG component metadata now disables relocation and checks the actual installation path. The unified CI creates the version tag and unsigned draft only after the merged main run passes; existing tags and releases remain untouched. Native hardware and signing validation remain separate.


## v0.2.8 controls and Windows trust

Drop local music files on the playlist to append and play. F11 toggles fullscreen, Ctrl+F11 opens Studio, Escape exits. Native tests must observe live PCM FFT and Studio state, not synthetic draw inputs.

Windows unsigned bundles may fail Smart App Control. For an owner-provisioned trusted code signing certificate in the build runner's CurrentUser/My certificate store, set AMP_SIGN_THUMBPRINT to its 40-hex thumbprint (GitHub repository variable on main). A thumbprint alone does not provision a private key. The build signs and verifies untrusted DLL/PYD/EXE files, the Inno installer and uninstaller, then emits a binary hash/signature manifest. The default hosted runner has no such certificate and emits an unsigned-preview notice. Use a properly authorized signing runner or signing service and validate actual Windows application control; do not disable security controls.

### v0.2.8 packaging retry

Windows runs a parser gate before provisioning build dependencies. macOS signs every Mach-O leaf and nested bundle before sealing the outer application and verifies dylib aliases; the optional curl network-transfer plugin may be omitted when its ABI dependency is absent (local files remain supported). Required local playback and installed-bundle probes are unchanged. Latest fixes require native verification.

### Mac runtime retry

The Mac Studio opens immediately in its existing window, rather than automatically changing Spaces. Press its Fullscreen button or F11 to enter/exit native fullscreen. The default GTK renderer on macOS is Cairo, unless an explicit GSK_RENDERER is set. The native Mac smoke gate checks clocked real PCM before Studio, after mapping Studio, and after actual native fullscreen entry, then verifies all 14 distinct preset renderings and exits fullscreen before transport checks. It runs via scheduled GLib callbacks, not a nested event loop. Intel passed the earlier PR run but failed the push run at fullscreen animation; ARM64 was cancelled (no logs accessible). PRs and main/tag pushes retain all four jobs; duplicate feature-branch push runs are omitted.

## Windows release signing

For publicly trusted signing, create an Azure Artifact Signing Public Trust account/profile with completed identity validation. Set up an Entra application with federated GitHub OIDC credential for `repo:illdynamics/nuxel-amp:ref:refs/heads/main`, audience `api://AzureADTokenExchange`, and grant it Artifact Signing Certificate Profile Signer access to the profile. In repository Settings → Secrets and variables → Actions → Variables configure `AMP_AZURE_CLIENT_ID`, `AMP_AZURE_TENANT_ID`, `AMP_AZURE_SUBSCRIPTION_ID`, `AMP_AZURE_ENDPOINT`, `AMP_AZURE_ACCOUNT`, `AMP_AZURE_PROFILE`. Use the endpoint for the account region. Do not configure AMP_SIGN_THUMBPRINT simultaneously. Alternatively an authorized runner can provide a publicly trusted signing certificate and private key in CurrentUser/My with AMP_SIGN_THUMBPRINT. Never send private keys in chat or commit them. The hosted runner uses OIDC and pinned Microsoft client/SDK packages only when the Azure endpoint variable is set; no signing credentials are used on PRs. All unsigned development builds still run their tests and upload CI artifacts, but the main/tag release gate fails before tagging if the Windows trust evidence is incomplete. Test on a clean Windows 11 host with Smart App Control enabled before public distribution. A valid signature does not override an enterprise deny policy. See https://learn.microsoft.com/en-us/azure/artifact-signing/how-to-signing-integrations and https://learn.microsoft.com/en-us/windows/apps/develop/smart-app-control/code-signing-for-smart-app-control.

Affected PC read-only diagnosis: `Get-AuthenticodeSignature -LiteralPath 'C:\Program Files\Nuxel Amp\_internal\harfbuzz.dll'` and `Get-WinEvent -FilterHashtable @{LogName='Microsoft-Windows-CodeIntegrity/Operational'; Id=3077,3033,3089} -MaxEvents 30`. Compare the installed DLL SHA256 with windows-binary-trust.json. Do not disable application control.


## v0.2.9 controls and runtime verification
F11 / Fullscreen visuals opens only Studio; move/tap to show controls and × Exit fullscreen returns to player. Visualizer / Ctrl+F11 opens windowed Studio. Dropping files appends without selecting or playing, unless the MENU select/autoplay option is enabled. Forced DSP and a dedicated software volume element apply gain regardless of native audio sink; actual output samples verify 100%, 25%, mute and restored 80% levels in CI. Native mapped draw counts verify animation; physical Mac audio/visuals still need retest.

## macOS release signing
Default PR and unconfigured main builds remain ad-hoc signed developer previews. For Gatekeeper acceptance, enroll in the Apple Developer Program and export the Developer ID Application and Developer ID Installer certificates with their private keys as password-protected PKCS#12 files. Set repository Actions variable AMP_MACOS_SIGNING to true only after configuring these Actions secrets:

| Secret | Value |
| --- | --- |
| AMP_MACOS_APP_P12 | Base64-encoded Developer ID Application P12 |
| AMP_MACOS_APP_P12_PASSWORD | App P12 password |
| AMP_MACOS_INSTALLER_P12 | Base64-encoded Developer ID Installer P12 |
| AMP_MACOS_INSTALLER_P12_PASSWORD | Installer P12 password |
| AMP_MACOS_APP_IDENTITY | Full Developer ID Application identity |
| AMP_MACOS_INSTALLER_IDENTITY | Full Developer ID Installer identity |
| AMP_MACOS_APPLE_ID | Apple ID for notarization |
| AMP_MACOS_TEAM_ID | Apple developer team ID |
| AMP_MACOS_NOTARY_PASSWORD | App-specific notarization password |

Never commit credentials or post them in chat. The main release runner imports both identities into a temporary keychain, signs nested Mach-O code and the outer app with hardened runtime, notarizes/staples the app, signs/notarizes/staples the app and DMG, checks installed-app Gatekeeper assessment and emits per-architecture status evidence. It fails if enabled credentials or notarization fail; if not configured, it emits a clear ad-hoc status instead. No disabling Gatekeeper, removing quarantine or broad library-validation exemptions in the build. Signed mode requires a native test with actual owner credentials. Apple guide: https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution . Windows trusted release gate remains unchanged.

## v0.3.3 iOS device IPA

The iOS companion now produces a real unsigned device IPA. On macOS with
XcodeGen installed, run:

```bash
brew install xcodegen
bash ios/build-ipa.sh
```

`ios/build-ipa.sh` compiles for `generic/platform=iOS` (`arm64`) without code
signing, validates the Mach-O executable and Info.plist version, and packages
`Payload/Nuxel Amp.app` into `artifacts/nuxel-amp-v0.3.3-ios.ipa` plus
`ios-release-trust.json` and `SHA256SUMS-ios.txt`. The IPA is unsigned, so
normal device installation requires an Apple Developer signing identity. To sign,
remove the `CODE_SIGNING_ALLOWED=NO`/`CODE_SIGNING_REQUIRED=NO`/
`CODE_SIGN_IDENTITY=""` overrides and supply your signing team, provisioning
profile and identity.

## v0.3.2 Android and release changes (historical)

A native Android companion now lives in `android/`. It is a dependency-free
Java app that imports local audio through the Storage Access Framework and plays
it with the platform MediaPlayer. From the repository root:

```bash
export ANDROID_SDK_ROOT="$HOME/Android/Sdk"
export JAVA_HOME=/path/to/jdk-17-or-newer
bash android/build-apk.sh
```

The script builds a release APK with the checked-in Gradle wrapper, signs it
with an ephemeral JKS CI developer key unless `NUXEL_ANDROID_KEYSTORE` plus the
matching `NUXEL_ANDROID_STORE_PASSWORD`, `NUXEL_ANDROID_KEY_PASSWORD` and
`NUXEL_ANDROID_KEY_ALIAS` variables are supplied, verifies it with `apksigner`,
checks `org.nuxel.amp` and the source version with `aapt`, and writes
`artifacts/nuxel-amp-v0.3.3-android.apk` plus `android-release-trust.json` and
`SHA256SUMS-android.txt`. The CI key installs directly on a device but is not a
Play Store or production signing identity.


Drops always enqueue, including recursive directories; the old select/autoplay setting is removed. Mac uses paced 20 ms audio buffers and a bounded raster surface to reduce expensive Retina vector rendering; native tests require sustained cadence. All PE payloads including cairo.dll, gtk-4-1.dll and harfbuzz.dll must carry portable trusted timestamped signatures, not just the installer. Both macOS installers on both architectures must be notarized and installation-tested; release gate reports missing Windows or Mac identity configuration before creating the tag. Configure the signing identities using the Windows and macOS release signing sections above. If using Azure Artifact Signing, check Public Trust eligibility (EU organizations are supported; individual eligibility is region-limited) at https://learn.microsoft.com/en-us/azure/artifact-signing/quickstart . Alternatively use a publicly trusted code-signing certificate/service. No private credentials should be sent in chat. After provisioning, run the desktop workflow on main; the source version determines the tag. PR release job is intentionally skipped. Do not manually create a tag for an unsigned build or disable Smart App Control/Gatekeeper. Ordinary SmartScreen reputation or enterprise policy may still affect signed software; physical testing remains required.


**v0.3.3 release-policy exception (owner authorized):** missing Windows public-trust credentials, missing Mac Developer ID/notarization, the unsigned iOS device IPA and the ephemeral Android CI developer key are warnings for this version's explicitly labeled developer preview, not blockers. The main workflow still requires every native job, installer probes on each desktop target, APK signature and metadata checks, required DLL inventory and exact artifact hashes. Configured signing must still succeed; false or inconsistent trust evidence fails. The release includes release-trust-status.json and accurate release notes, and publishes v0.3.3 as the Latest release from main. Subsequent versions retain strict signing by default. No Windows/macOS/Android/iOS security controls are modified.

Mac cadence retry keeps 5 Hz analyzed PCM and 5 FPS mapped redraw acceptance, logs both alongside packet and timer rates, and moves the 20 ms splitter before the tee. Native verification pending.


## Mac event-loop and release retry

Latest retry 47006382824: ARM64 delivered 49.81 PCM packets/s but GTK timer/analysis ran at 0.43 Hz and actual draws at 0.21 FPS. Intel timed out registering MediaPlayer. Keep audio splitter before tee; move Mac GStreamer position/duration queries to generation-guarded cache worker and MediaPlayer registration, publication and sleep assertions to bounded serial worker with retry/ack and actual error reporting. GTK reads snapshots, dispatches controls and draws without native IPC; restore Cairo window renderer default, shrink raster to 720×405, avoid hidden player redraw/layout work. Require actual ≥5 Hz analysis and ≥5 FPS mapped redraws over five seconds after fullscreen settles; native MediaPlayer registration/publication remains required. Worker regression tests added. Native CI and physical retest pending. Main-only release assembly verifies all four targets, then creates the tag on the validated main commit, stages a draft, verifies uploaded asset manifest and publishes; interrupted drafts on that same commit may resume. No existing v0.3.1 tag/release found at inspection. Owner-approved unsigned v0.3.1 preview exception remains; OS trust issues are not fixed.

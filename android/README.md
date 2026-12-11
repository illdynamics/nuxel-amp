# Nuxel Amp Android

Native Android companion for Nuxel Amp. The GTK4/GStreamer desktop player
cannot run directly on Android, so this target is a dependency-free Java shell
that imports local audio through the Storage Access Framework and plays it with
the platform `MediaPlayer`. No network permission or third-party runtime is
used.

## Requirements

- JDK 17 or newer
- Android SDK command-line tools
- Android SDK platform 35
- Android SDK build-tools 35.0.0

Set the SDK location:

```bash
export ANDROID_SDK_ROOT="$HOME/Android/Sdk"
export JAVA_HOME=/path/to/jdk-17-or-newer
```

The checked-in Gradle wrapper downloads Gradle 8.9. The Android Gradle Plugin
version is 8.7.3.

## Build, sign and verify

From the repository root:

```bash
bash android/build-apk.sh
```

The script reads `nuxelamp/__init__.py` for the source version, builds
`app-release.apk`, signs it, verifies it with `apksigner`, checks the package
name and version with `aapt`, and writes:

- `artifacts/nuxel-amp-v<version>-android.apk`
- `artifacts/android-release-trust.json`
- `artifacts/android-apksigner.txt`
- `artifacts/android-badging.txt`
- `artifacts/SHA256SUMS-android.txt`

By default it creates an ephemeral JKS developer key for the build. That APK is
installable but is not a Play Store or production-signed artifact. To use an
owner-provided key, set:

```bash
export NUXEL_ANDROID_KEYSTORE=/secure/path/nuxel-amp-release.jks
export NUXEL_ANDROID_STORE_PASSWORD=...
export NUXEL_ANDROID_KEY_PASSWORD=...
export NUXEL_ANDROID_KEY_ALIAS=...
```

Never commit keystores or passwords.

## Manual Gradle build

```bash
android/gradlew -p android assembleRelease
```

Without `NUXEL_ANDROID_KEYSTORE` the manual release build is unsigned and the
APK will not install until it is signed. Use `build-apk.sh` for the complete
signed and verified release artifact.

## Device behavior

- Minimum Android 7.0 (API 24), target API 35.
- Imported files remain on the device; the app requests only read access through
  the system document picker.
- Playback uses the platform MediaPlayer, audio focus, and platform transport
  buttons in the app.
- The full GTK4 desktop engine, equalizer, library database and Visualizer
  Studio remain desktop-only.

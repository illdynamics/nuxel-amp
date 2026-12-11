# Nuxel Amp iOS

Native SwiftUI iOS audio player companion for Nuxel Amp. The GTK4/GStreamer
desktop player cannot run directly on iOS, so this target is a native iOS
shell that imports and plays local audio files with AVFoundation while the
full desktop engine remains the Linux/Windows/macOS source.

## Build (simulator / unsigned preview)

```bash
brew install xcodegen
xcodegen generate --spec ios/project.yml --project ios
xcodebuild -project ios/NuxelAmp.xcodeproj \
  -scheme NuxelAmp \
  -configuration Release \
  -sdk iphonesimulator \
  -derivedDataPath ios/build \
  CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO CODE_SIGN_IDENTITY="" \
  build
```

This produces `ios/build/Build/Products/Release-iphonesimulator/Nuxel Amp.app`.
The release workflow zips that unsigned simulator bundle as
`nuxel-amp-v0.3.1-ios.zip` as an explicitly labeled developer preview.

A real device/App Store `.ipa` requires an Apple Developer team, provisioning
profile, code signing and (for distribution) notarization. Those credentials
are external and are not configured in this repository.

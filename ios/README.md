# Nuxel Amp iOS

Native SwiftUI iOS audio player companion for Nuxel Amp. The GTK4/GStreamer
desktop player cannot run directly on iOS, so this target is a native iOS shell
that imports and plays local audio files with AVFoundation while the full
desktop engine remains the Linux/Windows/macOS source.

## Build the device IPA

```bash
brew install xcodegen
bash ios/build-ipa.sh
```

`ios/build-ipa.sh` generates the Xcode project with XcodeGen, compiles the
SwiftUI/AVFoundation app for a generic iOS device (`arm64`) without code
signing, validates the Mach-O executable and Info.plist version, and packages
the standard `Payload/Nuxel Amp.app` layout into:

- `artifacts/nuxel-amp-v0.3.3-ios.ipa`
- `artifacts/ios-release-trust.json`
- `artifacts/SHA256SUMS-ios.txt`

This is a real device IPA container. Because the build is unsigned, a stock
iPhone will not install it directly; use an Apple Developer signing identity and
the normal signing/distribution flow (or a suitable sideloading toolchain). To
build a signed IPA, remove the `CODE_SIGNING_ALLOWED=NO`,
`CODE_SIGNING_REQUIRED=NO` and `CODE_SIGN_IDENTITY=""` overrides in
`ios/build-ipa.sh` and supply your team, provisioning profile and signing
identity.

## Manual Xcode build

```bash
xcodegen generate --spec ios/project.yml --project ios
xcodebuild -project ios/NuxelAmp.xcodeproj \
  -scheme NuxelAmp \
  -configuration Release \
  -destination 'generic/platform=iOS' \
  -derivedDataPath ios/build \
  CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO CODE_SIGN_IDENTITY="" \
  build
```

The unsigned app bundle is produced under
`ios/build/Build/Products/Release-iphoneos/Nuxel Amp.app`.

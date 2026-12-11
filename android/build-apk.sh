#!/usr/bin/env bash
# Build, sign and verify the Nuxel Amp Android APK.
#
# CI uses an ephemeral developer key created for this build only. Set
# NUXEL_ANDROID_KEYSTORE plus the matching password/alias variables to reuse an
# owner-provided release key instead.
set -euo pipefail

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
root=$(cd "$here/.." && pwd)
cd "$root"

version=$(python3 -c 'from nuxelamp import __version__; print(__version__)')
sdk=${ANDROID_SDK_ROOT:-${ANDROID_HOME:-}}
if [ -z "$sdk" ] || [ ! -d "$sdk" ]; then
  echo "ANDROID_SDK_ROOT or ANDROID_HOME must point to an installed Android SDK" >&2
  exit 1
fi

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

store=${NUXEL_ANDROID_KEYSTORE:-$work/nuxel-amp-ci.jks}
store_password=${NUXEL_ANDROID_STORE_PASSWORD:-nuxel-amp-ci-store}
key_password=${NUXEL_ANDROID_KEY_PASSWORD:-nuxel-amp-ci-key}
key_alias=${NUXEL_ANDROID_KEY_ALIAS:-nuxel-amp-ci}

if [ ! -f "$store" ]; then
  keytool -genkeypair \
    -storetype JKS \
    -keystore "$store" \
    -storepass "$store_password" \
    -keypass "$key_password" \
    -alias "$key_alias" \
    -keyalg RSA \
    -keysize 2048 \
    -validity 10000 \
    -dname "CN=Nuxel Amp CI, OU=Developer Preview, O=Nuxel, C=US"
fi

export NUXEL_ANDROID_KEYSTORE="$store"
export NUXEL_ANDROID_STORE_PASSWORD="$store_password"
export NUXEL_ANDROID_KEY_PASSWORD="$key_password"
export NUXEL_ANDROID_KEY_ALIAS="$key_alias"

"$here/gradlew" -p "$here" --no-daemon clean assembleRelease

apk=$(find "$here/app/build/outputs/apk/release" -maxdepth 1 -name '*.apk' -type f | head -1)
test -n "$apk" || { echo "Gradle did not produce a release APK" >&2; exit 1; }

build_tools=$(find "$sdk/build-tools" -mindepth 1 -maxdepth 1 -type d | sort -V | tail -1)
test -n "$build_tools" || { echo "No Android build-tools installed in $sdk" >&2; exit 1; }

mkdir -p artifacts
out="artifacts/nuxel-amp-v$version-android.apk"
cp "$apk" "$out"
"$build_tools/apksigner" verify --verbose --print-certs "$out" > artifacts/android-apksigner.txt
"$build_tools/aapt" dump badging "$out" > artifacts/android-badging.txt

python3 - "$root" "$out" "$version" "$build_tools" <<'PY'
import hashlib, json, re, subprocess, sys
from pathlib import Path

root, apk, version, build_tools = sys.argv[1:]
apk_path = Path(apk)
badging = (Path(root) / 'artifacts' / 'android-badging.txt').read_text(encoding='utf-8', errors='replace')
package = re.search(r"package: name='([^']+)'", badging)
version_code = re.search(r"versionCode='([^']+)'", badging)
version_name = re.search(r"versionName='([^']+)'", badging)
if not package or package.group(1) != 'org.nuxel.amp':
    raise SystemExit('APK package name mismatch')
if not version_name or version_name.group(1) != version:
    raise SystemExit(f'APK version mismatch: expected {version}, got {version_name and version_name.group(1)}')
if not version_code:
    raise SystemExit('APK versionCode missing')
verify = (Path(root) / 'artifacts' / 'android-apksigner.txt').read_text(encoding='utf-8', errors='replace')
if 'Verified using v1 scheme (JAR signing): true' not in verify and 'Verified using v2 scheme (APK Signature Scheme v2): true' not in verify:
    raise SystemExit('APK signature verification did not report a verified scheme')
sha = hashlib.sha256(apk_path.read_bytes()).hexdigest()
report = {
    'Version': version,
    'Platform': 'android',
    'PackageName': package.group(1),
    'VersionCode': int(version_code.group(1)),
    'Signed': True,
    'Signing': 'ci-ephemeral-release-key',
    'Format': 'apk',
    'Hashes': {'apk': sha},
}
out = Path(root) / 'artifacts' / 'android-release-trust.json'
out.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
(Path(root) / 'artifacts' / 'SHA256SUMS-android.txt').write_text(
    f'{sha}  {apk_path.name}\n', encoding='utf-8')
print(f'Built and verified {apk_path.name} ({version}, versionCode {version_code.group(1)})')
PY

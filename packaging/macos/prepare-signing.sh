#!/bin/bash
# Source only on an authorized main-release runner when AMP_MACOS_SIGNING=1.
# Use an ephemeral keychain, never persist certificates or credentials in artifacts.
set +x
set -euo pipefail
for name in AMP_MACOS_APP_P12 AMP_MACOS_APP_P12_PASSWORD AMP_MACOS_INSTALLER_P12 AMP_MACOS_INSTALLER_P12_PASSWORD AMP_MACOS_APP_IDENTITY AMP_MACOS_INSTALLER_IDENTITY AMP_MACOS_APPLE_ID AMP_MACOS_TEAM_ID AMP_MACOS_NOTARY_PASSWORD; do
  [ -n "$(printenv "$name")" ] || { echo "Missing signing configuration: $name" >&2; exit 1; }
done
case "$AMP_MACOS_APP_IDENTITY" in "Developer ID Application:"*) ;; *) echo "Developer ID Application identity required"; exit 1;; esac
case "$AMP_MACOS_INSTALLER_IDENTITY" in "Developer ID Installer:"*) ;; *) echo "Developer ID Installer identity required"; exit 1;; esac
export AMP_MACOS_SIGN_DIR="$(mktemp -d "$RUNNER_TEMP/amp-signing.XXXXXX")"
chmod 700 "$AMP_MACOS_SIGN_DIR"
export AMP_MACOS_KEYCHAIN="$AMP_MACOS_SIGN_DIR/signing.keychain-db"
export AMP_MACOS_NOTARY_PROFILE='nuxel-amp-ci'
security list-keychains -d user > "$AMP_MACOS_SIGN_DIR/keychains.txt"
amp_sign_cleanup() {
  set +e
  python - "$AMP_MACOS_SIGN_DIR/keychains.txt" <<'PY'
import shlex,subprocess,sys
from pathlib import Path
paths=shlex.split(Path(sys.argv[1]).read_text())
subprocess.run(['security','list-keychains','-d','user','-s',*paths],check=False)
PY
  security delete-keychain "$AMP_MACOS_KEYCHAIN" >/dev/null 2>&1 || true
  rm -rf "$AMP_MACOS_SIGN_DIR"
}
trap amp_sign_cleanup EXIT
keypass="$(openssl rand -hex 32)"
security create-keychain -p "$keypass" "$AMP_MACOS_KEYCHAIN"
security set-keychain-settings -lut 21600 "$AMP_MACOS_KEYCHAIN"
security unlock-keychain -p "$keypass" "$AMP_MACOS_KEYCHAIN"
python - "$AMP_MACOS_SIGN_DIR/keychains.txt" "$AMP_MACOS_KEYCHAIN" <<'PY'
import shlex,subprocess,sys
from pathlib import Path
paths=shlex.split(Path(sys.argv[1]).read_text())
subprocess.run(['security','list-keychains','-d','user','-s',sys.argv[2],*paths],check=True)
PY
printf '%s' "$AMP_MACOS_APP_P12" | /usr/bin/base64 -D > "$AMP_MACOS_SIGN_DIR/app.p12"
printf '%s' "$AMP_MACOS_INSTALLER_P12" | /usr/bin/base64 -D > "$AMP_MACOS_SIGN_DIR/installer.p12"
chmod 600 "$AMP_MACOS_SIGN_DIR/"*.p12
security import "$AMP_MACOS_SIGN_DIR/app.p12" -k "$AMP_MACOS_KEYCHAIN" -P "$AMP_MACOS_APP_P12_PASSWORD" -T /usr/bin/codesign
security import "$AMP_MACOS_SIGN_DIR/installer.p12" -k "$AMP_MACOS_KEYCHAIN" -P "$AMP_MACOS_INSTALLER_P12_PASSWORD" -T /usr/bin/productsign -T /usr/bin/pkgbuild
security set-key-partition-list -S apple-tool:,apple:,codesign: -s -k "$keypass" "$AMP_MACOS_KEYCHAIN" >/dev/null
security find-identity -v -p codesigning "$AMP_MACOS_KEYCHAIN" | grep -F "$AMP_MACOS_APP_IDENTITY" >/dev/null
rm -f "$AMP_MACOS_SIGN_DIR/"*.p12
unset keypass
xcrun notarytool store-credentials "$AMP_MACOS_NOTARY_PROFILE" --keychain "$AMP_MACOS_KEYCHAIN" --apple-id "$AMP_MACOS_APPLE_ID" --team-id "$AMP_MACOS_TEAM_ID" --password "$AMP_MACOS_NOTARY_PASSWORD"
unset AMP_MACOS_APP_P12 AMP_MACOS_APP_P12_PASSWORD AMP_MACOS_INSTALLER_P12 AMP_MACOS_INSTALLER_P12_PASSWORD AMP_MACOS_NOTARY_PASSWORD AMP_MACOS_APPLE_ID
echo 'Owner-provisioned Developer ID signing keychain and notarization profile ready.'

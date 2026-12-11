"""Fail closed if any release artifact is missing, empty, duplicated or mismatched."""
import hashlib, json, sys, zipfile
from pathlib import Path, PureWindowsPath

root = Path(sys.argv[1])
out = Path(sys.argv[2])
tag = sys.argv[3]

# One explicitly authorized developer-preview exception. Future versions remain
# strict unless the owner deliberately updates their release policy again.
allow_preview = sys.argv[4:] == ['--allow-unsigned-preview'] and tag in {'v0.3.1', 'v0.3.2', 'v0.3.3'}
if sys.argv[4:] and not allow_preview:
    raise SystemExit('Invalid or out-of-scope preview exception')

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nuxelamp import __version__ as version

if tag != 'v' + version:
    raise SystemExit('Tag/source version mismatch')

linux_rpm_x86_64 = f'nuxel-amp-v{version}-linux-x86_64.rpm'
linux_rpm_arm64 = f'nuxel-amp-v{version}-linux-aarch64.rpm'
linux_deb_amd64 = f'nuxel-amp-v{version}-linux-amd64.deb'
linux_deb_arm64 = f'nuxel-amp-v{version}-linux-arm64.deb'
nuxel_rpm_arm64 = f'nuxel-amp-v{version}-nuxel-aarch64.rpm'
windows_exe = f'nuxel-amp-v{version}-windows-x64-setup.exe'
macos_dmg = {arch: f'nuxel-amp-v{version}-macos-{arch}.dmg' for arch in ('arm64', 'x86_64')}
ios_ipa = f'nuxel-amp-v{version}-ios.ipa'
android_apk = f'nuxel-amp-v{version}-android.apk'

expected = [
    linux_rpm_x86_64,
    linux_rpm_arm64,
    linux_deb_amd64,
    linux_deb_arm64,
    nuxel_rpm_arm64,
    windows_exe,
    macos_dmg['arm64'],
    macos_dmg['x86_64'],
    ios_ipa,
    android_apk,
]

files = []
for name in expected:
    matches = list(root.rglob(name))
    if len(matches) != 1:
        raise SystemExit(f'Expected exactly one {name}: {matches}')
    files.extend(matches)

def read_evidence(folder, name):
    p = folder / name
    if not p.is_file():
        raise SystemExit(f'Missing evidence: {p}')
    return json.loads(p.read_text(encoding='utf-8-sig'))

blockers = []

# Windows EXE-only trust gate.
win = root / 'nuxel-amp-windows-x64'
trust = read_evidence(win, 'windows-release-trust.json')
inventory = read_evidence(win, 'windows-binary-trust.json')
provider = trust.get('Provider')
signed_windows = provider in ('azure-artifact-signing', 'certificate-store') and trust.get('SignaturesRequired') is True
unsigned_windows = provider == 'unsigned' and trust.get('SignaturesRequired') is False
if not signed_windows and not unsigned_windows:
    raise SystemExit('Inconsistent Windows signing evidence')
if unsigned_windows:
    blockers.append('Windows: unsigned developer preview; Smart App Control may block startup.')
if trust.get('Version') != version or set(trust.get('VerifiedInstalls', [])) != {'exe'}:
    raise SystemExit('Missing verified Windows EXE installation')
if not isinstance(inventory, list) or not inventory or trust.get('BinaryCount') != len(inventory):
    raise SystemExit('Incomplete Windows PE signature inventory')
required = {'harfbuzz.dll', 'cairo.dll', 'gtk-4-1.dll', 'nuxel amp.exe'}
names = {PureWindowsPath(i['File']).name.lower() for i in inventory}
if required - names:
    raise SystemExit(f'Missing required Windows signature evidence: {required - names}')
if signed_windows and any(i.get('Signature') != 'Valid' or i.get('Timestamped') is not True for i in inventory):
    raise SystemExit('Unsigned, invalid or untimestamped Windows payload binary')
installers = trust.get('Installers', [])
if len(installers) != 1 or {i.get('File') for i in installers} != {windows_exe}:
    raise SystemExit('Incomplete Windows installer signature evidence')
for i in installers:
    p = win / i['File']
    if (signed_windows and (i.get('Signature') != 'Valid' or i.get('Timestamped') is not True)) or hashlib.sha256(p.read_bytes()).hexdigest().lower() != i.get('SHA256', '').lower():
        raise SystemExit(f'Installer trust/hash mismatch: {p}')

# macOS DMG-only trust gate.
mac_reports = {}
for arch in ('arm64', 'x86_64'):
    folder = root / f'nuxel-amp-macos-{arch}'
    p = folder / f'macos-{arch}-release-trust.json'
    report = read_evidence(folder, f'macos-{arch}-release-trust.json')
    if type(report.get('Signed')) is not bool:
        raise SystemExit(f'Invalid Mac signing status: {arch}')
    if not report['Signed']:
        blockers.append(f'macOS {arch}: ad-hoc signed, not notarized; Gatekeeper may block startup.')
    mac_reports[arch] = (folder, report)

for arch, (folder, report) in mac_reports.items():
    if report.get('Version') != version or report.get('Arch') != arch or set(report.get('VerifiedInstalls', [])) != {'dmg'}:
        raise SystemExit(f'Incomplete Mac install evidence: {arch}')
    if report['Signed']:
        for target in ('app', 'dmg'):
            p = folder / f'macos-{arch}-{target}-notary.json'
            if not p.is_file() or json.loads(p.read_text()).get('status') != 'Accepted':
                raise SystemExit(f'Missing accepted Apple notarization: {p}')
    p = folder / macos_dmg[arch]
    if hashlib.sha256(p.read_bytes()).hexdigest() != report.get('Hashes', {}).get('dmg'):
        raise SystemExit(f'Mac DMG hash mismatch: {p}')

# iOS device IPA trust gate.
ios_folder = root / 'nuxel-amp-ios'
ios_report = read_evidence(ios_folder, 'ios-release-trust.json')
if ios_report.get('Version') != version or ios_report.get('Platform') != 'ios' or ios_report.get('Signed') is not False:
    raise SystemExit('Inconsistent iOS release evidence')
if ios_report.get('Format') != 'unsigned-device-ipa' or ios_report.get('PackageName') != 'org.nuxel.Amp':
    raise SystemExit('Unsupported iOS release package')
ios_path = ios_folder / ios_ipa
if hashlib.sha256(ios_path.read_bytes()).hexdigest() != ios_report.get('Hashes', {}).get('ipa'):
    raise SystemExit(f'iOS IPA hash mismatch: {ios_path}')
blockers.append('iOS: unsigned device IPA; installing on a stock device requires an Apple Developer signing identity and sideloading tooling.')

# Android APK trust gate.
android_folder = root / 'nuxel-amp-android'
android_report = read_evidence(android_folder, 'android-release-trust.json')
if android_report.get('Version') != version or android_report.get('Platform') != 'android':
    raise SystemExit('Inconsistent Android release evidence')
if android_report.get('PackageName') != 'org.nuxel.amp' or android_report.get('Format') != 'apk':
    raise SystemExit('Unsupported Android release package')
if android_report.get('Signed') is not True or android_report.get('Signing') not in {'ci-ephemeral-release-key', 'owner-release-key'}:
    raise SystemExit('Android APK is not signed with an accepted developer key')
android_path = android_folder / android_apk
if hashlib.sha256(android_path.read_bytes()).hexdigest().lower() != android_report.get('Hashes', {}).get('apk', '').lower():
    raise SystemExit(f'Android APK hash mismatch: {android_path}')
blockers.append('Android: APK is signed with an ephemeral CI developer key; install via Unknown Sources and do not treat it as a Play Store/production-signed build.')

if blockers and not allow_preview:
    raise SystemExit('RELEASE BLOCKED (development artifacts remain available):\n' + '\n'.join(blockers))
for warning in blockers:
    print('::warning::' + warning)

out.mkdir(exist_ok=True)
status = {
    'version': version,
    'developer_preview': bool(blockers),
    'windows_provider': provider,
    'windows_signed': signed_windows,
    'macos': {arch: report['Signed'] for arch, (_, report) in mac_reports.items()},
    'ios': 'unsigned-device-ipa',
    'android': android_report['Signing'],
    'warnings': blockers,
}
status_file = out / 'release-trust-status.json'
status_file.write_text(json.dumps(status, indent=2) + '\n')

notes = ['# Nuxel Amp ' + tag, '',
         f'Native CI and actual installer/runtime checks passed for the complete {tag} release matrix.', '']
if blockers:
    notes += ['**Unsigned preview artifacts — not a fully trusted signed distribution.**', ''] + ['- ' + w for w in blockers] + [
        '', 'No OS security policy changes are included or required by the build. Do not treat this release as a fix for publisher trust.']
else:
    notes += ['Windows Authenticode and macOS Developer ID/notarization evidence verified by CI.']
notes += ['', 'Physical audio, animation, Smart App Control and Gatekeeper acceptance on end-user hardware remain unverified.']
(out / 'RELEASE-NOTES.md').write_text('\n'.join(notes) + '\n')

lines = [
    f'{hashlib.sha256(status_file.read_bytes()).hexdigest()}  {status_file.name}',
    f'{hashlib.sha256((out/"RELEASE-NOTES.md").read_bytes()).hexdigest()}  RELEASE-NOTES.md',
]
for p in files:
    data = p.read_bytes()
    if len(data) < 1024:
        raise SystemExit(f'Suspiciously small artifact: {p}')
    magic = {
        '.exe': b'MZ',
        '.rpm': b'\xed\xab\xee\xdb',
        '.deb': b'!<arch>\n',
        '.zip': b'PK\x03\x04',
        '.ipa': b'PK\x03\x04',
        '.apk': b'PK\x03\x04',
    }
    if p.suffix in magic and not data.startswith(magic[p.suffix]):
        raise SystemExit(f'Wrong file signature: {p}')
    if p.suffix == '.dmg' and data[-512:-508] != b'koly':
        raise SystemExit(f'Not a UDIF disk image: {p}')
    (out / p.name).write_bytes(data)
    lines.append(f'{hashlib.sha256(data).hexdigest()}  {p.name}')

# Attach provenance/test reports from the successful jobs; no diagnostics from
# other runs and no native build directories. Preserve platform folder names.
evidence = out / 'native-build-evidence.zip'
with zipfile.ZipFile(evidence, 'w', compression=zipfile.ZIP_DEFLATED) as z:
    for p in sorted(root.rglob('*')):
        if p.is_file() and p.suffix.lower() in {'.txt', '.log', '.json', '.plist'}:
            z.write(p, p.relative_to(root))
lines.append(f'{hashlib.sha256(evidence.read_bytes()).hexdigest()}  {evidence.name}')
(out / 'SHA256SUMS.txt').write_text('\n'.join(sorted(lines)) + '\n')

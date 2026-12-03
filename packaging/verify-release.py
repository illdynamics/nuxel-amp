"""Fail closed if any installer is missing, empty, duplicated or mismatched."""
import hashlib,json,re,sys,zipfile
from pathlib import Path, PureWindowsPath
root,out,tag=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from nuxelamp import __version__ as version
if tag!='v'+version:raise SystemExit('Tag/source version mismatch')
expected=[f'nuxel-amp-{version}-windows-x64-setup.exe',f'nuxel-amp-{version}-windows-x64.msi']+[f'nuxel-amp-{version}-macos-{arch}.{ext}' for arch in ('arm64','x86_64') for ext in ('dmg','pkg')]
files=[]
for name in expected:
    matches=list(root.rglob(name))
    if len(matches)!=1:raise SystemExit(f'Expected exactly one {name}: {matches}')
    files.extend(matches)
for arch in ('noarch','src'):
    matches=[p for p in root.rglob('*.rpm') if re.fullmatch(rf'nuxel-amp-{re.escape(version)}-1(?:\.[\w.]+)?\.{arch}\.rpm',p.name)]
    if len(matches)!=1:raise SystemExit(f'Expected one {arch} RPM: {matches}')
    files.extend(matches)
# Do not tag another Windows release with the same unsigned DLL problem.
# PR builds are deliberately allowed to produce unsigned development artifacts.
win=root/'nuxel-amp-windows-x64'
def read_evidence(name):
    p=win/name
    if not p.is_file():raise SystemExit(f'Missing Windows trust evidence: {p}')
    return json.loads(p.read_text(encoding='utf-8-sig'))
trust=read_evidence('windows-release-trust.json')
inventory=read_evidence('windows-binary-trust.json')
blockers=[]
if trust.get('Provider') not in ('azure-artifact-signing','certificate-store') or trust.get('SignaturesRequired') is not True:
    blockers.append('Windows: configure a publicly trusted Authenticode signing identity.')
mac_reports={}
for arch in ('arm64','x86_64'):
    folder=root/f'nuxel-amp-macos-{arch}'
    p=folder/f'macos-{arch}-release-trust.json'
    if not p.is_file():
        blockers.append(f'macOS {arch}: missing install trust evidence.')
        continue
    report=json.loads(p.read_text(encoding='utf-8-sig'))
    if report.get('Signed') is not True:
        blockers.append(f'macOS {arch}: configure Developer ID certificates and notarization.')
    mac_reports[arch]=(folder,report)
if blockers:
    raise SystemExit('RELEASE BLOCKED (development artifacts remain available):\n'+'\n'.join(blockers))
if trust.get('Version')!=version or set(trust.get('VerifiedInstalls',[]))!={'exe','msi'}:
    raise SystemExit('Missing verified Windows installations')
if not isinstance(inventory,list) or not inventory or trust.get('BinaryCount')!=len(inventory):
    raise SystemExit('Incomplete Windows PE signature inventory')
required={'harfbuzz.dll','cairo.dll','gtk-4-1.dll','nuxel amp.exe'}
names={PureWindowsPath(i['File']).name.lower() for i in inventory}
if required-names:raise SystemExit(f'Missing required Windows signature evidence: {required-names}')
if any(i.get('Signature')!='Valid' or i.get('Timestamped') is not True for i in inventory):
    raise SystemExit('Unsigned, invalid or untimestamped Windows payload binary')
installers=trust.get('Installers',[])
if len(installers)!=2 or {i.get('File') for i in installers}!=set(expected[:2]):
    raise SystemExit('Incomplete Windows installer signature evidence')
for i in installers:
    p=win/i['File']
    if i.get('Signature')!='Valid' or i.get('Timestamped') is not True or hashlib.sha256(p.read_bytes()).hexdigest().lower()!=i.get('SHA256','').lower():
        raise SystemExit(f'Installer trust/hash mismatch: {p}')
for arch,(folder,report) in mac_reports.items():
    if report.get('Version')!=version or report.get('Arch')!=arch or set(report.get('VerifiedInstalls',[]))!={'dmg','pkg'}:
        raise SystemExit(f'Incomplete Mac install evidence: {arch}')
    for target in ('app','dmg','pkg'):
        p=folder/f'macos-{arch}-{target}-notary.json'
        if not p.is_file() or json.loads(p.read_text()).get('status')!='Accepted':
            raise SystemExit(f'Missing accepted Apple notarization: {p}')
    for ext in ('dmg','pkg'):
        p=folder/f'nuxel-amp-{version}-macos-{arch}.{ext}'
        if hashlib.sha256(p.read_bytes()).hexdigest()!=report.get('Hashes',{}).get(ext):
            raise SystemExit(f'Mac notarized installer hash mismatch: {p}')
out.mkdir(exist_ok=True)
lines=[]
for p in files:
    data=p.read_bytes()
    if len(data)<1024:raise SystemExit(f'Suspiciously small artifact: {p}')
    magic={'.exe':b'MZ','.msi':b'\xd0\xcf\x11\xe0','.rpm':b'\xed\xab\xee\xdb','.pkg':b'xar!'}
    if p.suffix in magic and not data.startswith(magic[p.suffix]):raise SystemExit(f'Wrong file signature: {p}')
    if p.suffix=='.dmg' and data[-512:-508]!=b'koly':raise SystemExit(f'Not a UDIF disk image: {p}')
    (out/p.name).write_bytes(data);lines.append(f'{hashlib.sha256(data).hexdigest()}  {p.name}')
# Attach provenance/test reports from the successful jobs; no diagnostics from
# other runs and no native build directories. Preserve platform folder names.
evidence=out/'native-build-evidence.zip'
with zipfile.ZipFile(evidence,'w',compression=zipfile.ZIP_DEFLATED) as z:
    for p in sorted(root.rglob('*')):
        if p.is_file() and p.suffix.lower() in {'.txt','.log','.json','.plist'}:
            z.write(p,p.relative_to(root))
lines.append(f'{hashlib.sha256(evidence.read_bytes()).hexdigest()}  {evidence.name}')
(out/'SHA256SUMS.txt').write_text('\n'.join(sorted(lines))+'\n')

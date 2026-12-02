"""Fail closed if any installer is missing, empty, duplicated or mismatched."""
import hashlib,re,sys,zipfile
from pathlib import Path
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

"""Record what the macOS bundle actually is; fails only on wrong arch/ABI."""
import json
import subprocess
import sys
from pathlib import Path

ABI = ('_amp_init', '_amp_update', '_amp_poll', '_amp_inhibit', '_amp_close')


def run(*args):
    return subprocess.run(args, capture_output=True, text=True)


def main():
    app, out, arch = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    exe = app / 'Contents' / 'MacOS' / 'Nuxel Amp'
    bridge = next(app.rglob('libamp-media.dylib'), None)
    assert bridge, 'native bridge missing from bundle'
    exe_file = run('file', '-b', str(exe)).stdout.strip()
    bridge_file = run('file', '-b', str(bridge)).stdout.strip()
    assert arch in exe_file and arch in bridge_file, (exe_file, bridge_file)
    exports = sorted(set(run('nm', '-gU', str(bridge)).stdout.split()))
    missing = [s for s in ABI if s not in exports]
    assert not missing, f'bridge ABI exports missing: {missing}'
    deps = [d.strip() for d in run('otool', '-L', str(bridge)).stdout.splitlines()[1:]]
    leaked = [d for d in deps if '/opt/conda' in d or 'miniforge' in d or '/Users/' in d]
    data = {
        'version': run('plutil', '-extract', 'CFBundleShortVersionString', 'raw',
                       str(app / 'Contents' / 'Info.plist')).stdout.strip(),
        'expected_arch': arch,
        'executable_file': exe_file,
        'bridge_file': bridge_file,
        'bridge_exports': exports,
        'bridge_system_dependencies': deps,
        'bridge_build_machine_dependencies': leaked,
        'codesign_details': run('codesign', '-dvv', str(app)).stderr.strip().splitlines(),
        'codesign_verify_exit': run('codesign', '--verify', '--deep', '--strict', str(app)).returncode,
        'otool_l_example': run('otool', '-l', str(exe)).stdout.count('LC_LOAD_DYLIB'),
    }
    (out / f'macos-{arch}-build.json').write_text(json.dumps(data, indent=2) + '\n')
    assert not leaked, f'unrelocated build-machine dependency: {leaked}'
    print(json.dumps({k: data[k] for k in ('expected_arch', 'bridge_exports',
                                           'codesign_verify_exit')}))


if __name__ == '__main__':
    main()

"""Self-contained GStreamer layout for the frozen desktop bundle (post-build).

PyInstaller's GStreamer hook collects plugin dylibs but not the plugin scanner,
and never sets runtime search paths. After PyInstaller finishes we copy the
env's plugin directory, scanner, codec fixtures' tools and core libraries into
the app and point GStreamer at them at startup. No end-user conda is needed.

Usage: python packaging/desktop/pyi_gstreamer.py APP_DIR ENV_PREFIX
APP_DIR is the onedir output (Windows/Linux: the folder holding ``_internal``;
macOS: ``dist/Nuxel Amp.app``).
"""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

REQUIRED = ('coreelements', 'typefindfunctions', 'playback', 'audioparsers', 'isomp4',
            'spectrum', 'audiofx', 'audioconvert', 'audioresample', 'autodetect',
            'wavparse', 'ogg', 'vorbis', 'mpg123', 'libav',
            'osxaudio' if sys.platform == 'darwin' else 'wasapi')


def contents_root(app):
    """Directory that holds script/runtime files (``sys._MEIPASS`` at runtime)."""
    app = Path(app)
    if app.suffix == '.app':
        # PyInstaller's macOS onedir bundle exposes sys._MEIPASS as
        # Contents/Frameworks (binaries and data live there), so that is where
        # the relocatable GStreamer plugins, scanner and fixture tools must go.
        return app / 'Contents' / 'Frameworks'
    internal = app / '_internal'
    return internal if internal.is_dir() else app


def data_root(app):
    """Directory for non-code data such as the GStreamer registry and manifest.

    codesign seals ``Contents/MacOS`` and ``Contents/Frameworks`` as executable
    territory: a loose non-Mach-O file there (the registry bin or manifest JSON)
    makes the outer ad-hoc seal fail with "code object is not signed at all".
    Keep them under ``Contents/Resources`` on macOS, which is a data, not code,
    location; on other platforms the data dir is the runtime dir itself.
    """
    app = Path(app)
    if app.suffix == '.app':
        return app / 'Contents' / 'Resources'
    return contents_root(app)


def _bin_dir(prefix):
    for name in ('bin', 'Library/bin'):
        d = prefix / name
        if (d / 'gst-inspect-1.0.exe').exists() or (d / 'gst-inspect-1.0').exists():
            return d
    return prefix / 'bin'


def stage(app, prefix, stage_dir=None):
    app, prefix = Path(app), Path(prefix)
    root = Path(stage_dir) if stage_dir else contents_root(app)
    data = Path(stage_dir) if stage_dir else data_root(app)
    root.mkdir(parents=True, exist_ok=True)
    data.mkdir(parents=True, exist_ok=True)
    gst = root / 'gst'
    if gst.exists():
        shutil.rmtree(gst)
    gst.mkdir()
    bin_dir = _bin_dir(prefix)
    copied = []
    seen = set()
    plugin_dirs = [prefix / 'lib' / 'gstreamer-1.0']
    if os.name == 'nt':
        plugin_dirs.append(prefix / 'Library' / 'lib' / 'gstreamer-1.0')
    for plugin_dir in plugin_dirs:
        if not plugin_dir.is_dir():
            continue
        for pattern in ('*.dylib', '*.so', '*.dll'):
            for f in sorted(plugin_dir.glob(pattern)):
                if f.name in seen:
                    continue
                shutil.copy2(f, gst / f.name)
                copied.append(f.name)
                seen.add(f.name)
    # Core GStreamer libs next to the bootloader so @rpath resolves.
    core = sorted((prefix / 'lib').glob('libgst*.dylib')) + sorted((prefix / 'lib').glob('libgst*.so*'))
    for f in core:
        shutil.copy2(f, root / f.name)
    for f in sorted(bin_dir.glob('gst*.dll')):
        shutil.copy2(f, root / f.name)
    scanner = None
    scanner_names = ('gst-plugin-scanner.exe', 'gst-plugin-scanner')
    scanner_dirs = [
        bin_dir,
        prefix / 'Library' / 'bin',
        prefix / 'Library' / 'libexec' / 'gstreamer-1.0',
        prefix / 'libexec' / 'gstreamer-1.0',
    ]
    for d in scanner_dirs:
        for name in scanner_names:
            c = d / name
            if c.exists():
                shutil.copy2(c, root / c.name)
                scanner = c.name
                break
        if scanner:
            break
    # Encoders only synthesize --codec-test fixtures from a generated tone.
    tools = []
    exe_suffix = '.exe' if os.name == 'nt' else ''
    for base in ('gst-launch-1.0', 'gst-inspect-1.0', 'flac', 'ffmpeg'):
        for cand in (bin_dir / (base + exe_suffix), bin_dir / base):
            if cand.exists():
                shutil.copy2(cand, root / cand.name)
                tools.append(cand.name)
                break
    missing = [p for p in REQUIRED if not any(p in n.lower() for n in copied)]
    version = _version(prefix)
    manifest = {'gstreamer_version': version,
                'plugin_dir': str(gst.relative_to(root)), 'plugins': copied,
                'scanner': scanner, 'fixture_tools': tools,
                'missing_plugin_families': missing,
                'built': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
    manifest['registry'] = build_registry(root, data, prefix, bin_dir)
    (data / 'gstreamer-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps({k: manifest[k] for k in ('scanner', 'missing_plugin_families', 'fixture_tools', 'registry')}))
    return manifest


def build_registry(root, data, prefix, bin_dir=None):
    """Scan bundled plugins once at build time into a portable registry."""
    root, data, prefix = Path(root), Path(data), Path(prefix)
    inspect = (bin_dir or _bin_dir(prefix)) / 'gst-inspect-1.0'
    if not inspect.exists():
        return None
    env = runtime_env(root, os.environ)
    env['PATH'] = str(_bin_dir(prefix)) + os.pathsep + env.get('PATH', '')
    reg = data / 'gst_plugins_cache.bin'
    env['GST_REGISTRY'] = str(reg)
    subprocess.run([str(inspect), '--version'], env=env, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return reg.name if reg.exists() else None


def _version(prefix):
    try:
        out = subprocess.run([str(_bin_dir(prefix) / 'gst-inspect-1.0'), '--version'],
                             capture_output=True, text=True, timeout=60)
        return out.stdout.strip().splitlines()[-1] if out.returncode == 0 else 'unknown'
    except Exception:
        return 'unknown'


def runtime_env(root, base=None):
    root = Path(root)
    env = dict(os.environ if base is None else base)
    env.update({
        'GST_PLUGIN_SYSTEM_PATH': '',
        'GST_PLUGIN_PATH_1_0': str(root / 'gst'),
        'GST_PLUGIN_SCANNER': str(root / ('gst-plugin-scanner.exe' if os.name == 'nt' else 'gst-plugin-scanner')),
        'GST_REGISTRY': str(root / 'gst_plugins_cache.bin'),
    })
    return env


if __name__ == '__main__':
    stage(sys.argv[1], sys.argv[2])

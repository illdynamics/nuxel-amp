"""Frozen desktop entry. --self-test uses isolated temporary data, no audio device."""
import os
import sys
import tempfile
import traceback
from pathlib import Path


def frozen_gstreamer_env():
    """Point GStreamer at the bundle before gi/Gst is imported."""
    bundle = getattr(sys, '_MEIPASS', None)
    if not bundle:
        return
    gst = Path(bundle) / 'gst'
    if not gst.is_dir():
        return
    os.environ['GST_PLUGIN_SYSTEM_PATH'] = ''
    os.environ['GST_PLUGIN_PATH_1_0'] = str(gst)
    scanner = Path(bundle) / ('gst-plugin-scanner.exe' if os.name == 'nt' else 'gst-plugin-scanner')
    if scanner.exists():
        os.environ['GST_PLUGIN_SCANNER'] = str(scanner)
        os.environ['GST_PLUGIN_SCANNER_1_0'] = str(scanner)
    # Ship a pre-scanned registry. On macOS it lives under Contents/Resources
    # (codesign seals Contents/MacOS as code-only, so non-Mach-O data cannot
    # sit there); on other platforms it sits next to the runtime files.
    registry = Path(bundle) / 'gst_plugins_cache.bin'
    if not registry.exists():
        res = Path(bundle).parent / 'Resources' / 'gst_plugins_cache.bin'
        if res.exists():
            registry = res
    os.environ['GST_REGISTRY'] = str(registry)
    os.environ['GST_REGISTRY_UPDATE'] = 'yes'
    # Fixture encoders needed by --codec-test; harmless for normal playback.
    os.environ['PATH'] = str(Path(bundle)) + os.pathsep + os.environ.get('PATH', '')


def main():
    frozen_gstreamer_env()
    if len(sys.argv)>1 and sys.argv[1]=='--self-test':
        # Windowed PyInstaller apps may have no console. Always produce a report.
        if len(sys.argv)!=3:
            return 2
        report=Path(sys.argv[2]).absolute()
        try:
            with tempfile.TemporaryDirectory() as temp:
                os.environ['NUXEL_AMP_DATA_DIR']=temp
                os.environ['GSETTINGS_BACKEND']='memory'
                # The self-test must not mutate the signed bundle: give it an
                # isolated GStreamer registry so codesign --verify still passes
                # after the probe runs.
                os.environ['GST_REGISTRY']=str(Path(temp)/'gst_plugins_cache.bin')
                os.environ['GST_REGISTRY_UPDATE']='yes'
                from nuxelamp.desktop_probe import run
                result=run()
            report.write_text(
                'PASS: GTK4, WAV playback, EQ, PCM waveform, 14 presets, desktop lifecycle, native media publication\n'
                f'evidence: pcm_frames={result["pcm_frames"]} spectrum_messages={result["spectrum_messages"]}\n',
                encoding='utf-8')
            return 0
        except BaseException:
            report.write_text(traceback.format_exc(),encoding='utf-8')
            return 1
    if len(sys.argv)>1 and sys.argv[1]=='--codec-test':
        if len(sys.argv)!=4:
            return 2
        from nuxelamp.codec_probe import run
        return run(sys.argv[2].split(','), sys.argv[3])
    from nuxelamp.app import main as app_main
    return app_main()


if __name__=='__main__':
    sys.exit(main())

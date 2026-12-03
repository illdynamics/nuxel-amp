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
    # GStreamer updates its registry with absolute plugin paths. Never write
    # to the signed application bundle or to Program Files after installation.
    from nuxelamp.platforms import data_directory
    cache = data_directory(Path.home() / '.local' / 'share') / 'cache'
    cache.mkdir(parents=True, exist_ok=True)
    os.environ['GST_REGISTRY'] = str(cache / 'gst_plugins_cache.bin')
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
            report.write_text('RUNNING: starting frozen self-test\n',encoding='utf-8')
            def progress(stage):
                report.write_text('RUNNING: '+stage+'\n',encoding='utf-8')
            with tempfile.TemporaryDirectory() as temp:
                os.environ['NUXEL_AMP_DATA_DIR']=temp
                os.environ['GSETTINGS_BACKEND']='memory'
                # The self-test must not mutate the signed bundle: give it an
                # isolated GStreamer registry so codesign --verify still passes
                # after the probe runs.
                os.environ['GST_REGISTRY']=str(Path(temp)/'gst_plugins_cache.bin')
                os.environ['GST_REGISTRY_UPDATE']='yes'
                from nuxelamp.desktop_probe import run
                result=run(progress)
            report.write_text(
                'PASS: GTK4, WAV playback, EQ, live PCM FFT/waveform, enqueue/recursive folder, measured output gain/mute, live mapped fullscreen, 14 presets, desktop lifecycle, native media publication\n'
                f'evidence: pcm_frames={result["pcm_frames"]} visual_frames={result["visual_frames"]}\n'
                f'cadence: {result.get("cadence","not measured on this platform")}\n',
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

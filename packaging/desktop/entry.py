"""Frozen desktop entry. --self-test uses isolated temporary data, no audio device."""
import os
import sys
import tempfile
import traceback
from pathlib import Path


def main():
    if len(sys.argv)>1 and sys.argv[1]=='--self-test':
        # Windowed PyInstaller apps may have no console. Always produce a report.
        if len(sys.argv)!=3:
            return 2
        report=Path(sys.argv[2]).absolute()
        try:
            with tempfile.TemporaryDirectory() as temp:
                os.environ['NUXEL_AMP_DATA_DIR']=temp
                os.environ['GSETTINGS_BACKEND']='memory'
                from nuxelamp.desktop_probe import run
                run()
            report.write_text('PASS: GTK4, WAV playback, EQ/PCM spectrum, 14 presets, desktop lifecycle, native media publication\n',encoding='utf-8')
            return 0
        except BaseException:
            report.write_text(traceback.format_exc(),encoding='utf-8')
            return 1
    from nuxelamp.app import main as app_main
    return app_main()


if __name__=='__main__':
    sys.exit(main())

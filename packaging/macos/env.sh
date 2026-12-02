# Shared helper for macOS frozen-bundle builds and verification.
# Run from an activated conda environment (build) or plain shell (install probe).
set -euo pipefail

# Media formats the release gate requires; each must decode to "Playing".
AMP_MEDIA_FORMATS="wav flac ogg mp3"

# Provide a fixture tone plus compressed variants using only tools in the build
# environment (conda flac/ffmpeg if present; system afconvert for m4a/aac).
make_media() {
  local dir="$1" python="$2"
  mkdir -p "$dir"
  "$python" - "$dir" <<'PY'
import math,struct,sys,wave
from pathlib import Path
d=Path(sys.argv[1]); rate=16000
with wave.open(str(d/'tone.wav'),'wb') as f:
    f.setnchannels(2);f.setsampwidth(2);f.setframerate(rate)
    f.writeframes(b''.join(struct.pack('<hh',int(9000*math.sin(2*math.pi*440*i/rate)),int(9000*math.sin(2*math.pi*440*i/rate))) for i in range(rate*3)))
PY
}

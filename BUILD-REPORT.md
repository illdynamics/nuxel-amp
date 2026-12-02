# Nuxel Amp v0.2.2 build report

## Scope and implementation
Based on the exact v0.2.1 GitHub-ready ZIP; retains the Python/PyGObject native
GTK4/GStreamer architecture, existing local DB and configuration, and the
undecorated title-bar fix. No browser runtime in the player.

- Five 24-band real-spectrum visualizations plus Off, with a large VIS panel.
  Bounded 48-frame waterfall history and peak hold/decay, no synthetic audio
  response, no new decoder or GPU dependencies. Not MilkDrop or PCM scope.
- Playback hold and standard MPRIS improvements; suspend-only GTK inhibitor
  enabled by default while requested playback is active, released on pause,
  stop or quit. No idle inhibitor. The OS may refuse or ignore this request.
- Optional OS-side custom Home lock-screen companion targets fixed Amp
  session-bus MPRIS status and Play/Pause. Inspect/apply separately; no root
  bridge changes, no track metadata or credential access. Patch matches the
  provided Nuxel snapshot. Does not support other players.
- Updated release metadata, docs and GitHub workflow. Added a real GTK/audio
  decoding/spectrum + session-bus smoke test to Fedora CI, using a generated
  WAV and synchronized fakesink (no actual sound card required).

## Executed locally
- Existing 13 plus 7 new Python unit tests: 20 passed.
- Python compileall passed. Existing SQLite tests emit connection cleanup
  ResourceWarnings (not new functional failures).
- Nuxel companion patch: git apply --check and application succeeded against
  exact extracted source files from the Nuxel ZIP. JS syntax checks passed.

## Not executed here
This environment lacks PyGObject, GTK4 introspection bindings, Fedora
rpmbuild and WebKit GTK development headers. The new GTK/GStreamer/MPRIS
runtime smoke test is included as a CI gate but has not run here. The native
Nuxel host patch is not compiled/deployed, and the actual phone lock screen,
screen-off audio, suspend inhibition, UI dimensions, and performance are
unverified. Do not claim a tested hardware or production release until
those checks pass. No RPM was requested or built in this turn.

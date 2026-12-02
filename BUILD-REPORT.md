# Nuxel Amp v0.2.5 — build and verification report

## Scope
Exact available v0.2.4 GitHub-ready source was used as the base. Six original
CPU-rendered vector presets were added: Event Horizon, Cyber Grid, Quantum
Bloom, Gravity Well, Acid Kaleidoscope and Pulse Nebula. All eight prior Studio
presets remain unchanged and retain their indices; five compact modes and Off
remain. Playback/DSP pipeline, session lifetime, volume, library, title-bar
behavior and settings were not changed. The new presets are not MilkDrop,
projectM or AVS compatibility. No external preset assets or GPU dependency.

## Validation
- 30/30 Python unittest tests passed, including existing regression tests,
  preserved preset indices, input reaction, finite geometry, bounded point
  counts, silence and full-scale inputs.
- Real Cairo rendering of all 14 presets at 420x760 and 960x540 with generated
  deterministic audio signals: 28 PNGs. Reproduce using tools/render_studio_previews.py.
- Node syntax check of updated lock-screen renderer passed.
- The original archive's CSS and credential gesture context differed from the
  previous patch. Fresh patch rebased onto the supplied Nuxel source while
  preserving credential logic; tested git apply and exact resulting content.
  Incremental 024-to-025 patch tested against a correspondingly rebased 024
  baseline; both paths produced identical files. Existing user branches may differ.
- Version, RPM spec, portable builder, native manifest, AppStream, README,
  CHANGELOG and lock-screen integration documentation updated.

## Limits
The v0.2.5 RPM and SRPM are built by the GitHub Actions workflow
(`.github/workflows/rpm.yml`) on Fedora 43 rather than with a local Podman
container. No GTK/GStreamer live session, physical install or device check was
performed. No CPU/battery benchmark on the phone. New compact lock-screen
rendering is a simplified representation and requires updated shell companion;
installing the application RPM alone cannot modify the lock screen. Old host
builds reject unknown visualizer IDs but standard MPRIS controls are
independent. Same-user bus opt-in remains as in 0.2.4. No authentication or
routing policy changes. Portable RPM unsigned; the GitHub workflow provides the
conventional Fedora build and runtime test gate.

- Portable RPM verified independently with libarchive: 37 entries
  matched byte-for-byte and mode-for-mode; header and payload digests passed.

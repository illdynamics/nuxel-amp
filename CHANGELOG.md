# Changelog

## 0.2.1 — 2026-12-02

### Fixed
- Removed GTK/compositor decorations from the main application window.
- Removed the redundant internal player title strip and its minimize/hide buttons, leaving more vertical room for playback controls and playlists.
- Kept the Equalizer and Playlist headers and the existing bottom navigation safe area.

### Packaging
- Updated all active release version metadata to 0.2.1.
- Retained the Fedora 43 GitHub Actions RPM/SRPM build workflow.
- Added two source-level window-decoration regression tests.

No playback, media library, configuration format or application ID changes.
Use MENU → Quit Nuxel Amp or Ctrl+Q to exit. Actual screen fit remains subject to device/window-manager verification.

## 0.2.0

Adaptive mobile and desktop player, seven-segment clock, virtualized 20,000-track playlist, SQLite FTS5, metadata scanning and optional call-state observer. See README.md and BUILD-REPORT.md for details and limitations.

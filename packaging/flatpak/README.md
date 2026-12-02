# Flatpak follow-up (not a built package)

Use the same GTK application ID and source. Package PyGObject, GStreamer
introspection bindings, and the required codecs inside a supported GNOME
runtime/SDK; do not rely on Fedora host libraries. Launch with the files
under `/app/share/nuxel-amp` and executable under `/app/bin` instead of `/usr`.
Use Wayland, optional fallback X11, PulseAudio-compatible audio socket,
`--own-name=org.mpris.MediaPlayer2.NuxelAmp`, and portal-based local file
selection. No blanket home access or network access for the offline build.
Do not install the Nuxel registry helper in a sandbox. Keep call awareness
disabled until a verified and reviewed D-Bus permission exists.

This directory is an integration plan, not an asserted buildable Flatpak.

# Optional custom Nuxel Home lock-screen integration (v0.2.2)

The player already exports standard MPRIS on the graphical user's session bus.
Phosh or any standard MPRIS client can use it without this patch. The supplied
Nuxel snapshot (ZIP comment `1cfe17362d6f6ac36545b48df66b017261ef0a3f`) uses a
custom Home penguin lock screen in `pwa/nuxel-home`, and the A45 native WebKit
host in `tools/s10plus/a45/nuxel-pwa-host.c`. The inspected custom screen has no
MPRIS media widget. An application RPM cannot safely change OS authentication
or add a custom shell widget by itself.

## Apply to Nuxel OS source separately

From the Nuxel OS repository root, with the player source elsewhere:

```sh
AMP=/absolute/path/to/nuxel-amp-source
PATCH="$AMP/packaging/nuxel/lockscreen/nuxel-amp-lockscreen.patch"
git apply --check "$PATCH"
git apply "$PATCH"
install -m 644 "$AMP/packaging/nuxel/lockscreen/amp-lockscreen.js" pwa/nuxel-home/js/amp-lockscreen.js
git diff --check
git status --short
```

If the check fails, stop and port the patch to the actual live host source;
do not force it. Rebuild the native host and deploy the Home assets together
through the normal Nuxel OS build/update procedure, including the Home service
worker/cache version if required by the current deployment. Verify the A45
host is still the deployed implementation; if a newer host replaced it, port
the fixed handlers there. Do not copy binaries over a live locked phone.
The patch is not automatically executed by the RPM or Fedora CI.

The patch adds a small Nuxel Amp Play/Pause card beneath the clock, excludes
that control from the existing swipe handler, and hides it when the credential
panel is open, display is off, or playback is stopped/unavailable. It sends
only three fixed operations to the Amp MPRIS service, without auto-start or
track metadata. No file paths, shell commands, credentials, unlock methods,
root bridge or authentication state changes. It uses asynchronous GDBus
requests with a one-second call timeout. Polling is limited to the visible,
locked, display-on state; no polling when the display-off class is set.
The existing iframe relay rejects the new method prefix. The host's existing
WebKit trust model still applies; this is not a new general-purpose security
boundary. Review host message origin/authorization on your actual build.

The host and player must run under the same graphical user's session D-Bus.
Do not add a system-bus proxy, root bridge grant or sudo to make this work.
If the host is on a different bus, fix the session integration first.

## Device acceptance checklist

As the graphical user, start Amp, open a local track and run:

```sh
busctl --user status org.mpris.MediaPlayer2.NuxelAmp
busctl --user get-property org.mpris.MediaPlayer2.NuxelAmp /org/mpris/MediaPlayer2 org.mpris.MediaPlayer2.Player PlaybackStatus
busctl --user call org.mpris.MediaPlayer2.NuxelAmp /org/mpris/MediaPlayer2 org.mpris.MediaPlayer2.Player Pause
busctl --user call org.mpris.MediaPlayer2.NuxelAmp /org/mpris/MediaPlayer2 org.mpris.MediaPlayer2.Player Play
```

1. Confirm Playing → Paused → Playing and audible output. Lock with the
   native navigation gesture; music continues and the card appears. Pause and
   resume without unlocking. Verify the lock flag stays set after both.
2. Test PIN, pattern and swipe modes. The card must not open the unlock panel,
   consume an unlock gesture or appear over credential controls.
3. Turn the screen off for 60 seconds and then five minutes; audio should
   continue if OS suspend policy honors the playback-only inhibitor. Verify
   analyzer redraws stop. If audio stops, inspect actual Nuxel suspend and audio
   routing policy; do not disable the lock or force the screen on.
4. Stop/Quit Amp: card disappears within the polling interval. Start VLC:
   card should stay hidden (this companion intentionally targets Amp only).
5. Test Bluetooth, phone calls and lock/unlock after deployment. Call-aware
   playback still depends on the configured verified call provider.

Validation here: patch applied cleanly to the exact snapshot and JS passed
Node syntax checking. Native WebKit host compilation, UI layout and physical
lock/screen-off tests are pending. Keep the existing known-good OS build for
rollback. No device or system authentication changes were performed here.

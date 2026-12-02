# NuxelAmp: implementation-ready build plan for a native GTK music player inspired by Winamp 5.33

iturn185967image2turn185967image0turn185967image1turn185967image3

NuxelAmp should be built as a **native GTK4 music player for Nuxel that recreates the spatial language, compactness and tactile character of the Winamp Classic interface without shipping Winamp artwork, logos or source-derived assets**. The recommended product is not a literal Windows Winamp port: it is a clean-room, Nuxel-native player whose desktop layout is immediately recognisable to people who remember Winamp, while its mobile layout preserves those visual cues in a touch-usable form.

The strongest implementation choice is **Rust + GTK4 + libadwaita where useful, GStreamer for playback/DSP, SQLite for the media library, and standard freedesktop interfaces such as MPRIS and XDG portals for OS integration**. This aligns with Nuxel's current documented architecture: Fedora 43 aarch64, Phosh/phoc, Wayland-only display, GTK4/libadwaita for native applications, Flatpak and XDG portals for sandboxing, and `nuxel-bridge` for capability-mediated system access. citeturn117537view2turn259222view0

The most important project-specific caveat is that the Nuxel repository and website are moving quickly and contain some internally inconsistent historical documentation. The GitHub repository currently presents an MIT licence, while the website's licence page says licence information is still being finalised and explicitly says the repository `LICENSE` is authoritative; the same page also reserves Nuxel branding and mascot assets unless separately licensed. citeturn103194view0turn462055view0 Developers should therefore treat the repository's actual `LICENSE` file as authoritative for code, but obtain explicit project-owner approval before redistributing Nuxel logo/mascot artwork.

## Verified Nuxel platform constraints and integration points

The current Nuxel project describes itself as an independent Fedora/GNOME-based mobile Linux system with no Android framework, running Phosh/phoc and a Wayland-only UI. Its current application model explicitly has two flavours: hardened WebKitGTK PWAs and native GTK4/libadwaita applications, with native applications used for hardware-critical and system-facing functions. The README specifically lists C and Python as existing native-app implementation languages, but nothing in the architecture prevents Rust from being used as long as the binary integrates through the same GTK, D-Bus, Flatpak and portal interfaces. citeturn117537view2

The most concrete currently working hardware target is the Samsung Galaxy S10+ (`SM-G975F`, `beyond2lte`) with Fedora 43 aarch64 userspace and systemd PID 1. Nuxel reports working touch, rotation, Wi-Fi, Bluetooth, speaker audio, Flatpak, USB networking and remote desktop on that device, while its current display path is unusual: the S10+ uses a 1440×3040 framebuffer and lacks `/dev/dri`, with a custom framebuffer presentation path instead of a conventional DRM/KMS stack. citeturn259222view0turn117537view3 That matters for NuxelAmp because the UI and visualiser should not assume cheap, unlimited GL compositing on every target.

The current target-device hierarchy is also important. The S10+ is the device Nuxel actually boots today; the Pixel 10 Pro XL is described as the eventual target but has not yet booted Nuxel; the Moto G7 Power is still a bring-up target. citeturn259222view0 Therefore the practical hardware acceptance target for the first player release should be the S10+, plus the project's UTM VM target, rather than waiting for the Pixel.

Nuxel's launcher behaviour is highly relevant to mobile UX. Recent repository notes state that foreground applications run immersive by default, with the top and bottom system bars hidden and restored by edge gestures; native applications retain a small bottom strip for navigation. citeturn117537view1 NuxelAmp should therefore avoid placing essential playback controls flush against the first 14–24 logical pixels of the bottom edge.

Nuxel also standardises on Flatpak rather than Snap, with XDG portals and a capability mediator used to constrain access to hardware, storage and system services. Its app-distribution documentation describes signed packages, declared permissions, desktop entries, icons, schemas and D-Bus services, and an application ID convention such as `org.nuxel.Calendar`. citeturn117537view2turn336091view0 The player should consequently use an ID such as:

```text
org.nuxel.Music
```

or, if you want to preserve the Winamp homage explicitly without using its trademark in the shipped application name:

```text
org.nuxel.Amp
```

The second is safer commercially. Internally, the project codename can remain `nuxelamp`.

### Branding verified versus proposed

Nuxel's own current release notes describe its UI design as a **navy ground, rounded cards, cyan accent and 40 px targets**. citeturn787522view5 The public site itself consistently presents Nuxel as a black/dark interface with bright blue/cyan lighting and iconography. citeturn259222view0 The exact authoritative hexadecimal palette is not published in the pages I could verify, so the following colour values should be treated as a **proposal rather than extracted brand constants**:

```text
--nuxel-bg-0:        #050709
--nuxel-bg-1:        #0A1015
--nuxel-panel:       #0D151B
--nuxel-panel-hi:    #16232B

--nuxel-cyan:        #00DFF7
--nuxel-cyan-hi:     #62F3FF
--nuxel-cyan-dim:    #008EA0
--nuxel-cyan-glow:   rgba(0, 223, 247, 0.22)

--nuxel-text:        #D6F7FA
--nuxel-text-muted:  #799AA2
--nuxel-grid:        #17343C

--nuxel-warning:     #FFB84D
--nuxel-error:       #FF5F69
```

Before visual freeze, these constants should be replaced by whatever palette is already canonical in Nuxel's source tree. The build should expose them through one theme file rather than hard-coding them across widgets.

## Winamp target: what exactly should be recreated

The phrase "Winamp 5.33 look" is ambiguous because Winamp 5 supported both **Classic skins** and **Modern skins**. The official Winamp documentation distinguishes them clearly: Classic skins follow the Winamp 2.x model and preserve a fixed player form, whereas Modern skins derive from the Winamp 3 skin model and can substantially change window shape, size, layout and behaviour. Winamp 5 supports both standards. citeturn967490search3turn967490search4

For this project, the correct default interpretation is **Winamp Classic**, because that is the iconic compact three-window UI most people associate with Winamp: main transport window, ten-band equaliser and playlist editor. The Classic skin architecture uses a 275-pixel-wide base geometry; surviving skin documentation describes a 275×116 main bitmap whose visible main-player window is 275×102, while the equaliser window is also 275×102. citeturn967490search8

Winamp 5.33 itself was released in the Winamp 5 generation and included fixes to both Classic and Modern-skin behaviour, which reinforces that "5.33" names a player version rather than one single visual style. citeturn967490search5

### Desktop design specification

The desktop mode should deliberately replicate the *composition* of Classic Winamp while replacing all artwork. Use a logical base unit of one "skin pixel" and render it at integer scaling whenever possible.

Recommended canonical desktop geometry:

```text
Main player:       275 × 116 skin px
Equaliser:         275 × 116 skin px
Playlist minimum:  275 × 232 skin px
Dock gap:          0 skin px
Window corner:     visually square / 1–2 px radius
```

The visible interaction geometry should follow the Classic layout:

```text
┌───────────────────────────────────────────┐
│ NUXEL AMP                   ─ □ ×         │  title strip
├───────────────────────────────────────────┤
│  ▶  02:41   █▅▇▃▅▂          320  44       │
│             ARTIST — TITLE                │
│  ─────── SEEK ─────────────────────       │
│  VOL ─────  BAL ────   EQ  PL            │
│  ◀   ▶   ‖   ■   ▶|   ⏏    SHUF REP      │
└───────────────────────────────────────────┘
┌───────────────────────────────────────────┐
│ NUXEL EQUALIZER                           │
│ ON AUTO                  PRESETS          │
│    │ │ │ │ │ │ │ │ │ │ │                │
│    ▪ ▪ ▪ ▪ ▪ ▪ ▪ ▪ ▪ ▪ ▪                │
│   PRE 60 170 310 600 1K 3K 6K 12K 16K   │
└───────────────────────────────────────────┘
┌───────────────────────────────────────────┐
│ NUXEL PLAYLIST                            │
│ 1  Artist — Track                    3:42 │
│ 2  Artist — Track                    5:03 │
│ 3  Artist — Track                    4:11 │
│                                           │
│ + ADD  − REM  SEL  MISC      13:24       │
└───────────────────────────────────────────┘
```

This geometry should be implemented as **one application window containing dockable panels**, not as three independent native top-level windows by default. Separate windows are nostalgic on a desktop, but they produce poor task-switching and touch behaviour on a phone. The desktop preference "Detach Winamp-style panels" can optionally create three toplevel windows later.

### Pixel-art visual rules

The nostalgia depends more on rendering rules than on exact sprites. Use crisp 1 px borders, inner highlights, bevel-like edges and deliberately low-detail controls. Avoid anti-aliased faux-metal textures. Every icon should be newly drawn using Nuxel motifs and simple line geometry.

At scale factor 1:

```text
Frame outer border         1 px
Frame inner highlight      1 px
Titlebar                   14 px
Primary transport buttons  23 × 18 px
Eject/open                 22 × 16 px
Slider thumb               11 × 11 px
Tiny status text           7–9 px visual cap height
```

Those transport and slider proportions track the documented Classic skin layout. citeturn967490search8

Do **not** copy `MAIN.BMP`, `CBUTTONS.BMP`, `TITLEBAR.BMP`, `PLEDIT.BMP`, `EQMAIN.BMP`, the Winamp lightning bolt or original logo. Instead, have a designer produce a clean-room sprite sheet against a written specification. Winamp's historical skin format itself consisted of replaceable bitmaps such as `pledit.bmp`, `eqmain.bmp`, control and titlebar images, which makes the same modular sprite concept useful here without copying those pixels. citeturn967490search6turn967490search8

A suggested internal asset structure is:

```text
assets/skin/
  chrome.png
  transport.png
  sliders.png
  digits.png
  indicators.png
  playlist-chrome.png
  eq-chrome.png
  glyphs.svg
```

Store source artwork separately as SVG/Aseprite/PNG layers, then generate deterministic runtime atlases during the build.

### Mobile adaptation

A literal 275×102 interface is unusably small on a modern phone, so mobile mode should preserve **shape and hierarchy**, not physical size.

For portrait widths below approximately 600 logical pixels:

```text
┌──────────────────────────────────┐
│ NUXEL AMP             ⋮          │
│ 02:41   █▅▇▃▅▂                    │
│ ARTIST — TITLE                   │
│ ━━━━━━━━━━━━━━━●━━━━━━           │
│                                  │
│  ◀◀      ▶/Ⅱ      ▶▶             │
│                                  │
│ [PLAYLIST] [EQ] [LIBRARY]        │
├──────────────────────────────────┤
│ 1  Track                  3:42   │
│ 2  Track                  5:03   │
│ 3  Track                  4:11   │
│ 4  Track                  3:56   │
│                                  │
│ + Add               ⋮ Options    │
└──────────────────────────────────┘
```

The classic main window becomes a fixed top card. Playlist, equaliser and library become full-width panes underneath it or swipeable views. The chrome remains deliberately Winamp-like, but touch targets should be at least 40 logical pixels because Nuxel itself already describes 40 px targets in its current design language. citeturn787522view5

The visual button can remain 18–24 px high inside a transparent 40–48 px hit target. Keyboard and pointer users should see a distinct focus ring; touch users should see a 60–100 ms pressed-state highlight. Long-pressing a track should open a GTK action menu rather than relying on a tiny "MISC" button.

HiDPI should use integer-scaled sprite atlases at ×1, ×2, ×3 and ×4. GTK should choose the nearest asset bucket. If fractional scaling is unavoidable, render the chrome to an intermediate integer surface and scale the assembled panel once, rather than resampling dozens of individual sprites independently.

## Recommended implementation stack and architecture

GTK4 is the clear choice over GTK3. Nuxel explicitly describes its native applications and shell as GTK4-based, while GTK itself documents GTK4 as a separate modern API/ABI generation and provides a GTK3→GTK4 migration path rather than positioning GTK3 as the preferred basis for new applications. citeturn117537view2turn106073search1 The GTK3 version of `gtk-layer-shell` is also in maintenance mode and its own project recommends GTK4 for new projects. citeturn519168search4

I would use **Rust rather than C or Python** for this particular application. Nuxel itself currently uses native GTK C/Python, so C would offer maximum stylistic consistency with the existing codebase. citeturn117537view2 However, a music player has long-lived background state, pipeline callbacks, asynchronous library scanning, D-Bus interfaces and substantial state synchronization. Rust reduces memory-lifetime risk substantially without giving up native GTK or GStreamer bindings. Fedora 43 ships Rust, GTK4 Rust bindings and GStreamer Rust bindings, so this does not require inventing a non-Fedora toolchain. Fedora 43's published packages include Rust 1.x, `rust-gtk4-devel`, `rust-gstreamer-*` packages and the underlying GTK/GStreamer libraries. citeturn883266search16turn653236search6turn883266search11

Libadwaita should be used selectively rather than visually. Its adaptive layout primitives and preference/dialog infrastructure are useful, but the visible player chrome should be custom GTK widgets and CSS so that Adwaita styling does not dilute the Winamp aesthetic. Fedora 43 provides libadwaita 1.8.x and GTK 4.20.x. citeturn653236search0turn653236search1

### Module boundaries

Use one process and explicit internal modules:

```text
src/
├── main.rs
├── application.rs
├── config.rs
│
├── playback/
│   ├── mod.rs
│   ├── engine.rs
│   ├── pipeline.rs
│   ├── queue.rs
│   ├── equalizer.rs
│   ├── spectrum.rs
│   └── stream.rs
│
├── library/
│   ├── mod.rs
│   ├── db.rs
│   ├── scanner.rs
│   ├── metadata.rs
│   ├── artwork.rs
│   ├── playlists.rs
│   └── search.rs
│
├── integration/
│   ├── mpris.rs
│   ├── media_keys.rs
│   ├── portals.rs
│   ├── inhibit.rs
│   ├── nuxel_bridge.rs
│   └── notifications.rs
│
├── ui/
│   ├── main_window.rs
│   ├── adaptive.rs
│   ├── player_panel.rs
│   ├── playlist_panel.rs
│   ├── equalizer_panel.rs
│   ├── library_view.rs
│   ├── spectrum_widget.rs
│   ├── sprite.rs
│   └── actions.rs
│
└── model/
    ├── track.rs
    ├── playlist.rs
    └── player_state.rs

resources/
├── org.nuxel.Amp.gresource.xml
├── ui/
├── css/
└── skin/

data/
├── org.nuxel.Amp.desktop
├── org.nuxel.Amp.metainfo.xml
├── org.nuxel.Amp.gschema.xml
└── icons/

packaging/
├── flatpak/
├── rpm/
└── nuxel/
```

The central architectural rule is that UI widgets never manipulate GStreamer directly. `PlaybackEngine` owns the pipeline and emits high-level events such as `TrackChanged`, `PositionChanged`, `Buffering`, `Error` and `SpectrumFrame`. `PlayerState` translates those events into GTK-observable state. MPRIS drives the same command surface as the UI.

A minimal command interface should look like:

```rust
pub enum PlayerCommand {
    Play,
    Pause,
    Toggle,
    Stop,
    Next,
    Previous,
    SeekTo(std::time::Duration),
    SeekBy(i64),
    SetVolume(f64),
    SetShuffle(bool),
    SetRepeat(RepeatMode),
    LoadTrack(TrackId),
    SetEqBand { band: usize, gain_db: f64 },
}
```

The UI sends commands through a GLib channel; playback emits state back to the main context. No streaming-thread callback should mutate GTK state directly.

## Audio, library and system behaviour

GStreamer should provide playback rather than direct PipeWire APIs. PipeWire explicitly supports GStreamer applications, and this keeps the player independent of Nuxel's specific audio-routing implementation. citeturn106073search24 Use `playbin3` initially because it provides stream discovery, URI playback and gapless handover through `about-to-finish`; GStreamer has documented this gapless path for years. citeturn106073search5turn106073search7

The basic playback topology should be:

```text
URI
 │
playbin3
 │
 └── audio-filter:
      audioconvert
        ↓
      audioresample
        ↓
      equalizer-10bands
        ↓
      spectrum
        ↓
      queue
        ↓
      autoaudiosink / PipeWire-selected sink
```

GStreamer's `equalizer-10bands` supplies ten IIR bands across roughly 30 Hz–15 kHz, matching the conceptual Winamp ten-band EQ closely enough for the first release. citeturn110255search0 If you want exact Winamp-labelled centre frequencies such as 60, 170, 310, 600 Hz, 1, 3, 6, 12, 14 and 16 kHz, use `equalizer-nbands`, whose band centre, width and gain are configurable. citeturn110255search6

The spectrum display should use GStreamer's `spectrum` analyser and render the resulting magnitude values itself in GTK. The element emits frequency-band magnitudes in dB as structured bus messages. citeturn110255search2 That is substantially lighter than rendering a whole video visualiser pipeline and allows you to reproduce the familiar 16–32 vertical Winamp analyser bars efficiently.

Recommended spectrum budget on mobile:

```text
Bands             24
Update rate       20 Hz active
Update rate        5 Hz when obscured
Update rate        0 Hz screen-off
Floor             -60 dB
Peak hold          300 ms
Peak decay         12 dB/s
```

For battery efficiency, suspend spectrum analysis entirely when the app is not visible unless a visualiser is explicitly running on an external display.

### Media-library storage

Use SQLite with WAL mode and FTS5. Fedora's SQLite build includes FTS5, and Fedora 43 provides SQLite 3.50.x. citeturn883266search0turn883266search2

Proposed schema:

```sql
CREATE TABLE track (
    id              INTEGER PRIMARY KEY,
    uri             TEXT UNIQUE NOT NULL,
    title           TEXT,
    artist          TEXT,
    album           TEXT,
    album_artist    TEXT,
    genre           TEXT,
    track_no        INTEGER,
    disc_no         INTEGER,
    duration_ns     INTEGER,
    bitrate         INTEGER,
    sample_rate     INTEGER,
    modified_ns     INTEGER,
    file_size       INTEGER,
    artwork_key     TEXT
);

CREATE VIRTUAL TABLE track_fts USING fts5(
    title, artist, album, album_artist, genre,
    content='track',
    content_rowid='id'
);

CREATE TABLE playlist (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    created_ns INTEGER NOT NULL
);

CREATE TABLE playlist_item (
    playlist_id INTEGER NOT NULL,
    position INTEGER NOT NULL,
    track_id INTEGER NOT NULL,
    PRIMARY KEY (playlist_id, position)
);
```

Metadata extraction can initially use GStreamer's tag system, which avoids another library dependency for standard tags. TagLib is available in Fedora 43 if you later need richer tag editing. citeturn883266search1

The initial supported file set should be whichever codecs are present in the Nuxel image through its GStreamer plugin set; do not claim support based only on filename extensions. At app start, query GStreamer element availability and expose a diagnostics page.

Playlist support should include M3U/M3U8 in the first release, with PLS later. Winamp 5.33 itself used M3U8 for Unicode playlist paths, so M3U8 is an especially appropriate compatibility choice. citeturn967490search5

### Streaming

HTTP(S) radio streams are appropriate, but should be **off-network by default unless the user opens a network URL or enables a radio feature**, in keeping with Nuxel's opt-in philosophy. Nuxel explicitly describes network and automation features as user-owned switches rather than ambient services. citeturn787522view6

For v1, implement direct HTTP(S) audio URLs and playlists only. Do not build Spotify, proprietary services or podcast syncing into the core. Streaming introduces network permissions and background data usage, so it should be isolated behind an explicit capability in the Nuxel manifest.

### MPRIS, lock screen and media keys

MPRIS is mandatory, not optional. MPRIS 2 provides the standard D-Bus playback-control interface for Linux media players. citeturn106073search0 Phosh already has an MPRIS media-player widget and exposes MPRIS in its lockscreen information page. citeturn848725search18turn848725search20

Implement:

```text
org.mpris.MediaPlayer2
org.mpris.MediaPlayer2.Player
org.mpris.MediaPlayer2.TrackList
org.mpris.MediaPlayer2.Playlists    later, if useful
```

Populate at minimum:

```text
PlaybackStatus
LoopStatus
Rate
Shuffle
Metadata
Volume
Position
CanGoNext
CanGoPrevious
CanPlay
CanPause
CanSeek
```

Metadata should contain title, album, artist, duration and a `file://` artwork cache URI.

Hardware media keys should normally route through the desktop environment/MPRIS rather than by grabbing input events. If Nuxel later exposes dedicated media-key semantics through `nuxel-bridge`, add a provider behind the same integration interface.

### Background playback and suspend

Closing the main window should not terminate playback; it should hide the UI while the `GtkApplication` continues running. Explicit Quit should stop playback and exit.

Do **not** permanently block system suspend just because music is playing. Mobile systems need to be able to turn the screen off and idle efficiently. Use the XDG Inhibit portal only where Nuxel's audio stack actually requires an active session, and preferably request idle inhibition rather than system-sleep inhibition. The portal supports independent flags for logout, user switch, suspend and idle. citeturn848725search0turn848725search6

If real S10+ testing proves audio stops on suspend, Nuxel should solve that at the OS/audio policy level rather than making every player hold a permanent suspend blocker.

## Build, dependencies, packaging and representative code

Nuxel currently runs Fedora 43 on its working S10+ target. Fedora 43's package catalogue lists GTK4 4.20.4, libadwaita 1.8.8 and GStreamer 1.26.11. citeturn653236search0turn653236search1turn653236search3 Those are the sensible baseline versions to design against. Avoid depending on APIs newer than GTK 4.20 or libadwaita 1.8 until Nuxel upgrades its base image.

Recommended development packages:

```bash
sudo dnf install \
  rust cargo \
  gtk4-devel \
  libadwaita-devel \
  glib2-devel \
  gstreamer1-devel \
  gstreamer1-plugins-base-devel \
  gstreamer1-plugins-base \
  gstreamer1-plugins-good \
  pipewire-gstreamer \
  sqlite-devel \
  meson ninja-build \
  desktop-file-utils \
  libappstream-glib
```

Fedora publishes `gtk4-devel`, `libadwaita-devel`, `gstreamer1-devel`, `gstreamer1-plugins-base-devel`, `pipewire-gstreamer` and `sqlite-devel`; package subversions will move, so the project should depend on minimum API versions rather than exact RPM NEVRAs. citeturn653236search0turn653236search1turn653236search2turn653236search4turn883266search0

For Cargo:

```toml
[dependencies]
gtk = { package = "gtk4", version = "0.10" }
adw = { package = "libadwaita", version = "0.8" }
glib = "0.21"
gio = "0.21"
gstreamer = "0.24"
gstreamer-audio = "0.24"
rusqlite = "0.38"
serde = { version = "1", features = ["derive"] }
serde_json = "1"
anyhow = "1"
thiserror = "2"
```

Those crate versions should be locked only after building against the actual Fedora 43/Nuxel SDK image; Fedora 43's packaged GTK Rust bindings are in the 0.10 series and GStreamer Rust bindings in the 0.24 series, which makes this a plausible baseline rather than a speculative latest-version choice. citeturn653236search6turn883266search11

### GStreamer skeleton

Representative Rust shape:

```rust
use gstreamer as gst;
use gst::prelude::*;

pub struct PlaybackEngine {
    playbin: gst::Element,
    equalizer: gst::Element,
    spectrum: gst::Element,
}

impl PlaybackEngine {
    pub fn new() -> anyhow::Result<Self> {
        gst::init()?;

        let playbin = gst::ElementFactory::make("playbin3")
            .name("player")
            .build()?;

        let eq = gst::ElementFactory::make("equalizer-10bands")
            .name("eq")
            .build()?;

        let spectrum = gst::ElementFactory::make("spectrum")
            .name("spectrum")
            .property("bands", 24i32)
            .property("threshold", -60i32)
            .property("post-messages", true)
            .build()?;

        let bin = gst::Bin::new();

        let convert = gst::ElementFactory::make("audioconvert").build()?;
        let resample = gst::ElementFactory::make("audioresample").build()?;
        let sink = gst::ElementFactory::make("autoaudiosink").build()?;

        bin.add_many([&convert, &resample, &eq, &spectrum, &sink])?;

        gst::Element::link_many([
            &convert, &resample, &eq, &spectrum, &sink
        ])?;

        let pad = convert.static_pad("sink").unwrap();
        let ghost = gst::GhostPad::with_target(&pad)?;
        ghost.set_active(true)?;
        bin.add_pad(&ghost)?;

        playbin.set_property("audio-sink", &bin);

        Ok(Self {
            playbin,
            equalizer: eq,
            spectrum,
        })
    }

    pub fn play_uri(&self, uri: &str) {
        self.playbin.set_property("uri", uri);
        let _ = self.playbin.set_state(gst::State::Playing);
    }
}
```

A production implementation should handle pipeline errors, state transitions, buffering, tag messages, stream changes, EOS and `about-to-finish`. GStreamer specifically documents `about-to-finish` as the gapless mechanism for playback elements. citeturn106073search3turn106073search4

### Build commands

For the first implementation, Cargo alone is sufficient:

```bash
cargo build
cargo test
cargo run
```

For desktop assets, schemas, AppStream metadata and install rules, wrap Cargo in Meson:

```bash
meson setup build
meson compile -C build
meson test -C build
meson install -C build
```

Meson should call Cargo with a controlled `CARGO_TARGET_DIR` and install only the resulting binary and resources.

### Flatpak manifest

Nuxel currently documents `org.gnome.Platform//46` as its Flatpak base. citeturn117537view2 That is old relative to the Fedora 43 host libraries, so test this carefully: if the player is installed as a Flatpak, its GTK/GStreamer versions come from the Flatpak runtime, not Fedora 43.

Minimal permission model:

```yaml
finish-args:
  - --share=ipc
  - --socket=wayland
  - --socket=pulseaudio
  - --talk-name=org.freedesktop.portal.Desktop
  - --own-name=org.mpris.MediaPlayer2.NuxelAmp
```

Do not give it blanket `--filesystem=home`. Use the document portal/file chooser for user-selected files and an explicit music-directory permission if Nuxel's policy supports it. Nuxel's app-distribution model explicitly prefers fine-grained declared permissions rather than ambient filesystem/device trust. citeturn336091view0

For local music-library scanning, the cleanest Nuxel integration is likely a dedicated `music` or `storage-media` capability mediated by `nuxel-bridge`. That capability does **not appear to be documented today**, so treat this as a proposal and coordinate it with the Nuxel bridge maintainers.

### RPM

RPM is useful for development and system-image integration even if user installation ultimately goes through Flatpak.

Spec dependencies:

```spec
BuildRequires: rust
BuildRequires: cargo
BuildRequires: gtk4-devel
BuildRequires: libadwaita-devel
BuildRequires: gstreamer1-devel
BuildRequires: gstreamer1-plugins-base-devel
BuildRequires: sqlite-devel

Requires: gtk4
Requires: libadwaita
Requires: gstreamer1
Requires: gstreamer1-plugins-base
Requires: gstreamer1-plugins-good
```

Runtime decoder packages should preferably be image-owned rather than duplicated in the app RPM.

### Nuxel image integration

Nuxel's top-level build is driven by `images/build.sh`, with `make build`, `make validate` and `make ci` wiring real artifacts into `build/output`. citeturn787522view4 The player should integrate as a standalone source package and then be pulled into the Nuxel image explicitly rather than living inside `shell/` unless maintainers want it to be a core system application.

For a core-image inclusion:

```text
Nuxel repo
└── external/nuxelamp/         or submodule/source archive
    ↓
image rootfs package list
    ↓
org.nuxel.Amp RPM
    ↓
desktop file + icon + AppStream metadata
```

The build gate should assert:

```text
binary exists
desktop entry validates
icon exists
GSettings schema compiles
MPRIS name can be acquired
GStreamer playbin3 exists
equalizer-10bands exists
spectrum exists
required codecs match declared support
```

## Testing, licensing, roadmap and acceptance criteria

Testing should be layered because Nuxel itself follows a VM-first and hardware-after-gates workflow. citeturn117537view2

Unit tests should cover queue semantics, shuffle repeatability, repeat-one/repeat-all, playlist parsing, database migration, URI canonicalisation, metadata merging and EQ-preset serialisation. Integration tests should spin up GStreamer with short generated WAV/FLAC/Ogg samples, verify state transitions, seek accuracy and gapless callbacks, and use an isolated D-Bus session to validate MPRIS methods.

UI tests should run at:

```text
275 × 116        classic component snapshot
550 × 464        full classic stack
360 × 800        narrow mobile
414 × 896        Nuxel VM-style phone size
720 × 1440       Nuxel UTM VM
1440 × 3040      S10+ framebuffer resolution
1920 × 1080      desktop
```

Nuxel's own VM documentation currently uses phone-resolution testing and its README mentions both 414×896 bootstrap commands and a 720×1440 UTM target. citeturn117537view2turn117537view3

The CI matrix should include:

```text
cargo fmt --check
cargo clippy -- -D warnings
cargo test
meson setup + compile
desktop-file-validate
appstreamcli validate
flatpak-builder --stop-at=nuxelamp
RPM build in Fedora 43 container/chroot
GTK screenshot regression tests
MPRIS D-Bus smoke test
GStreamer element availability test
```

### Performance targets

Proposed S10+ acceptance budgets:

```text
Paused, UI visible          < 2% one CPU core average
Playing, screen off         < 2% one CPU core average
Playing, UI visible         < 5%
Spectrum active             < 8%
RSS after large library     < 150 MB
Idle wakeups                < 10/s when screen off
Seek response               < 150 ms local file
UI frame target             60 fps when active
```

The screen-off profile matters because Nuxel has already encountered idle-CPU regressions from repeatedly relinking display hardware, so the player should be designed to stop animation timers aggressively when hidden. citeturn117537view0

### Accessibility acceptance

The Winamp visual layer should never become the semantic layer. Every button needs a GTK accessible name and state; sliders expose numeric values; track rows expose title, artist and duration separately; focus order follows reading order; keyboard shortcuts work without mouse precision; and high-contrast mode can disable decorative borders and glow.

Minimum shortcuts:

```text
Space        Play/pause
Ctrl+O       Open files
Ctrl+L       Open URL
Ctrl+P       Preferences
Ctrl+E       Equaliser
Ctrl+J       Jump/search track
Left/Right   Seek ±5 s
Up/Down      Volume
Ctrl+Q       Quit
```

"Classic mode" may use low-resolution pixel fonts, but an accessibility preference should switch song/playlist text to the system font while retaining the skin chrome.

### Clean-room and trademark strategy

The strongest legal approach is **reimplementation from observed behaviour and published skin geometry, with entirely new Nuxel artwork**. Classic Winamp's appearance and asset organisation are well documented publicly, but its original images and branding should not be copied into the application. citeturn967490search8turn967490search9

The Winamp name is still an active commercial mark; for example, Canada's trademark registry lists WINAMP as an active registered mark owned by Targetspot SA, and Winamp's own corporate material describes the Winamp brand as an active business asset. citeturn771580search3turn771580search5 Avoid shipping under names such as "Winamp for Nuxel", "Nuxel Winamp" or an app icon containing the lightning-bolt logo without permission.

The historic Winamp code is also not a convenient reuse path: the published collaborative licence restricts distribution of modified versions, so clean-room behaviour reimplementation is technically and legally much cleaner than incorporating Winamp source. citeturn771580search1

Recommended public naming:

```text
Product:       Nuxel Amp
Package:       org.nuxel.Amp
Theme name:    Classic Cyan
Description:   “A compact native music player inspired by classic desktop players.”
```

Documentation can factually state that the UI is inspired by the classic Winamp-era player style, but the product itself should not imply endorsement.

Nuxel brand reuse also needs care: the project's own site says its penguin artwork, logo, name and marks are project assets and not automatically licensed by the website code. citeturn462055view0 Since this is intended as a Nuxel first-party application, that may be straightforward internally, but the repository should still contain an explicit asset licence or approval record.

### Phased roadmap

**Foundation phase — priority P0.** Create GTK application shell, Cargo/Meson build, app ID, resource bundle, Nuxel-dark theme tokens and responsive breakpoint system. Add a fake-player state machine so the full UI can be implemented without GStreamer. Acceptance: starts on Fedora 43/GTK4, 360×800 through desktop layouts work, keyboard navigation is complete, no image is copied from Winamp.

**Playback phase — priority P0.** Add GStreamer `playbin3`, local file open, play/pause/stop/seek, volume, queue, EOS handling, metadata and error reporting. Acceptance: MP3/FLAC/Ogg playback succeeds wherever the installed GStreamer plugin set supports those codecs; seek, next and previous are race-free; closing the window does not stop playback.

**Classic-skin phase — priority P0.** Implement custom pixel chrome, digit display, scrolling title, transport sprite states, slider rendering, playlist editor and exact 275-based desktop geometry. Acceptance: screenshot diffs remain within the project's own clean-room reference spec at ×1 and ×2 scale; no Winamp pixels are in the source tree.

**Mobile phase — priority P0.** Add portrait adaptive composition, 40+ px touch targets, swipe/navigation panes and bottom-edge safe zone. Acceptance: every playback function is usable one-handed at 360 logical pixels wide; no control collides with Nuxel's immersive navigation strip. Nuxel's current native UI uses 40 px targets, making that a sensible minimum. citeturn787522view5

**DSP and nostalgia phase — priority P1.** Add ten-band EQ, preset storage, spectrum/oscilloscope modes, peak hold, balance, time-remaining display and double-size desktop mode. Acceptance: EQ bands audibly change playback; analyser drops to zero CPU updates when hidden.

**Library phase — priority P1.** Add SQLite database, folder scan, FTS search, album artwork cache, playlists and M3U8 import/export. Acceptance: 20,000-track synthetic library loads without blocking GTK main loop; second scan is incremental; moved/deleted files reconcile correctly.

**System integration phase — priority P0 before default installation.** Add MPRIS, Phosh lock-screen controls, media keys, portals, notifications and background behaviour. Acceptance: Phosh can pause, resume, skip and raise the application through MPRIS; lock-screen metadata matches currently playing track. Phosh's media widget is specifically designed to control MPRIS players. citeturn848725search18

**Nuxel packaging phase — priority P0 before release.** Add RPM, Flatpak manifest, Nuxel permission manifest and image integration. Acceptance: app installs into Nuxel's app grid, permissions are least-privilege, Flatpak and system builds expose the same behaviour, and `make ci` in Nuxel catches a missing or broken player artifact. Nuxel's current app-distribution design requires signed manifests and explicit permissions. citeturn336091view0

**Polish phase — priority P1.** Add detachable desktop panels, optional Winamp-style window snapping, visualiser variants, stream URLs, import/export preferences and alternate Nuxel skins. Modern-Winamp-inspired layouts can live here as an optional theme rather than becoming the default, preserving the Classic/Modern distinction documented by Winamp itself. citeturn967490search4

The P0 release should therefore mean: **native GTK4, clean-room Classic-style Nuxel UI, touch-first adaptive layout, local playback, queue and playlists, working equaliser/spectrum, MPRIS/Phosh integration, screen-off playback, Fedora 43/Nuxel packaging, and verified S10+ plus VM acceptance**. Everything else—detached panels, internet radio directory, advanced visualisers, tag editing and Modern-skin-style themes—belongs after that baseline is stable.
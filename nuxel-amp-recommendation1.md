**Absolutely — I would build Nuxel Amp as a native GTK4 application, with Rust and GStreamer, and make it available for both Nuxel and regular desktop Linux.** Hehe, you could have your own Nuxel-themed Winamp running on your Fedora workstation as well.

After inspecting your attached build plan, both concept images and the relevant parts of the Nuxel repository, I think this is an especially good candidate for a native application rather than a PWA.

There is one important distinction, though: **GTK and Flatpak are not mutually exclusive.**

- **GTK4** is the framework used to build the application and its interface.
- **Flatpak** is a distribution and sandboxing mechanism.
- **PWA** is a web-based application architecture, which can itself be distributed through Flatpak.

You can therefore build Nuxel Amp once in GTK4 and distribute it in multiple formats without maintaining separate applications.

## **1. Comparing the three Nuxel application types**

These are my architectural suitability scores specifically for **Nuxel Amp**, not measured performance benchmarks.

**Native GTK4**

Direct native Linux integration

# **98/100**

**GTK4 packaged as Flatpak**

Portable and sandboxed native application

# **92/100**

**PWA / WebKitGTK**

Web-based application

# **57/100**

| Feature                      | Native GTK4          | GTK4 Flatpak         | PWA                    |
| ---------------------------- | -------------------- | -------------------- | ---------------------- |
| CPU efficiency potential     | Excellent            | Excellent            | Moderate               |
| Memory efficiency            | Excellent            | Good                 | Moderate               |
| Battery efficiency potential | Excellent            | Excellent            | Moderate               |
| Startup speed                | Excellent            | Good                 | Moderate               |
| Winamp-style custom UI       | Excellent            | Excellent            | Excellent              |
| Native audio processing      | Excellent            | Excellent            | Limited                |
| Ten-band equalizer           | Native               | Native               | Web Audio API          |
| Large music libraries        | Excellent            | Excellent            | Good                   |
| Background playback          | Native               | Requires integration | More complicated       |
| Bluetooth audio              | Excellent            | Excellent            | Indirect               |
| Lock-screen controls         | MPRIS                | MPRIS                | Requires integration   |
| Fedora compatibility         | Excellent            | Excellent            | Good                   |
| Application isolation        | Requires confinement | Excellent            | Excellent if sandboxed |
| Cross-distribution support   | Good                 | Excellent            | Good                   |

Flatpak does not inherently make the playback engine slower. Most of the differences concern startup, storage, permissions and runtime dependencies.

## **2. What I found inside the Nuxel repository**

I inspected the relevant source files and documentation within your 405 MB ZIP containing 21,508 archive entries.

Your existing architecture already provides most of the foundations required.

| Component                         | Available in Nuxel    |
| --------------------------------- | --------------------- |
| Fedora 43 ARM64 userspace         | Yes                   |
| GTK4                              | Yes                   |
| Libadwaita                        | Yes                   |
| Wayland / Phoc                    | Yes                   |
| PipeWire                          | Yes                   |
| WirePlumber                       | Yes                   |
| Native application launcher       | Yes                   |
| Application permission registry   | Yes                   |
| Per-application firewall          | Yes                   |
| Flatpak infrastructure            | Yes                   |
| Native ARM64 build infrastructure | Yes                   |
| GStreamer dependencies            | Verify and extend     |
| Nuxel Amp MPRIS integration       | To implement          |
| Media interruption during calls   | To implement and test |

Relevant repository files I checked include:

- `shell/nuxel-shell/meson.build`
- `shell/nuxel-shell/build-native-apps.sh`
- `configs/nuxel/app-registry/app_registry.json`
- `pwa/nuxel-common/app-registry.json`
- `images/config/packages.yml`
- `docs/app-store.md`
- `docs/pwa-model.md`
- `services/nuxel-s10/wireplumber/99-nuxel-s10.conf`
- `services/nuxel-s10/bin/nuxel-flatpak-vlc`

Interestingly, your `docs/app-store.md` explicitly defines three package types:

| Type            | Format      |
| --------------- | ----------- |
| Nuxel native    | `.nuxel`    |
| Flatpak wrapper | `.flatpak`  |
| PWA manifest    | `.pwa.json` |

Your proposed player fits perfectly into the first category, while also being suitable for Flatpak distribution.

There is some historical inconsistency in the repository regarding Flatpak support. Older files describe kernel namespace blockers, while newer release notes record working Bubblewrap sandboxes and repaired Flatpak audio access. I would therefore support Flatpak, but not make it the only installation method.

## **3. The architecture I would choose**

# ***Nuxel Amp***

One native codebase · Multiple platforms

| Layer                | Technology                        |
| -------------------- | --------------------------------- |
| Programming language | Rust                              |
| GUI                  | GTK4                              |
| Adaptive layout      | Selective libadwaita              |
| Custom skin          | GTK CSS + original SVG/PNG assets |
| Audio engine         | GStreamer                         |
| Audio routing        | PipeWire / WirePlumber            |
| Equalizer            | GStreamer DSP                     |
| Spectrum analyzer    | GStreamer + custom GTK rendering  |
| Music database       | SQLite + FTS5                     |
| System integration   | MPRIS / D-Bus                     |
| Build system         | Cargo + Meson                     |
| Architectures        | ARM64 + x86-64                    |
| Android dependencies | **Zero**                          |
| Browser dependencies | **Zero**                          |

This is also largely what your attached research plan recommends, so I would retain its fundamental architecture.&#x20;

deep-research-report (8).md



## **4. Can GTK4 actually recreate your concept image?**

**Yes. GTK applications do not have to look like standard GNOME applications.**

You can create your own window decorations, metallic bevels, cyan borders, seven-segment displays, sliders, buttons and spectrum analyzer.

**Nuxel mobile mode**

Touch-friendly controls, fixed player and switchable panels.

**Fedora desktop mode**

Classic compact three-panel Winamp-style layout.

Illustrative responsive layouts based on your supplied concept artwork.

I would use one GTK window with three dockable panels by default and optionally allow separate windows on desktop later.

Your desktop edition could feel like classic Winamp, while the mobile edition would retain the same skin, engine and functionality without forcing tiny desktop-sized buttons onto a touchscreen.

## **5. Performance considerations specifically for Nuxel**

Given your current efforts to significantly optimize Nuxel, I would make performance a requirement from the very first commit, not something to fix afterwards.

The S10+ repository documents partial GPU acceleration, but it still lacks the conventional `/dev/dri` presentation path. That makes efficient UI rendering particularly important.

| Performance feature         | Implementation                     |
| --------------------------- | ---------------------------------- |
| Spectrum analyzer           | 20 FPS mobile, configurable        |
| Spectrum when screen is off | Completely disabled                |
| Animations when minimized   | Completely disabled                |
| Music folder monitoring     | Event-driven, not constant polling |
| Playlist rendering          | Virtualized GTK ListView           |
| Metadata scanning           | Background worker                  |
| Artwork                     | Lazy loading and bounded cache     |
| Audio playback              | Native GStreamer threads           |
| Idle timers                 | Removed wherever possible          |
| GPU requirement             | None mandatory                     |
| Startup services            | None required                      |
| Telemetry                   | None                               |

### **Proposed performance targets**

Screen-off playback CPU

# **1–2%**

Of one CPU core

Visible playback CPU

# **< 5%**

Without active spectrum

Cold startup

# **< 1 s**

Desired target

Memory target

# **60–100 MB**

Ordinary playback

Hidden spectrum refreshes

# **0 FPS**

No unnecessary rendering

Browser processes

# **0**

Fully native application

These are proposed engineering targets, not verified measurements. Actual performance must be measured on the physical S10+, particularly with software rendering and different audio codecs.

## **6. One important addition missing from the build plan**

**Native telephony audio interruption management.**

Now that Nuxel has its own telephony stack, Nuxel Amp needs to behave properly as a phone media player.

When a call arrives, it should pause music, release or suspend its playback stream as appropriate and allow Nuxel to take control of the audio routing. When the call ends, the OS should restore the correct route and Nuxel Amp should resume playback if it was previously playing and the user allows automatic resumption.

This should work with:

- Phone speaker and earpiece
- Bluetooth headphones
- Bluetooth hands-free calling
- Incoming and outgoing calls
- Screen-off playback
- Lock-screen controls

The player must never directly manipulate the Shannon modem, ALSA hardware mixer or telephony-specific audio paths. It should cooperate with the existing Nuxel audio stack.

I would keep Nuxel-specific call awareness inside an optional integration module so that this functionality does not create dependencies on Nuxel when running on Fedora.

## **7. Make it a separate project!**

Rather than integrating the entire player directly inside the Nuxel OS repository, I would create a dedicated repository, for example:

`github.com/illdynamics/nuxel-amp`

Proposed structure:

```
nuxel-amp/
├── Cargo.toml
├── Cargo.lock
├── meson.build
├── src/
│   ├── playback/
│   ├── equalizer/
│   ├── spectrum/
│   ├── library/
│   ├── playlists/
│   ├── ui/
│   │   ├── desktop/
│   │   ├── mobile/
│   │   └── widgets/
│   └── integration/
│       ├── linux/
│       ├── mpris/
│       └── nuxel/
├── assets/
│   ├── mascot/
│   ├── icons/
│   ├── sounds/
│   └── skins/
│       └── classic-cyan/
├── packaging/
│   ├── nuxel/
│   ├── rpm/
│   └── flatpak/
├── tests/
├── benchmarks/
└── docs/
```

Then Nuxel itself only needs to integrate the built package, register the application, install its dependencies and provide the relevant permissions.

This also makes it possible to independently release and update Nuxel Amp without releasing an entire new Nuxel OS version.

## **8. Distribution possibilities**

| Platform            | Package                      | Priority |
| ------------------- | ---------------------------- | -------- |
| Nuxel S10+          | Native ARM64                 | P0       |
| Nuxel future phones | Native ARM64                 | P0       |
| Fedora Workstation  | RPM x86-64                   | P0       |
| Fedora ARM64        | RPM aarch64                  | P0       |
| Ubuntu / Debian     | Flatpak                      | P1       |
| Arch Linux          | Flatpak / AUR                | P1       |
| Linux Mint          | Flatpak                      | P1       |
| Steam Deck          | Flatpak                      | P1       |
| Flathub             | Universal Linux distribution | P1       |

You could potentially turn Nuxel Amp into a standalone open-source Linux application that attracts users who have never even heard of Nuxel OS.

People might install the music player simply because they miss Winamp, and discover Nuxel through it.

## **9. Would I change the attached build plan?**

I would keep approximately 90% of it. The main changes I would make are to explicitly prioritize:

- Standalone GTK4 application rather than a Nuxel-exclusive application.
- Desktop and mobile support from day one.
- Native Nuxel and Fedora RPM packages first.
- Flatpak distribution afterwards.
- Telephony interruption management.
- Strict CPU, memory and battery regression tests.
- A software-rendering-friendly skin engine.
- No mandatory Nuxel-specific dependencies.
- No always-running background daemon.
- Optional network access for internet radio.
- Original, interchangeable skins.
- Your penguin mascot and custom startup voiceover.

I have reviewed the relevant architectural portions of the ZIP, rather than auditing all 21,508 entries individually. GStreamer codec availability, actual performance, screen-off playback and telephony interaction remain to be verified on the device.

# ***Nuxel Amp***

Classic soul. Native Linux. Maximum penguin energy.

&#x20;Native GTK4

&#x20;Rust powered

&#x20;Mobile + desktop

&#x20;Zero web runtime

&#x20;ARM64 + x86-64

&#x20;Offline first

**My recommendation: build one native Rust/GTK4 music player, ship it directly on Nuxel, package it for Fedora, and eventually publish it on Flathub.**

Not just a Winamp lookalike for Nuxel, but a proper independent Linux music player built by the Nuxel project.

And obviously, it really whips the penguin's ass. 😂
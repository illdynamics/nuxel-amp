%global debug_package %{nil}

Name: nuxel-amp
Version: 0.3.3
Release: 1
Summary: Native classic cyan GTK4 music player (desktop)
License: MIT
Source0: %{name}-%{version}.tar.gz
BuildRequires: python3
Requires: python3
Requires: python3-gobject
Requires: python3-gstreamer1
Requires: gtk4
Requires: gstreamer1
Requires: gstreamer1-plugins-base
Requires: gstreamer1-plugins-good
Requires: /bin/sh

%description
Nuxel Amp is a native GTK4 music player with GStreamer playback,
ten-band equalizer, spectrum, playlist and local SQLite library.
This desktop package targets Fedora and other desktop Linux systems.
It does not install the Nuxel mobile lock-screen companion or the
launcher registry helper.

%prep
%setup -q -n %{name}-%{version}

%build

%install
install -d %{buildroot}%{_datadir}/nuxel-amp/{nuxelamp,assets}
install -m 644 nuxelamp/*.py %{buildroot}%{_datadir}/nuxel-amp/nuxelamp/
install -m 644 assets/classic.css assets/mascot.png %{buildroot}%{_datadir}/nuxel-amp/assets/
install -m 644 README.md CHANGELOG.md %{buildroot}%{_datadir}/nuxel-amp/
install -Dm755 data/nuxel-amp %{buildroot}%{_bindir}/nuxel-amp
install -Dm644 data/org.nuxel.Amp.desktop %{buildroot}%{_datadir}/applications/org.nuxel.Amp.desktop
install -Dm644 data/org.nuxel.Amp.metainfo.xml %{buildroot}%{_datadir}/metainfo/org.nuxel.Amp.metainfo.xml
install -Dm644 assets/org.nuxel.Amp.png %{buildroot}%{_datadir}/icons/hicolor/512x512/apps/org.nuxel.Amp.png

%check
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests

%files
%license LICENSE ASSET-NOTICE.md
%{_bindir}/nuxel-amp
%{_datadir}/nuxel-amp/
%{_datadir}/applications/org.nuxel.Amp.desktop
%{_datadir}/metainfo/org.nuxel.Amp.metainfo.xml
%{_datadir}/icons/hicolor/512x512/apps/org.nuxel.Amp.png

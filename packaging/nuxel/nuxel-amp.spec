%global debug_package %{nil}

Name: nuxel-amp-nuxel
Version: 0.3.1
Release: 1
Summary: Nuxel Amp for the Nuxel mobile Fedora OS
License: MIT
Source0: nuxel-amp-%{version}.tar.gz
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
Nuxel Amp for the Nuxel mobile Fedora OS. This variant installs the
player plus the optional Nuxel Home lock-screen companion files and the
launcher registry helper. It is built for arm64 (aarch64) devices.

%prep
%setup -q -n nuxel-amp-%{version}

%build

%install
install -d %{buildroot}%{_datadir}/nuxel-amp/{nuxelamp,assets,lockscreen}
install -m 644 nuxelamp/*.py %{buildroot}%{_datadir}/nuxel-amp/nuxelamp/
install -m 644 assets/classic.css assets/mascot.png %{buildroot}%{_datadir}/nuxel-amp/assets/
install -m 644 README.md CHANGELOG.md %{buildroot}%{_datadir}/nuxel-amp/
install -m 644 packaging/nuxel/lockscreen/* %{buildroot}%{_datadir}/nuxel-amp/lockscreen/
install -m 644 packaging/nuxel/nuxel.json.in %{buildroot}%{_datadir}/nuxel-amp/
install -Dm644 packaging/register-nuxel-launcher.py %{buildroot}%{_datadir}/nuxel-amp/register-nuxel-launcher.py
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

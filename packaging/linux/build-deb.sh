#!/usr/bin/env bash
# Build a desktop Debian binary package for Nuxel Amp.
# Usage: ARCH=amd64|arm64 bash packaging/linux/build-deb.sh
set -euo pipefail
cd "$(dirname "$0")/../.."

version=$(python3 -c 'from nuxelamp import __version__; print(__version__)')
arch="${ARCH:-amd64}"
case "$arch" in
  amd64|arm64) ;;
  *) echo "Unsupported ARCH: $arch (use amd64 or arm64)" >&2; exit 1 ;;
esac

stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
pkgdir="$stage/nuxel-amp_${version}_${arch}"

install -d "$pkgdir/DEBIAN"
install -d "$pkgdir/usr/bin"
install -d "$pkgdir/usr/share/nuxel-amp/nuxelamp"
install -d "$pkgdir/usr/share/nuxel-amp/assets"
install -d "$pkgdir/usr/share/applications"
install -d "$pkgdir/usr/share/metainfo"
install -d "$pkgdir/usr/share/icons/hicolor/512x512/apps"
install -d "$pkgdir/usr/share/doc/nuxel-amp"
install -d "$pkgdir/usr/share/licenses/nuxel-amp"

install -m 644 nuxelamp/*.py "$pkgdir/usr/share/nuxel-amp/nuxelamp/"
install -m 644 assets/classic.css assets/mascot.png "$pkgdir/usr/share/nuxel-amp/assets/"
install -m 644 README.md CHANGELOG.md "$pkgdir/usr/share/nuxel-amp/"
install -m 755 data/nuxel-amp "$pkgdir/usr/bin/nuxel-amp"
install -m 644 data/org.nuxel.Amp.desktop "$pkgdir/usr/share/applications/"
install -m 644 data/org.nuxel.Amp.metainfo.xml "$pkgdir/usr/share/metainfo/"
install -m 644 assets/org.nuxel.Amp.png "$pkgdir/usr/share/icons/hicolor/512x512/apps/"
install -m 644 LICENSE ASSET-NOTICE.md "$pkgdir/usr/share/licenses/nuxel-amp/"
gzip -n9 -c CHANGELOG.md > "$pkgdir/usr/share/doc/nuxel-amp/changelog.gz"

size=$(du -sk "$pkgdir/usr" | awk '{print $1}')
cat > "$pkgdir/DEBIAN/control" <<CTRL
Package: nuxel-amp
Version: ${version}
Architecture: ${arch}
Maintainer: Nuxel Amp maintainers <maintainers@nuxel.dev>
Installed-Size: ${size}
Section: sound
Priority: optional
Homepage: https://nuxel.dev
Depends: python3, python3-gi, gir1.2-gtk-4.0, gir1.2-gstreamer-1.0, gir1.2-gst-plugins-base-1.0, gstreamer1.0-plugins-base, gstreamer1.0-plugins-good
Description: Native classic cyan GTK4 music player (desktop)
 Nuxel Amp is a native GTK4 music player with GStreamer playback,
 ten-band equalizer, spectrum, playlist and local SQLite library.
 This desktop package targets Debian/Ubuntu-derived desktop Linux systems.
CTRL

mkdir -p artifacts
out="artifacts/nuxel-amp-v${version}-linux-${arch}.deb"
dpkg-deb --build --root-owner-group "$pkgdir" "$out"
dpkg-deb --info "$out"
dpkg-deb --contents "$out" > "$stage/deb-contents.txt"
sed -n '1,40p' "$stage/deb-contents.txt"
(cd artifacts && sha256sum "nuxel-amp-v${version}-linux-${arch}.deb" > "SHA256SUMS-deb-${arch}.txt")
echo "Built $out"

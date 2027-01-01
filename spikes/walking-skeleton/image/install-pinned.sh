#!/bin/bash
# THROWAWAY SPIKE (S0/WP7-U1): runs inside the image build (bash; Debian's base has it). Installs one pinned installer and
# fails closed: the fetch must succeed, the file's sha256 must equal the pin, and only then is anything extracted or run.
# The four environment variables are for the planted test (image/steps/install-pinned-planted.sh) and default to the image's paths.
set -euo pipefail
name=$1
arch=${PIN_ARCH:-$(uname -m)}
pins=${PINS_FILE:-/opt/pins/installers.txt}
work=${WORK_DIR:-/tmp}
bin=${BIN_DIR:-/usr/local/bin}
die() { echo "install-pinned: $1: $2" >&2; exit 1; }

line=$(grep -E "^$name [^ ]+ $arch " "$pins") || die no-pin "no line for $name on $arch in $pins"
url=$(echo "$line" | awk '{print $5}')
sha=$(echo "$line" | awk '{print $4}')
tmp=$work/installer-$name
rm -f "$tmp"

curl -fsSL --retry 3 -o "$tmp" "$url" || { rm -f "$tmp"; die fetch-failed "curl could not fetch $url"; }
[ -s "$tmp" ] || die fetch-failed "no file was written for $url"
if command -v sha256sum > /dev/null 2>&1; then got=$(sha256sum "$tmp" | awk '{print $1}'); else got=$(shasum -a 256 "$tmp" | awk '{print $1}'); fi
if [ "$got" != "$sha" ]; then rm -f "$tmp"; die hash-mismatch "$url has sha256 $got, the pin is $sha"; fi

case "$name" in
  uv) tar -xzf "$tmp" -C "$work"; install "$work"/uv-*/uv "$work"/uv-*/uvx "$bin"/ ;;
  elan) tar -xzf "$tmp" -C "$work"; "$work/elan-init" -y --no-modify-path --default-toolchain none ;;
  rustup-init) install -m 0755 "$tmp" "$bin/rustup-init"; "$bin/rustup-init" -y --profile minimal --default-toolchain "${RUST_TOOLCHAIN:-1.92.0}" --no-modify-path ;;
  *) die unknown-installer "$name" ;;
esac
rm -f "$tmp"

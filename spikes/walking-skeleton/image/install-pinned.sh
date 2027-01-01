#!/bin/sh
# THROWAWAY SPIKE (S0/WP7-U1): runs inside the image build. Installs one pinned installer: the file is fetched and its
# sha256 checked in the same command, and nothing is run before the check passes.
set -eu
name=$1
arch=$(uname -m)
line=$(grep -E "^$name [^ ]+ $arch " /opt/pins/installers.txt)
url=$(echo "$line" | awk '{print $5}')
sha=$(echo "$line" | awk '{print $4}')
tmp=/tmp/installer-$name
curl -fsSLo "$tmp" "$url" && echo "$sha  $tmp" | sha256sum -c -
case "$name" in
  uv) tar -xzf "$tmp" -C /tmp && install /tmp/uv-*/uv /tmp/uv-*/uvx /usr/local/bin/ ;;
  elan) tar -xzf "$tmp" -C /tmp && /tmp/elan-init -y --no-modify-path --default-toolchain none ;;
  rustup-init) install -m 0755 "$tmp" /usr/local/bin/rustup-init && rustup-init -y --profile minimal --default-toolchain "${RUST_TOOLCHAIN:-1.92.0}" --no-modify-path ;;
  *) echo "install-pinned: unknown installer $name" >&2; exit 2 ;;
esac
rm -f "$tmp"

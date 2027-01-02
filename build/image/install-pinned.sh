#!/bin/bash
# Runs inside the image build. Installs one pinned installer and fails closed: the fetch must succeed, the file's
# sha256 must equal the pin, and only then is anything extracted or run.
#   install-pinned.sh NAME
# PIN_ARCH, PINS_FILE and WORK_DIR default to the build's own values.
set -euo pipefail
name=$1
arch=${PIN_ARCH:-$(uname -m)}
pins=${PINS_FILE:-/opt/pins/installers.txt}
work=${WORK_DIR:-/tmp}
die() { echo "install-pinned: $1: $2" >&2; exit 1; }

line=$(grep -E "^$name [^ ]+ $arch " "$pins") || die no-pin "no line for $name on $arch in $pins"
sha=$(echo "$line" | awk '{print $4}')
url=$(echo "$line" | awk '{print $5}')
file=$work/installer-$name
rm -f "$file"

curl -fsSL --retry 3 -o "$file" "$url" || { rm -f "$file"; die fetch-failed "curl could not fetch $url"; }
[ -s "$file" ] || die fetch-failed "no file was written for $url"
got=$(sha256sum "$file" | awk '{print $1}')
if [ "$got" != "$sha" ]; then rm -f "$file"; die hash-mismatch "$url has sha256 $got, the pin is $sha"; fi

case "$name" in
  elan) tar -xzf "$file" -C "$work"; "$work/elan-init" -y --no-modify-path --default-toolchain none ;;
  *) die unknown-installer "$name" ;;
esac
rm -f "$file"

#!/bin/bash
# Runs inside the image build. Installs one pinned archive and fails closed: the fetch must succeed, the file's
# sha256 must equal the pin, and only then is anything extracted.
#   install-pinned.sh NAME [VERSION]
# NAME is `lean` (the toolchain's tar.zst, extracted into LEAN_DIR). With VERSION, only a pin line of that version
# is accepted, so a toolchain bump without a new pin stops the build. PIN_ARCH, PINS_FILE, WORK_DIR and LEAN_DIR
# default to the build's own values; the tests set them.
set -euo pipefail
name=$1
version=${2:-[^ ]+}
arch=${PIN_ARCH:-$(uname -m)}
pins=${PINS_FILE:-/opt/pins/installers.txt}
work=${WORK_DIR:-/tmp}
lean_dir=${LEAN_DIR:-/opt/lean}
die() { echo "install-pinned: $1: $2" >&2; exit 1; }

line=$(grep -E "^$name $version $arch " "$pins") || die no-pin "no line for $name ${2:-(any version)} on $arch in $pins"
sha=$(echo "$line" | awk '{print $4}')
url=$(echo "$line" | awk '{print $5}')
file=$work/installer-$name
rm -f "$file"

curl -fsSL --retry 3 -o "$file" "$url" || { rm -f "$file"; die fetch-failed "curl could not fetch $url"; }
[ -s "$file" ] || die fetch-failed "no file was written for $url"
if command -v sha256sum > /dev/null 2>&1; then got=$(sha256sum "$file" | awk '{print $1}'); else got=$(shasum -a 256 "$file" | awk '{print $1}'); fi
if [ "$got" != "$sha" ]; then rm -f "$file"; die hash-mismatch "$url has sha256 $got, the pin is $sha"; fi

case "$name" in
  lean) mkdir -p "$lean_dir"; tar --zstd -xf "$file" -C "$lean_dir" --strip-components=1 ;;
  *) rm -f "$file"; die unknown-installer "$name" ;;
esac
rm -f "$file"

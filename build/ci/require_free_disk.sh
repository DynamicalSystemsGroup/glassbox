#!/bin/bash
# Fails with a clear message when the runner has too little free disk to build the image (S0/WP26-U6).
#   require_free_disk.sh MIN_GB [PATH]
# PATH defaults to /, where Docker keeps its images and volumes on a hosted runner. Exit 0 when at least MIN_GB
# (1 GB = 1024^3 bytes) is free, 1 when not, 2 for a usage error.
set -u
min=${1:-}
path=${2:-/}
case "$min" in "" | *[!0-9]*) echo "usage: require_free_disk.sh MIN_GB [PATH]" >&2; exit 2 ;; esac
avail_kb=$(df -Pk "$path" | awk 'NR==2 {print $4}')
avail_gb=$((avail_kb / 1024 / 1024))
if [ "$avail_gb" -lt "$min" ]; then
  echo "require_free_disk: $avail_gb GB free on $path, the image job needs $min GB (the image, the build layers and the Mathlib cache volume); free more space or use a larger runner" >&2
  exit 1
fi
echo "require_free_disk: $avail_gb GB free on $path (need $min GB)"

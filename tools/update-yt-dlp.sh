#!/bin/sh
# Updates plugin/yt-dlp/yt_dlp to the latest release (or VERSION), then yt_dlp_ejs and certifi.
# Usage: update-yt-dlp.sh [VERSION] [--force] [--no-deps]
set -e
for candidate in python3 python; do
  if "$candidate" -c 'import sys; sys.exit(sys.version_info < (3, 8))' >/dev/null 2>&1; then
    exec "$candidate" "$(dirname "$0")/update-yt-dlp.py" "$@"
  fi
done
echo "ERROR: Python 3 not found" >&2
exit 1

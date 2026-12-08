#!/bin/sh
# Updates plugin/yt-dlp/certifi to the latest release (or VERSION).
# Usage: update-certifi.sh [VERSION] [--force]
set -e
for candidate in python3 python; do
  if "$candidate" -c 'import sys; sys.exit(sys.version_info < (3, 8))' >/dev/null 2>&1; then
    exec "$candidate" "$(dirname "$0")/update-certifi.py" "$@"
  fi
done
echo "ERROR: Python 3 not found" >&2
exit 1

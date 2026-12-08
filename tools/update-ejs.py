"""Update the bundled yt_dlp_ejs package to the version the bundled yt-dlp expects.

The version and script hashes are read from yt-dlp's
yt_dlp/extractor/youtube/jsc/_builtin/vendor/_info.py. The matching wheel is
downloaded from PyPI, its SHA-256 is checked against PyPI's metadata, the
solver scripts are checked against yt-dlp's hashes, and only then is
plugin/yt-dlp/yt_dlp_ejs replaced.

Usage: python update-ejs.py [--force]
"""

import hashlib
import sys

from _pypi import ROOT, YT_DLP_DIR, download_wheel, fail, install_from_wheel, read_assignments, read_version

INFO_FILE = YT_DLP_DIR / 'yt_dlp' / 'extractor' / 'youtube' / 'jsc' / '_builtin' / 'vendor' / '_info.py'
EJS_DIR = YT_DLP_DIR / 'yt_dlp_ejs'
VERSION_FILE = EJS_DIR / '_version.py'
PACKAGE = 'yt-dlp-ejs'

# Files inside the wheel's yt_dlp_ejs/yt/solver/ and the yt-dlp hash key for each.
SOLVER_SCRIPTS = {
    'core.min.js': 'yt.solver.core.min.js',
    'lib.min.js': 'yt.solver.lib.min.js',
}


def main():
    force = '--force' in sys.argv[1:]

    if not INFO_FILE.is_file():
        fail(f'{INFO_FILE} not found')
    info = read_assignments(INFO_FILE, ['VERSION', 'HASHES'])
    wanted, hashes = info['VERSION'], info['HASHES']
    current = read_version(VERSION_FILE)
    print(f'yt-dlp expects {PACKAGE} {wanted}; bundled: {current or "none"}')

    if current == wanted and not force:
        print('Already up to date (use --force to reinstall).')
        return

    def verify(new_dir):
        # Check the solver scripts the same way yt-dlp does (text read, sha3-512).
        for filename, key in SOLVER_SCRIPTS.items():
            script = new_dir / 'yt' / 'solver' / filename
            if not script.is_file():
                fail(f'{filename} missing from wheel')
            digest = hashlib.sha3_512(script.read_text(encoding='utf-8').encode()).hexdigest()
            if digest != hashes.get(key):
                fail(f'{filename} does not match the hash yt-dlp expects ({key})')

    install_from_wheel(download_wheel(PACKAGE, wanted), 'yt_dlp_ejs', EJS_DIR, verify)
    print(f'Updated {EJS_DIR.relative_to(ROOT)} to {read_version(VERSION_FILE)}')


if __name__ == '__main__':
    main()

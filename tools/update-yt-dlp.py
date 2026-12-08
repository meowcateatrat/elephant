"""Update the bundled yt-dlp to the latest release (or a given version).

Downloads the release's source archive from PyPI, checks its SHA-256 against
PyPI's metadata, and replaces plugin/yt-dlp/yt_dlp with the archive's yt_dlp/
folder, so files removed upstream are removed here too. Then runs
update-ejs.py (the new yt-dlp may expect another yt-dlp-ejs) and
update-certifi.py.

Any local changes to plugin/yt-dlp/yt_dlp are overwritten: check git diff.

Usage: python update-yt-dlp.py [VERSION] [--force] [--no-deps]
  --force    reinstall even if the bundled version already matches
  --no-deps  do not run update-ejs.py and update-certifi.py afterwards
"""

import re
import subprocess
import sys
from pathlib import Path

from _pypi import ROOT, YT_DLP_DIR, download, fail, install, pypi_metadata, read_version, same_version

YT_DLP_PKG_DIR = YT_DLP_DIR / 'yt_dlp'
VERSION_FILE = YT_DLP_PKG_DIR / 'version.py'
PACKAGE = 'yt-dlp'
TOOLS_DIR = Path(__file__).resolve().parent

# Generated at release time; never part of the bundled copy.
EXCLUDE = ['yt_dlp/extractor/lazy_extractors.py']


def run_tool(script):
    print(f'\n== {script}', flush=True)
    result = subprocess.run([sys.executable, str(TOOLS_DIR / script)])
    if result.returncode:
        fail(f'{script} failed')


def main():
    args = sys.argv[1:]
    force = '--force' in args
    no_deps = '--no-deps' in args
    versions = [a for a in args if not a.startswith('-')]

    wanted = versions[0] if versions else pypi_metadata(PACKAGE)['info']['version']
    current = read_version(VERSION_FILE)
    print(f'{PACKAGE} target: {wanted}; bundled: {current or "none"}')

    if same_version(current, wanted) and not force:
        print('yt-dlp already up to date (use --force to reinstall).')
    else:
        def verify(new_dir):
            for required in ('__init__.py', 'YoutubeDL.py', 'version.py'):
                if not (new_dir / required).is_file():
                    fail(f'yt_dlp/{required} missing from archive')
            version_file = new_dir / 'version.py'
            got = read_version(version_file)
            if not same_version(got, wanted):
                fail(f'archive contains yt-dlp {got}, expected {wanted}')
            # PyPI builds mark themselves as pip installs; the bundled copy never has.
            text = version_file.read_text(encoding='utf-8')
            for name in ('VARIANT', 'UPDATE_HINT'):
                text = re.sub(rf'^{name} = .*$', f'{name} = None', text, count=1, flags=re.M)
            version_file.write_text(text, encoding='utf-8', newline='\n')

        filename, data = download(PACKAGE, wanted, 'sdist')
        install(filename, data, 'yt_dlp', YT_DLP_PKG_DIR, verify, EXCLUDE)
        print(f'Updated {YT_DLP_PKG_DIR.relative_to(ROOT)} to {read_version(VERSION_FILE)}')

    if not no_deps:
        run_tool('update-ejs.py')
        run_tool('update-certifi.py')


if __name__ == '__main__':
    main()

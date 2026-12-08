"""Update the bundled certifi package (CA certificate bundle) from PyPI.

yt-dlp does not pin a certifi version, so this installs the latest release
unless a version is given. The wheel's SHA-256 is checked against PyPI's
metadata and the new cacert.pem is sanity-checked before
plugin/yt-dlp/certifi is replaced.

Usage: python update-certifi.py [VERSION] [--force]
"""

import sys

from _pypi import ROOT, YT_DLP_DIR, download_wheel, fail, install_from_wheel, pypi_metadata, read_version

CERTIFI_DIR = YT_DLP_DIR / 'certifi'
VERSION_FILE = CERTIFI_DIR / '__init__.py'
PACKAGE = 'certifi'


def main():
    args = sys.argv[1:]
    force = '--force' in args
    versions = [a for a in args if not a.startswith('-')]

    wanted = versions[0] if versions else pypi_metadata(PACKAGE)['info']['version']
    current = read_version(VERSION_FILE)
    print(f'{PACKAGE} target: {wanted}; bundled: {current or "none"}')

    if current == wanted and not force:
        print('Already up to date (use --force to reinstall).')
        return

    def verify(new_dir):
        pem = new_dir / 'cacert.pem'
        if not pem.is_file():
            fail('cacert.pem missing from wheel')
        count = pem.read_text(encoding='utf-8').count('-----BEGIN CERTIFICATE-----')
        if count < 50:
            fail(f'cacert.pem has only {count} certificates')
        print(f'cacert.pem: {count} certificates')

    install_from_wheel(download_wheel(PACKAGE, wanted), 'certifi', CERTIFI_DIR, verify)
    print(f'Updated {CERTIFI_DIR.relative_to(ROOT)} to {read_version(VERSION_FILE)}')


if __name__ == '__main__':
    main()

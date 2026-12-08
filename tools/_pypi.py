"""Shared helpers for the tools/update-*.py scripts that refresh packages bundled in plugin/yt-dlp."""

import ast
import hashlib
import io
import json
import shutil
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
YT_DLP_DIR = ROOT / 'plugin' / 'yt-dlp'


def fail(message):
    print(f'ERROR: {message}', file=sys.stderr)
    sys.exit(1)


def read_assignments(path, names):
    """Read literal module-level assignments without executing the file."""
    values = {}
    for node in ast.parse(path.read_text(encoding='utf-8')).body:
        if isinstance(node, ast.Assign):
            # Handles chained assignments such as `__version__ = version = '1.0'`.
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in names:
                    values[target.id] = ast.literal_eval(node.value)
    missing = [name for name in names if name not in values]
    if missing:
        fail(f'{", ".join(missing)} not found in {path}')
    return values


def read_version(path, name='__version__'):
    """Return the version assigned in path, or None if the file does not exist."""
    if not path.is_file():
        return None
    return read_assignments(path, [name])[name]


def fetch(url):
    request = urllib.request.Request(url, headers={'User-Agent': 'elephant-update-tools'})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return response.read()
    except urllib.error.HTTPError as e:
        hint = ' (no such package version on PyPI?)' if e.code == 404 else ''
        fail(f'HTTP {e.code} fetching {url}{hint}')
    except urllib.error.URLError as e:
        fail(f'cannot reach {url}: {e.reason}')


def pypi_metadata(package, version=None):
    """PyPI JSON metadata for a release; the latest release when version is None."""
    url = f'https://pypi.org/pypi/{package}/{version}/json' if version else f'https://pypi.org/pypi/{package}/json'
    return json.loads(fetch(url))


def download_wheel(package, version):
    """Download the pure-Python wheel of package==version and check its SHA-256 against PyPI."""
    meta = pypi_metadata(package, version)
    wheels = [f for f in meta['urls'] if f['packagetype'] == 'bdist_wheel']
    if not wheels:
        fail(f'no wheel published for {package} {version}')
    wheel = next((f for f in wheels if f['filename'].endswith('-none-any.whl')), wheels[0])
    print(f'Downloading {wheel["filename"]}')
    data = fetch(wheel['url'])
    if hashlib.sha256(data).hexdigest() != wheel['digests']['sha256']:
        fail(f'SHA-256 mismatch for {wheel["filename"]}')
    return data


def install_from_wheel(data, package_dir, target, verify=None):
    """Replace target with the package_dir/ folder from the wheel.

    verify(new_dir) is called on the extracted folder first; it should call fail()
    to abort. target is left untouched unless extraction and verification succeed.
    """
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        prefix = f'{package_dir}/'
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            members = [m for m in archive.namelist() if m.startswith(prefix)]
            if not members:
                fail(f'wheel does not contain {prefix}')
            archive.extractall(tmp, members)
        new_dir = tmp / package_dir
        if verify:
            verify(new_dir)
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(new_dir, target)

"""Shared helpers for the tools/update-*.py scripts that refresh packages bundled in plugin/yt-dlp."""

import ast
import hashlib
import io
import json
import shutil
import sys
import tarfile
import tempfile
import urllib.error
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath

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


def same_version(a, b):
    """Compare versions ignoring zero padding, e.g. '2026.12.06' == '2026.12.6'."""
    def norm(v):
        return tuple(int(p) if p.isdigit() else p for p in str(v).split('.'))
    return a is not None and b is not None and norm(a) == norm(b)


def fetch(url):
    request = urllib.request.Request(url, headers={'User-Agent': 'elephant-update-tools'})
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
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


def download(package, version, packagetype='bdist_wheel'):
    """Download a release file of package==version and check its SHA-256 against PyPI.

    packagetype is 'bdist_wheel' (prefers the pure-Python wheel) or 'sdist'.
    Returns (filename, data).
    """
    meta = pypi_metadata(package, version)
    files = [f for f in meta['urls'] if f['packagetype'] == packagetype]
    if not files:
        fail(f'no {packagetype} published for {package} {version}')
    chosen = next((f for f in files if f['filename'].endswith('-none-any.whl')), files[0])
    print(f'Downloading {chosen["filename"]}')
    data = fetch(chosen['url'])
    if hashlib.sha256(data).hexdigest() != chosen['digests']['sha256']:
        fail(f'SHA-256 mismatch for {chosen["filename"]}')
    return chosen['filename'], data


def download_wheel(package, version):
    return download(package, version, 'bdist_wheel')[1]


def _extract(filename, data, package_dir, dest, exclude):
    """Extract the package_dir/ folder of a wheel or sdist into dest/package_dir."""
    def wanted(parts):
        # parts: path inside the package's own tree, starting with package_dir.
        rel = '/'.join(parts)
        return parts and parts[0] == package_dir and rel not in exclude

    found = False
    if filename.endswith('.whl'):
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            for name in archive.namelist():
                parts = PurePosixPath(name).parts
                if name.endswith('/') or not wanted(parts):
                    continue
                target = dest.joinpath(*parts)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(archive.read(name))
                found = True
    elif filename.endswith(('.tar.gz', '.tgz')):
        with tarfile.open(fileobj=io.BytesIO(data)) as archive:
            for member in archive.getmembers():
                # sdists have a single top folder, e.g. yt_dlp-2026.12.6/
                parts = PurePosixPath(member.name).parts[1:]
                if not member.isfile() or not wanted(parts) or '..' in parts:
                    continue
                target = dest.joinpath(*parts)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(archive.extractfile(member).read())
                found = True
    else:
        fail(f'unsupported archive {filename}')
    if not found:
        fail(f'{filename} does not contain {package_dir}/')


def install(filename, data, package_dir, target, verify=None, exclude=()):
    """Replace target with the package_dir/ folder from a wheel or sdist.

    Paths in exclude (relative, starting with package_dir/) are skipped.
    verify(new_dir) is called on the extracted folder first; it should call fail()
    to abort. target is left untouched unless extraction and verification succeed.
    """
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        _extract(filename, data, package_dir, tmp, set(exclude))
        new_dir = tmp / package_dir
        if verify:
            verify(new_dir)
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(new_dir, target)


def install_from_wheel(data, package_dir, target, verify=None):
    install('package.whl', data, package_dir, target, verify)

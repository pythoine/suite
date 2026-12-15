"""Phased ZIP contract: active rules only; no provenance claims.

The same check engine is used for inspection and transaction revalidation.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import stat
import struct
import zlib
from io import BytesIO
import json
import os
from pathlib import Path, PurePosixPath
import re
import tempfile
import time
import uuid
import zipfile

from . import __version__
from .catalogue.zip_package_directories import EXPECTED_PACKAGE_DIRECTORIES
from .registry import builtin_profiles
from .installer import InstallError, validate_zip, _is_symlink, _read_symlink_target
from .storage_layout import editors_root_default

MAX_ZIP_BYTES = 10_000_000
MAX_HUB_ZIP_BYTES = 20_000_000
NEW_RULES = ("1.1", "1.4", "1.5", "1.6", "2.1", "2.2", "2.4", "2.5", "3.1", "3.2", "3.3", "3.4", "3.5", "4.2", "4.3", "6.1", "6.2")
MANIFEST_NAME = 'suite-pythoine-component.json'
HUB_ID = 'suite-pythoine'


def identity_filename(cid):
    return MANIFEST_NAME


def allowed_kind(cid, kind):
    return kind == 'hub' if cid == HUB_ID else kind in ('editor', 'reader', 'extension')
# Full GPLv3 text from the existing Suite LICENSE, also compared with the
# supplied standalone sources. Whitespace differences only are disregarded.
GPL3_TEXT_SHA256 = '972a178adadacfbdddec346b16d45fd4ed9937ec5e4a5bb46d8685ba4e73a0b1'
VERSION = re.compile(r'[0-9]+(?:\.[0-9]+)+(?:-(?:r|exp|rc|alpha|beta|pre|preview|dev)[0-9]+(?:\.[0-9]+)*)*')
# The supplied public READMEs use a designated Current release line.
# Strip Markdown emphasis/code only at that line; never scan arbitrary prose.
RELEASE_LINE = re.compile(r'^Current release:\s*(\S+)\s*$')
DEFERRED = set(range(17, 22)) | set(range(35, 45))

@dataclass(frozen=True)
class AcceptedZip:
    path: Path
    digest: str
    root_parts: tuple[str, ...]
    members: list[zipfile.ZipInfo]
    manifest: dict
    profile: dict
    data: bytes
    icon_bytes: bytes
    icon_relative: str

    def stream(self):
        return BytesIO(self.data)


def _unique_json(pairs):
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError(f'Duplicate JSON key: {k}')
        obj[k] = v
    return obj


def _catalogue_repository(profile):
    # The catalogue stores owner/repository, while component manifests store
    # the complete GitHub URL. Compare against that exact canonical URL.
    repo = profile.get('repository')
    return 'https://github.com/' + repo if isinstance(repo, str) and repo else None


def _regular(info):
    mode = (info.external_attr >> 16) & 0xFFFF
    return not info.is_dir() and stat.S_IFMT(mode) in (0, stat.S_IFREG)


def _png_structure(data):
    """Validate PNG container structure and chunk CRCs, then use Qt to decode."""
    if not data.startswith(b'\x89PNG\r\n\x1a\n'):
        return False
    pos = 8
    first = True
    idat = False
    while pos + 12 <= len(data):
        length, kind = struct.unpack_from('>I4s', data, pos)
        end = pos + 12 + length
        if end > len(data):
            return False
        body = data[pos+8:end-4]
        if zlib.crc32(kind + body) & 0xffffffff != struct.unpack_from('>I', data, end-4)[0]:
            return False
        if first:
            if kind != b'IHDR' or length != 13 or not all(struct.unpack_from('>II', body)):
                return False
        elif kind == b'IHDR':
            return False
        first = False
        idat = idat or kind == b'IDAT'
        if kind == b'IEND':
            return length == 0 and idat and end == len(data)
        pos = end
    return False


def _decode_png(data):
    # PyQt6 is already Suite's GUI dependency. Do not add a new runtime library.
    from PyQt6.QtGui import QImage
    image = QImage.fromData(data)
    return not image.isNull()


def _write_record(record, *, target=None):
    directory = editors_root_default() / 'logs' / 'zip-validation'
    directory.mkdir(parents=True, exist_ok=True)
    # Unique IDs avoid overwrites and races without an extra counter file.
    filename = record['timestamp'].replace(':', '').replace('+', '_') + '-' + record['record_id'] + '.json'
    replacing = target is not None
    target = target if replacing else directory / filename
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=directory, prefix='.validation-', delete=False) as f:
        staged = Path(f.name)
        try:
            json.dump(record, f, indent=2, ensure_ascii=True, allow_nan=False)
            f.write('\n'); f.flush(); os.fsync(f.fileno())
        except BaseException:
            staged.unlink(missing_ok=True)
            raise
    try:
        # First publication is exclusive; subsequent stages atomically update
        # only the file owned by this explicit attempt.
        if replacing:
            os.replace(staged, target)
        else:
            os.link(staged, target)
    finally:
        staged.unlink(missing_ok=True)
    return target


PUBLIC_REFUSAL = ('The selected package does not meet Suite Pythoine\'s application '
                  'installation requirements.\n\nInstallation cannot proceed.')


class ZipAcceptanceError(InstallError):
    """Detailed internal rejection; public UI uses PUBLIC_REFUSAL."""


def validate_application_zip(path: Path, *, ingestion: str = 'ZIP inspection', expected_sha256: str | None = None, expected_id: str | None = None, expected_version: str | None = None, attempt=None) -> AcceptedZip:
    path = Path(path).expanduser().resolve(strict=False)
    start = time.monotonic()
    # Every rule has an explicit outcome, including deferred or impossible checks.
    checks = {f'{i:02d}': {'status': 'DEFERRED' if i in DEFERRED else 'ERROR',
                           'reason': ('Rule 43 not authorised' if i == 43 else f'Enforcement deferred for {__version__}' if i in DEFERRED else 'Prerequisite unavailable')}
              for i in range(1, 47)}
    checks.update({f'F{i:02d}': {'status': 'ERROR', 'reason': 'Prerequisite unavailable'} for i in range(1, 5)})
    checks.update({r: {'status': 'ERROR', 'reason': 'Prerequisite unavailable'} for r in NEW_RULES})
    record = {'record_id': uuid.uuid4().hex, 'timestamp': datetime.now(timezone.utc).isoformat(), 'suite_version': __version__,
              'ingestion': ingestion, 'archive': path.name, 'checks': checks,
              'baseline_safety': {'status': 'ERROR', 'reason': 'Archive not inspected'}, 'decision': 'REJECTED', 'transaction_checks': {}, 'archive_sha256': None, 'checksum_status': 'ERROR'}
    result = None
    failure = None

    def check(rule, ok, detail):
        key = f'{rule:02d}' if isinstance(rule, int) else rule
        checks[key] = {'status': 'PASS' if ok else 'FAIL', 'reason': detail}

    def unavailable(rules, detail):
        for rule in rules:
            key = f'{rule:02d}' if isinstance(rule, int) else rule
            checks[key] = {'status': 'ERROR', 'reason': detail}

    def transaction_check(name, ok, reason):
        record['transaction_checks'][name] = {'status': 'PASS' if ok else 'FAIL', 'reason': reason}

    try:
        extension_ok = path.suffix.casefold() == '.zip'
        check('F01', extension_ok, 'Application ZIP must have .zip extension')
        check('F02', extension_ok, 'ZIP is an allowed installation format')
        check('F04', True, 'Shared ZIP acceptance engine')
        check(7, True, 'Outer filename and enclosing directory are not identity inputs')
        check(16, True, 'Only the exact root manifest id is used for identity')
        info = path.stat()
        if not stat.S_ISREG(info.st_mode):
            raise ZipAcceptanceError('A regular package file is required')
        record['compressed_bytes'] = info.st_size
        record['size_limit_bytes'] = MAX_ZIP_BYTES
        check(46, True, 'Size checked before ZIP inspection; absolute ceiling 20,000,000 bytes')
        if info.st_size > MAX_HUB_ZIP_BYTES:
            check(45, False, 'Absolute ZIP ceiling 20,000,000 bytes exceeded')
            # Hash raw bytes only; never parse or decompress oversized archives.
            digestor = hashlib.sha256()
            with path.open('rb') as handle:
                for chunk in iter(lambda: handle.read(1024 * 1024), b''):
                    digestor.update(chunk)
            record['archive_sha256'] = digestor.hexdigest()
            record['checksum_status'] = 'PASS'
            raise ZipAcceptanceError('ZIP rule 45: Absolute ZIP size limit exceeded')
        with path.open('rb') as handle:
            data = handle.read(MAX_HUB_ZIP_BYTES + 1)
            digestor = hashlib.sha256(data)
            if len(data) > MAX_HUB_ZIP_BYTES:
                for chunk in iter(lambda: handle.read(1024 * 1024), b''):
                    digestor.update(chunk)
        digest = digestor.hexdigest()
        record['archive_sha256'] = digest
        record['checksum_status'] = 'PASS'
        record['compressed_bytes'] = len(data)
        check(45, len(data) <= MAX_ZIP_BYTES, '10,000,000 bytes unless exact Suite identity qualifies for the size exception')
        if len(data) > MAX_HUB_ZIP_BYTES:
            check(45, False, 'Absolute ZIP ceiling 20,000,000 bytes exceeded')
            raise ZipAcceptanceError('ZIP rule 45: Absolute ZIP size limit exceeded during read')
        is_zip = zipfile.is_zipfile(BytesIO(data))
        check('F03', is_zip and extension_ok, 'Actual ZIP format must match the extension')
        if expected_sha256 is not None:
            transaction_check('archive_sha256', digest == expected_sha256, 'ZIP bytes must match previously inspected archive')
        if not is_zip:
            raise ZipAcceptanceError('ZIP rule F03: Actual ZIP format required')
        try:
            members = validate_zip(BytesIO(data))
        except Exception as exc:
            record['baseline_safety'] = {'status': 'FAIL', 'reason': str(exc)}
            raise
        record['baseline_safety'] = {'status': 'PASS', 'reason': 'Existing archive safety limits and path checks'}
        record['uncompressed_bytes'] = sum(i.file_size for i in members)
        record['compression_methods'] = sorted({i.compress_type for i in members})
        paths = [(PurePosixPath(i.filename.replace('\\','/')).parts, i) for i in members]
        tops = {p[0] for p, i in paths if p}
        root_parts = ()
        if len(tops) == 1 and not any(len(p) == 1 and not i.is_dir() for p, i in paths):
            root_parts = (next(iter(tops)),)
        entries = [(p[len(root_parts):], i) for p, i in paths if p[:len(root_parts)] == root_parts and len(p) > len(root_parts)]
        root_files = [(p[0], i) for p, i in entries if len(p) == 1 and not i.is_dir()]
        dirs = {p[0] for p, i in entries if len(p) > 1 or i.is_dir()}
        with zipfile.ZipFile(BytesIO(data)) as archive:
            for n, i in root_files:
                if _is_symlink(i):
                    link = _read_symlink_target(archive, i).parts
                    if any(p[:len(link)] == link and (len(p) > len(link) or member.is_dir()) for p, member in entries):
                        dirs.add(n)
            record['actual_package_directories'] = sorted(dirs)
            json_files = [(n, i) for n, i in root_files if n.casefold().endswith('.json')]
            py_files = [(n, i) for n, i in root_files if n.casefold().endswith('.py')]
            exact_json = [(n, i) for n, i in json_files if n == MANIFEST_NAME and _regular(i)]
            exact_main = [i for n, i in py_files if n == 'main.py' and _regular(i)]
            check(1, len(json_files) == 1, f'Exactly one root JSON required; found {len(json_files)}')
            check(2, len(exact_json) == 1, f'Exact regular root file {MANIFEST_NAME} required')
            check(3, len(dirs) == 1, f'Exactly one immediate package directory required; found {sorted(dirs)}')
            check(5, len(py_files) == 1, f'Exactly one root Python file required; found {len(py_files)}')
            check(6, len(exact_main) == 1, 'Exact regular root main.py required')
            cache_dirs = sorted({'/'.join(p[:j+1]) for p, i in entries for j, part in enumerate(p) if part == '__pycache__' and (j < len(p)-1 or i.is_dir())})
            bytecode = sorted('/'.join(p) for p, i in entries if not i.is_dir() and p[-1].casefold().endswith(('.pyc', '.pyo')))
            record['python_cache_paths'] = cache_dirs
            record['python_bytecode_paths'] = bytecode
            check('6.1', not cache_dirs, f'Python cache directories: {cache_dirs}')
            check('6.2', not bytecode, f'Python bytecode files: {bytecode}')
            if len(exact_main) == 1:
                try:
                    main_bytes = archive.read(exact_main[0])
                    check('2.1', bool(main_bytes), 'main.py must not be empty')
                    try:
                        compile(main_bytes, 'main.py', 'exec', dont_inherit=True)
                        check('2.2', True, 'Python syntax compiled without execution')
                    except (SyntaxError, ValueError, TypeError) as exc:
                        check('2.2', False, f'Invalid Python syntax: {exc}')
                except Exception as exc:
                    unavailable(('2.1', '2.2'), f'Cannot read main.py: {exc}')
            else:
                unavailable(('2.1', '2.2'), 'No unambiguous regular root main.py')
            manifest = None
            profile = None
            icon_bytes = None
            icon_relative = None
            version = None
            if len(exact_json) == 1:
                try:
                    manifest_name, manifest_member = exact_json[0]
                    if manifest_member.file_size > 256*1024:
                        raise ValueError('Identity JSON exceeds existing 256 KiB metadata limit')
                    obj = json.loads(archive.read(manifest_member).decode('utf-8'), object_pairs_hook=_unique_json,
                                     parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))
                    check('1.1', True, 'JSON parsed without duplicate keys')
                    if not isinstance(obj, dict):
                        raise ValueError('JSON root must be an object')
                    manifest = obj
                except Exception as exc:
                    check(2, False, f'Invalid identity JSON: {exc}')
                    if str(exc).startswith('Duplicate JSON key:'):
                        check('1.1', False, str(exc))
                    elif checks['1.1']['status'] != 'PASS':
                        unavailable(('1.1',), f'Cannot parse JSON: {exc}')
            if manifest is None:
                unavailable((4, 8, 9, 10, 11, 12, 13, 14, 15), 'No unambiguous, readable exact root identity JSON')
            else:
                for key in ('publisher_id', 'publisher', 'component_kind', 'id', 'version', 'name', 'repository', 'icon'):
                    if key in manifest:
                        record['declared_' + key] = manifest[key] if isinstance(manifest[key], str) else repr(manifest[key])
                pub, kind, cid, version = (manifest.get(k) for k in ('publisher_id','component_kind','id','version'))
                check('1.4', 'publisher' not in manifest or manifest['publisher'] == pub, 'Optional publisher must equal publisher_id')
                check('2.4', 'portable_command' not in manifest or manifest['portable_command'] == ['main.py'], 'Declared portable_command must equal [main.py]')
                check(8, isinstance(pub, str) and bool(pub), 'Explicit publisher_id required')
                check(9, pub == 'brunonlinespace', 'publisher_id must be exactly brunonlinespace')
                check(10, isinstance(kind, str) and bool(kind), 'Explicit component_kind required')
                record['identity_manifest'] = manifest_name
                check(2, manifest_name == identity_filename(cid), f'Exact identity manifest for declared ID: {identity_filename(cid)}')
                check(11, allowed_kind(cid, kind), 'component_kind must be editor, reader or extension; Suite only: hub')
                check(13, isinstance(cid, str) and bool(cid), 'Explicit id required')
                profiles = builtin_profiles()
                profile = profiles.get(cid) if isinstance(cid, str) else None
                check(14, profile is not None, f'Exact catalogue id required: {cid!r}')
                if profile is None:
                    unavailable((12, 4, '1.5', '1.6', '2.5'), 'No exact catalogue profile for the declared id')
                    if 'name' not in manifest: check('1.5', False, 'Explicit name required')
                    if 'repository' not in manifest: check('1.6', False, 'Explicit repository required')
                else:
                    check(12, kind == profile['component_kind'], f'Expected catalogue kind {profile["component_kind"]!r}')
                    check('1.5', manifest.get('name') == profile['name'], f'Explicit name must equal {profile["name"]!r}')
                    repo = _catalogue_repository(profile)
                    check('1.6', repo is not None and manifest.get('repository') == repo, f'Explicit repository must equal {repo!r}')
                    expected = EXPECTED_PACKAGE_DIRECTORIES.get(cid)
                    record['expected_package_directory'] = expected
                    check(4, expected is not None and dirs == {expected} and expected not in {n for n, _ in root_files},
                          f'Expected package directory {expected!r}; found {sorted(dirs)}' if expected else f'No configured package mapping for {cid}')
                    if expected is None:
                        unavailable(('2.5',), 'No configured package directory')
                    else:
                        init = [i for p, i in entries if p == (expected, '__init__.py') and _regular(i)]
                        check('2.5', len(init) == 1, f'Exact regular {expected}/__init__.py required')
                # Only the exact declared ID can qualify for the size exception.
                limit = MAX_HUB_ZIP_BYTES if (cid == HUB_ID and profile is not None and manifest_name == MANIFEST_NAME and pub == 'brunonlinespace' and kind == 'hub' and profile['component_kind'] == 'hub') else MAX_ZIP_BYTES
                record['size_limit_bytes'] = limit
                check(45, len(data) <= limit, f'Maximum ZIP size for declared ID: {limit:,} bytes')
                icon = manifest.get('icon')
                declared = isinstance(icon, str) and bool(icon)
                check('3.1', declared, 'Explicit icon path required')
                # Use exact archive-relative paths, no suffix matching or normalization.
                safe = declared and '\\' not in icon and '\x00' not in icon and all(part not in ('', '.', '..') for part in icon.split('/')) and ':' not in icon
                check('3.3', bool(safe), 'Icon must be a relative path inside the package')
                if safe:
                    wanted = tuple(icon.split('/'))
                    matched = [i for p, i in entries if p == wanted and _regular(i)]
                    ancestors = [i for p, i in entries if len(p) < len(wanted) and wanted[:len(p)] == p and not i.is_dir()]
                    exists = len(matched) == 1 and not ancestors
                    check('3.2', exists, f'Exact regular icon member required: {icon!r}')
                    if exists:
                        try:
                            icon_bytes = archive.read(matched[0])
                            icon_relative = icon
                            check('3.4', icon.endswith('.png') and _png_structure(icon_bytes), 'Declared icon must be a structurally valid PNG')
                            if checks['3.4']['status'] == 'PASS':
                                try:
                                    check('3.5', _decode_png(icon_bytes), 'PNG must decode successfully')
                                except Exception as exc:
                                    unavailable(('3.5',), f'PNG decoder unavailable or failed: {exc}')
                            else:
                                unavailable(('3.5',), 'Not a structurally valid PNG')
                        except Exception as exc:
                            unavailable(('3.4','3.5'), f'Cannot read declared icon: {exc}')
                else:
                    unavailable(('3.2','3.4','3.5'), 'No safe declared icon path')
                check(15, isinstance(version, str) and bool(VERSION.fullmatch(version)), 'Explicit release version in numeric or established release-marker form required')
                if expected_id is not None:
                    transaction_check('application_id', cid == expected_id, 'Declared ID must match transaction selection')
                if expected_version is not None:
                    transaction_check('version', version == expected_version, 'Declared version must match transaction selection')
            # README, licence and dependency checks are independent of identity
            # and directory failures. Never return early on these failures.
            readmes = [(n, i) for n, i in root_files if n.casefold() == 'readme.md']
            exact_readmes = [i for n, i in readmes if n == 'README.md' and not _is_symlink(i)]
            check(22, bool(readmes), 'Root README.md required')
            check(23, len(readmes) == 1 and len(exact_readmes) == 1, 'Exact regular root README.md required')
            release = None
            if len(exact_readmes) == 1:
                try:
                    text = archive.read(exact_readmes[0]).decode('utf-8')
                    releases = []
                    for line in text.splitlines():
                        line = line.strip()
                        if re.match(r'^(?:\*\*|__)?Current release:', line):
                            match = RELEASE_LINE.fullmatch(line.replace('**','').replace('__','').replace('`',''))
                            releases.append(match.group(1) if match else None)
                    if len(releases) == 1:
                        release = releases[0]
                    check(24, release is not None, 'Exactly one designated Current release declaration required in root README.md')
                    record['readme_release'] = release
                except Exception as exc:
                    unavailable((24,), f'Cannot read root README.md: {exc}')
            else:
                unavailable((24,), 'No unambiguous exact root README.md to read')
            if release is not None and isinstance(version, str) and version:
                check(25, release == version, f'README release {release!r} must equal JSON version {version!r}')
            else:
                unavailable((25,), 'README release or JSON version unavailable for comparison')
            licences = [(p, i) for p, i in entries if not i.is_dir() and re.fullmatch(r'licen[cs]e(?:\..*)?', p[-1], re.I)]
            permitted = [(p, i) for p, i in licences if p[-1] == 'LICENSE' and len(p) in (1,2) and not _is_symlink(i)]
            check(26, bool(permitted), 'LICENSE required at root or inside immediate package')
            check(27, bool(licences) and all(p[-1] == 'LICENSE' and not _is_symlink(i) for p, i in licences), 'Licence filename must be exactly LICENSE, a regular file')
            check(29, bool(licences) and len(licences) == len(permitted), 'Misplaced or incorrectly named LICENSE is not permitted')
            record['licence_paths'] = ['/'.join(p) for p, _ in licences]
            # Inspect each regular licence candidate, even if misplaced, so the
            # log can distinguish incorrect text from incorrect placement.
            licence_results = []
            for p, i in licences:
                try:
                    ok = not _is_symlink(i) and hashlib.sha256(b' '.join(archive.read(i).split())).hexdigest() == GPL3_TEXT_SHA256
                    licence_results.append({'path': '/'.join(p), 'status': 'PASS' if ok else 'FAIL'})
                except Exception as exc:
                    licence_results.append({'path': '/'.join(p), 'status': 'ERROR', 'reason': str(exc)})
            record['licence_content_checks'] = licence_results
            if not licence_results or any(x['status'] == 'ERROR' for x in licence_results):
                unavailable((28,), 'Licence text unavailable or unreadable')
            else:
                check(28, all(x['status'] == 'PASS' for x in licence_results), 'LICENSE must match full GPLv3 reference text (whitespace-insensitive)')
            deps = [(p, i) for p, i in entries if not i.is_dir() and p[-1].casefold() in ('requirements.txt','pyproject.toml')]
            record['dependency_paths'] = ['/'.join(p) for p, _ in deps]
            check(30, bool(deps), 'requirements.txt or pyproject.toml required')
            check(31, bool(deps) and all(len(p) in (1,2) for p, i in deps), 'Dependency declaration must be at root or one level below')
            check(32, bool(deps) and all(p[-1] in ('requirements.txt','pyproject.toml') and not _is_symlink(i) for p, i in deps), 'Exact regular dependency filename required')
            check(33, len({p[-1].casefold() for p, i in deps}) <= 1, 'requirements.txt and pyproject.toml cannot coexist')
            check(34, len(deps) == 1, 'Exactly one dependency declaration required')
            tomls = [(p,i) for p,i in deps if p[-1].casefold() == 'pyproject.toml']
            if not tomls:
                check('4.2', True, 'Not applicable: no pyproject.toml declared')
                check('4.3', True, 'Not applicable: no pyproject.toml declared')
            else:
                parsed = []
                for p,i in tomls:
                    try:
                        import tomllib
                        if not _regular(i): raise ValueError('Not a regular TOML file')
                        obj = tomllib.loads(archive.read(i).decode('utf-8'))
                        parsed.append(obj)
                    except Exception as exc:
                        record.setdefault('toml_errors', []).append({'path':'/'.join(p),'reason':str(exc)})
                check('4.2', len(parsed) == len(tomls), 'All pyproject.toml files must parse as TOML')
                if len(parsed) == len(tomls):
                    versions = [obj['project']['version'] for obj in parsed if isinstance(obj.get('project'),dict) and 'version' in obj['project']]
                    record['toml_project_versions'] = [v if isinstance(v, str) else repr(v) for v in versions]
                    if versions and not isinstance(version,str):
                        unavailable(('4.3',), 'Declared JSON version unavailable')
                    else:
                        check('4.3', all(v == version for v in versions), 'Any TOML project.version must equal JSON version')
                else:
                    unavailable(('4.3',), 'Cannot inspect version in invalid TOML')
        problems = [f'ZIP rule {k}: {v["reason"]}' for k, v in checks.items() if v['status'] == 'FAIL']
        problems += [f'ZIP rule {k}: {v["reason"]}' for k, v in checks.items() if v['status'] == 'ERROR']
        problems += [v['reason'] for v in record['transaction_checks'].values() if v['status'] != 'PASS']
        if problems:
            raise ZipAcceptanceError('; '.join(problems))
        result = AcceptedZip(path, digest, root_parts, members, manifest, profile, data, icon_bytes, icon_relative)
        record['decision'] = 'ACCEPTED'
    except Exception as exc:
        failure = exc if isinstance(exc, ZipAcceptanceError) else ZipAcceptanceError(str(exc))
        record['rejection_reason'] = str(failure)
        # Fatal safety/read errors prevent inspection but never hide an outcome.
        for outcome in checks.values():
            if outcome['status'] == 'ERROR' and outcome['reason'] == 'Prerequisite unavailable':
                outcome['reason'] = f'Cannot evaluate safely: {failure}'
        if record['baseline_safety']['reason'] == 'Archive not inspected':
            record['baseline_safety']['reason'] = f'Archive not inspected: {failure}'
    finally:
        if record['archive_sha256'] is None:
            record['checksum_error'] = str(failure or 'Package not safely readable')
        record['duration_ms'] = round((time.monotonic()-start)*1000,3)
        try:
            if attempt is None:
                _write_record(record)
            else:
                attempt.append(record)
        except Exception as exc:
            raise ZipAcceptanceError(f'ZIP validation record could not be persisted; installation refused: {exc}') from exc
    if failure is not None:
        raise failure
    return result

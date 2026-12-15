"""Optional Developer Intake protocol; never an installation authority.

Resolve only the active managed brunonlinespace runtime. Keep the protocol
probe and the eventual dialog tied to that same executable/entrypoint.
"""
from dataclasses import dataclass
from pathlib import Path
import os
import re
import sys

MIN_VERSION = (0, 3, 2)
PROTOCOL_QUERY = '--developer-intake-protocol-version'
INTAKE_COMMAND = '--developer-intake'


def compatible_version(value):
    match = re.fullmatch(r'(\d+)\.(\d+)\.(\d+)', str(value or ''))
    return bool(match and tuple(map(int, match.groups())) >= MIN_VERSION)


def version_reply_ok(reply, expected_version):
    match = re.fullmatch(r'brunonlinespace (\d+\.\d+\.\d+)', reply.strip())
    return bool(match and compatible_version(match.group(1)) and match.group(1) == expected_version)


def protocol_reply_ok(reply):
    return reply.strip() == '1'


@dataclass(frozen=True)
class IntakeTarget:
    parts: tuple[str, ...]
    cwd: Path
    version: str
    fingerprint: tuple


def active_target(components, editors_root, *, platform=None):
    if not (sys.platform if platform is None else platform).startswith('linux'):
        return None
    entry = next((e for e in components if e.editor_id == 'brunonlinespace'), None)
    if entry is None or not entry.available or not compatible_version(entry.active_version):
        return None
    active = next((v for v in entry.versions if v.version == entry.active_version), None)
    if active is None or active.validation_issue or active.legacy:
        return None
    parts = tuple(entry.command() or ())
    if not parts:
        return None
    # Use the selected runtime, not the other available runtime or a PATH guess.
    try:
        managed_root = Path(editors_root).resolve(strict=True)
        program = Path(parts[0])
        if not program.is_absolute() or not program.is_file() or not os.access(program, os.X_OK):
            return None
        if parts == active.portable_command and active.portable_root:
            root = active.portable_root.resolve(strict=True)
            if root.relative_to(managed_root).parts != ('brunonlinespace', entry.active_version, 'Portable'):
                return None
            entrypoint = root / 'main.py'
            manifest = root / 'suite-pythoine-component.json'
            if (entrypoint.is_symlink() or manifest.is_symlink() or len(parts) != 2
                    or Path(parts[1]).resolve(strict=True) != entrypoint.resolve(strict=True)):
                return None
            paths = (program, entrypoint, manifest)
            cwd = root
        elif parts == active.installed_command and active.appimage_path:
            if len(parts) != 1 or program.resolve(strict=True) != active.appimage_path.resolve(strict=True):
                return None
            image = program.resolve(strict=True)
            rel = image.relative_to(managed_root).parts
            if len(rel) != 4 or rel[:3] != ('brunonlinespace', entry.active_version, 'AppImage') or image.suffix.casefold() != '.appimage':
                return None
            paths = (program,)
            cwd = image.parent
        else:
            return None
        fingerprints = []
        for path in paths:
            if not path.is_file():
                return None
            stat = path.stat()
            fingerprints.append((str(path.resolve()), stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns))
        return IntakeTarget(parts, cwd, entry.active_version, tuple(fingerprints))
    except (OSError, ValueError, RuntimeError):
        return None


def should_delegate_drop(path, *, enabled, shift=False, control=False, forced=None):
    """Only unmodified ZIP drops; explicit overrides and ordinary routes win."""
    return bool(enabled and not shift and not control and not forced and Path(path).suffix.casefold() == '.zip')

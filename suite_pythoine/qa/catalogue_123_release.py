"""1.2.3 scoped catalogue and README gate. Optional real source ZIP check."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
import zipfile

from suite_pythoine import __version__
from suite_pythoine.qa import atlas_115_release as atlas
from suite_pythoine.qa.catalogue_112_checks import check_png
from suite_pythoine.qa.atlas_122_release import check_card_events
from suite_pythoine.catalogue import component_catalog as catalog
from suite_pythoine.install_inspection import inspect_editor_zip
from suite_pythoine.installer import import_zip
from suite_pythoine.registry import inspect_editor_root, discover_editors, editors_for_extension
from suite_pythoine.appimage_inspection import inspect_appimage
from suite_pythoine.store.store_bridge import trusted_catalogue_projection

ROOT = atlas.ROOT
PKG = atlas.MODULE
CHANGED = ['README.md', 'suite-pythoine.json', 'suite_pythoine/SOURCE_MANIFEST.sha256', 'suite_pythoine/__init__.py', 'suite_pythoine/catalogue/component_catalog.py', 'suite_pythoine/components.json', 'suite_pythoine/docs/RELEASE_NOTES.md', 'suite_pythoine/qa/static-qa.sh', 'suite_pythoine/tools/release_check.py']
ADDED = ['suite_pythoine/assets/catalog/portadesk.png', 'suite_pythoine/qa/catalogue_123_release.py']
BASELINE_FINGERPRINT = 'f4863c1baade84221d711f80658e433c009f0d2c5b9f278052c86b379a993b52'
README_SHA = '78db2ab4c9f62641395d4e74192bb00e7949c2a6756168f85ae9288ce34ebf96'
PARENT_CATALOG_SHA = 'a1bfcfa41f24e7dfd32ce584b85db935a980f74257b57bb15e2f1b313f89f95e'
ICON_SHA = 'd29427d7aea56a1887cbc19b507a85a6e50ce3e683afcdf2f974262f3bb6ba34'
PROFILE = {'id': 'portadesk', 'name': 'PortaDesk', 'kind': 'extension', 'publisher_id': 'brunonlinespace', 'description': 'Read-only PDF reader and managed local PDF library.', 'extensions': [], 'identity_hints': ['portadesk', 'PortaDesk'], 'appimage_prefixes': ['PortaDesk'], 'repository': 'pythoine/portadesk', 'capabilities': {'routing': False, 'open': False, 'create': False}, 'config_subdir': 'portadesk2'}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify_package(archive, target):
    info = inspect_editor_zip(archive, python_executable=sys.executable)
    assert (info.editor_id, info.name, info.component_kind, info.publisher_id, info.version, info.extensions) == ('portadesk', 'PortaDesk', 'extension', 'brunonlinespace', '2.1.5', ())
    assert digest(info.icon_bytes) == ICON_SHA
    root = import_zip(archive, target, destination=target/'PortaDesk'/'2.1.5'/'Portable')
    entry = inspect_editor_root(root, python_executable=sys.executable)
    assert (entry.editor_id, entry.component_kind, entry.publisher_id, entry.source_version, entry.capabilities, entry.extensions) == ('portadesk', 'extension', 'brunonlinespace', '2.1.5', (), ())
    assert entry.command() == (sys.executable, str(root/'main.py')) or entry.command() == (str(Path(sys.executable).resolve()), str(root/'main.py'))
    assert digest(entry.icon.read_bytes()) == ICON_SHA
    entries = discover_editors(target, target, {"editor_overrides": {"portadesk": {"active_version": "2.1.5"}}}, python_executable=sys.executable)
    assert len(entries) == 1 and entries[0].editor_id == 'portadesk' and entries[0].available
    assert entries[0].command() == entry.command()
    assert not editors_for_extension(entries, '.pdf')


def run():
    assert __version__ == '1.2.3'
    assert json.loads((ROOT/'suite-pythoine.json').read_text())['version'] == __version__
    atlas.verify_manifest()
    files = {p.relative_to(ROOT).as_posix(): atlas.digest(p) for p in ROOT.rglob('*') if p.is_file() and not any(t in atlas.IGNORED for t in p.relative_to(ROOT).parts)}
    assert len(files) == 261 and set(CHANGED + ADDED) <= files.keys()
    assert digest(''.join(f'{k}={v}\n' for k,v in sorted(files.items()) if k not in CHANGED + ADDED).encode()) == BASELINE_FINGERPRINT
    assert digest((ROOT/'README.md').read_bytes()) == README_SHA
    data = json.loads(catalog.BUNDLED_CATALOG_PATH.read_text())
    assert data['catalog_revision'] == 19 and len(data['components']) == 22
    assert [c for c in data['components'] if c['id'] == 'portadesk'] == [PROFILE]
    data['components'] = [c for c in data['components'] if c['id'] != 'portadesk']
    data['catalog_revision'] = 18
    assert digest(json.dumps(data, ensure_ascii=False, sort_keys=True).encode()) == PARENT_CATALOG_SHA
    profiles = catalog.load_catalog(catalog.BUNDLED_CATALOG_PATH)
    assert len(profiles) == 22
    profile = profiles['portadesk']
    assert profile.kind == 'extension' and not profile.is_routable and not profile.can_create and not profile.extensions and not profile.mime_types
    assert profile.repository == 'pythoine/portadesk' and profile.config_subdir == 'portadesk2'
    assert profiles['portapad'].is_routable and profiles['portapad'].extensions == ('.pdf',)
    assert 'gitten' in profiles and 'brunonlinespace' in profiles
    for cid in profiles:
        icon = catalog.bundled_catalog_icon_path(cid)
        assert icon is not None and icon.is_file(), cid
        check_png(icon)
    icon = catalog.bundled_catalog_icon_path('portadesk')
    assert digest(icon.read_bytes()) == ICON_SHA
    projection = {c['component_id']: c for c in trusted_catalogue_projection()['components']}
    assert projection['portadesk']['repository'] == 'pythoine/portadesk' and projection['portadesk']['kind'] == 'extension'
    assert not projection['portadesk']['capabilities']
    with TemporaryDirectory() as d:
        temp = Path(d)
        cache = temp/'components.json'
        cache.write_text(json.dumps(data))
        with patch.object(catalog, 'default_user_catalog_path', return_value=cache):
            assert catalog._initial_catalog() == profiles
        old = catalog.load_catalog(cache)
        assert catalog.extension_union(old.values()) == catalog.extension_union(profiles.values())
        assert catalog.mime_type_union(old.values()) == catalog.mime_type_union(profiles.values())
        archive = temp/'PortaDesk-2.1.5-source.zip'
        metadata = {'id': 'portadesk', 'name': 'PortaDesk', 'publisher_id': 'brunonlinespace', 'version': '2.1.5', 'component_kind': 'extension', 'extensions': [], 'capabilities': PROFILE['capabilities'], 'portable_command': ['main.py'], 'icon': 'portadesk/assets/icons/portadesk.png'}
        with zipfile.ZipFile(archive, 'w') as z:
            z.writestr('PortaDesk-2.1.5-source/main.py', 'raise AssertionError("must not execute during inspection")\n')
            z.writestr('PortaDesk-2.1.5-source/suite-pythoine-component.json', json.dumps(metadata))
            z.writestr('PortaDesk-2.1.5-source/'+metadata['icon'], icon.read_bytes())
        verify_package(archive, temp/'apps')
        appimage = temp/'PortaDesk-2.1.5-x86_64.AppImage'
        header = bytearray(64); header[:6] = b'\x7fELF\x02\x01'; struct.pack_into('<H', header, 18, 62)
        appimage.write_bytes(header)
        info = inspect_appimage(appimage)
        assert (info.editor_id, info.component_kind, info.version, info.publisher_id, info.extensions) == ('portadesk', 'extension', '2.1.5', 'brunonlinespace', ())
    atlas.verify_ui()
    check_card_events((PKG/'ui/shell/dashboard.py').read_text())
    print('PASS: exact scoped README, all existing catalogue profiles, 22 PNG logos, PortaDesk import/discovery/launch command, synthetic AppImage inspection, revision-18 cache upgrade, unchanged format unions and parent file fingerprint')
    print('NOTE: native Qt launch and real AppImage execution require host testing')


if __name__ == '__main__':
    run()
    if len(sys.argv) > 1:
        with TemporaryDirectory() as temp:
            verify_package(Path(sys.argv[1]), Path(temp)/'apps')
        print('PASS: actual supplied PortaDesk ZIP inspection, import, discovery and launch-command resolution')

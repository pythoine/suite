"""Permanent metadata-only Factory 10X-05 contract regressions."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

from suite_pythoine import __version__
from suite_pythoine.catalogue import component_catalog as catalogue
from suite_pythoine.catalogue.component_policy import (
    can_create_document, can_open_document, can_route_document, document_candidates,
)
from suite_pythoine.registry import inspect_editor_root
from suite_pythoine.appimage_inspection import _identity_from_filename

ROOT = Path(__file__).resolve().parents[2]


class FactoryCompatibilityTests(unittest.TestCase):
    def setUp(self):
        self.manifest = json.loads((ROOT / 'suite-pythoine-component.json').read_text())
        self.hub = next(r for r in json.loads(catalogue.BUNDLED_CATALOG_PATH.read_text())['components']
                        if r['id'] == 'suite-pythoine')

    def test_metadata_identity(self):
        m = self.manifest
        self.assertEqual(m['version'], __version__)
        self.assertEqual(m['id'], 'suite-pythoine')
        self.assertEqual(m['component_kind'], 'hub')
        self.assertEqual(m['publisher'], m['publisher_id'])
        self.assertEqual(m['publisher_id'], 'brunonlinespace')
        self.assertEqual(m['portable_command'], ['main.py'])
        self.assertEqual(m['desktop_id'], 'io.github.brunonlinespace.suite-pythoine')
        self.assertEqual(m['appstream_id'], m['desktop_id'])
        self.assertEqual(m['startup_wm_class'], 'suite-pythoine')
        self.assertEqual(m['desktop_categories'], ['Utility', 'Office', 'Development'])
        self.assertEqual(m['icon'], 'suite_pythoine/assets/suite-pythoine-master-1024.png')
        self.assertTrue((ROOT / m['icon']).is_file())

    def test_complete_bundled_format_union(self):
        rows = [p for p in catalogue.load_catalog().values() if p.is_routable]
        self.assertEqual(self.manifest['extensions'], self.hub['extensions'])
        self.assertEqual(self.manifest['mime_types'], self.hub['mime_types'])
        self.assertEqual(set(self.manifest['extensions']), set(catalogue.extension_union(rows)))
        self.assertEqual(set(self.manifest['mime_types']), set(catalogue.mime_type_union(rows)))
        self.assertEqual(len(self.manifest['extensions']), 37)
        self.assertEqual(len(self.manifest['mime_types']), 24)

    def test_factory_open_does_not_grant_hub_capabilities(self):
        self.assertEqual(self.manifest['capabilities'], {'routing': False, 'open': True, 'create': False})
        self.assertEqual(self.hub['capabilities'], {'routing': False, 'open': False, 'create': False})
        with tempfile.TemporaryDirectory() as tmp:
            entry = inspect_editor_root(ROOT, config={}, installed_dir=Path(tmp),
                                        python_executable=sys.executable, strict_zip=True)
            self.assertEqual(entry.editor_id, 'suite-pythoine')
            self.assertEqual(entry.component_kind, 'hub')
            self.assertTrue(entry.available)
            self.assertFalse(can_open_document(entry))
            self.assertFalse(can_route_document(entry))
            self.assertFalse(can_create_document(entry))
            for ext in self.manifest['extensions']:
                self.assertEqual(document_candidates([entry], ext), [])

    def test_worker_resources_and_smoke_probe(self):
        req = self.manifest['packaging_requirements']
        expected = ['suite_pythoine/suite_uninstall_worker.py',
                    'suite_pythoine/suite_self_restore_worker.py']
        self.assertEqual(req['runtime_resources'], expected)
        for rel in expected:
            path = ROOT / rel
            self.assertTrue(path.is_file())
            compile(path.read_bytes(), str(path), 'exec')
        self.assertEqual(req['smoke_probe']['args'], ['--suite-pythoine-smoke-test'])
        self.assertEqual(req['smoke_probe']['expected'], f'Suite Pythoine {__version__} GUI smoke test passed.')
        self.assertEqual(req['smoke_probe']['timeout'], 60)

    def test_conventional_managed_appimage_filename(self):
        identity = _identity_from_filename(Path(f'Suite-Pythoine-{__version__}-x86_64.AppImage'))
        self.assertEqual(identity[:5], ('suite-pythoine', 'hub', 'Suite Pythoine', 'brunonlinespace', __version__))


if __name__ == '__main__':
    unittest.main()

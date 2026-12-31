"""Current component catalogue and retired standalone drop-path regressions."""
import ast
import json
import tempfile
import unittest
from enum import IntFlag
from pathlib import Path
from types import SimpleNamespace

from suite_pythoine.catalogue import component_catalog as catalog
from suite_pythoine.catalogue.component_policy import is_removed_component, is_removed_artifact_name
from suite_pythoine.catalogue.zip_package_directories import EXPECTED_PACKAGE_DIRECTORIES
from suite_pythoine.appimage_inspection import _identity_from_filename
from suite_pythoine.store.store_bridge import trusted_catalogue_projection

ROOT = catalog.BUNDLED_CATALOG_PATH.parent.parent
RETIRED = ('qrawlina', 'youlina', 'sbooqydoo', 'crawlindo', 'youlindo', 'sbookypad')
NEW = {'pystellation': ('Pystellation', 'pythoine/pystellation', 'pystellation'),
       'felina-fetcher': ('Felina Fetcher', 'brunonlinespace/felina-fetcher', 'felina_fetcher'),
       'mosayq-pad': ('Mosayq Pad', 'pythoine/mosayq-pad', 'mosayq_pad')}


class ComponentRefreshTests(unittest.TestCase):
    def test_new_extension_profiles(self):
        profiles = catalog.load_catalog()
        stores = {row['component_id']: row for row in trusted_catalogue_projection()['components']}
        for cid, (name, repo, directory) in NEW.items():
            p = profiles[cid]
            self.assertEqual((p.name,p.repository,p.kind,p.publisher_id), (name,repo,'extension','brunonlinespace'))
            self.assertFalse(p.capabilities or p.extensions or p.mime_types or p.url_schemes)
            self.assertTrue(catalog.bundled_catalog_icon_path(cid).is_file())
            self.assertEqual(EXPECTED_PACKAGE_DIRECTORIES[cid], directory)
            self.assertEqual(stores[cid]['repository'], repo)
            self.assertEqual(_identity_from_filename(Path(name.replace(' ','-')+'-2.0.0-x86_64.AppImage'))[:5],
                             (cid,'extension',name,'brunonlinespace','2.0.0'))
        self.assertEqual(EXPECTED_PACKAGE_DIRECTORIES['linspectacles'], 'linspectacles')
        self.assertIsNone(profiles['mosayq-pad'].config_subdir)
        self.assertEqual(profiles['mosayq-pad'].description,
                         'Offline, colour-organised notes and checklists with local SQLite storage.')
        import struct
        self.assertEqual(struct.unpack('>II', catalog.bundled_catalog_icon_path('mosayq-pad').read_bytes()[16:24]), (256, 256))

    def test_retired_identity_and_high_revision_cache(self):
        payload = json.loads(catalog.BUNDLED_CATALOG_PATH.read_text())
        payload['catalog_revision'] = 900
        payload['components'] = [r for r in payload['components'] if r['id'] not in NEW]
        for cid in RETIRED:
            self.assertTrue(is_removed_component(cid))
            self.assertTrue(is_removed_artifact_name(cid.title()+'-0.1.0-x86_64'))
            self.assertNotIn(cid, catalog.COMPONENT_PROFILES)
            self.assertNotIn(cid, EXPECTED_PACKAGE_DIRECTORIES)
            self.assertIsNone(catalog.bundled_catalog_icon_path(cid))
            self.assertIsNone(_identity_from_filename(Path(cid+'-0.1.0-x86_64.AppImage')))
            payload['components'].append(dict(id=cid,name=cid.title(),kind='extension',
                publisher_id='brunonlinespace',extensions=[],identity_hints=[cid],
                appimage_prefixes=[cid],url_capabilities=dict(schemes=['http','https'],fallback=True)))
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'cache.json';path.write_text(json.dumps(payload))
            self.assertEqual(catalog.load_catalog(path),catalog.load_catalog())

    def test_beespector_override_survives(self):
        tree=ast.parse((ROOT/'suite_pythoine/app.py').read_text())
        root=next(node for node in tree.body if isinstance(node,ast.ClassDef) and node.name=='SuiteWindow')
        methods={n.name:n for n in root.body if isinstance(n,ast.FunctionDef)}
        self.assertNotIn('_url_candidates',methods)
        self.assertNotIn('_route_url',methods)
        class Mod(IntFlag):
            ControlModifier=1
            ShiftModifier=2
        namespace={'Qt':SimpleNamespace(KeyboardModifier=Mod)}
        node=methods['_drop_override_from_modifiers'];node.decorator_list=[]
        exec(compile(ast.Module(body=[node],type_ignores=[]),'<drop regression>','exec'),namespace)
        mods=Mod.ControlModifier|Mod.ShiftModifier
        override=namespace['_drop_override_from_modifiers']
        self.assertEqual(override(mods,'b'),'beespector')
        for key in ('y','c',''):
            self.assertIsNone(override(mods,key))
        dashboard=(ROOT/'suite_pythoine/ui/shell/dashboard.py').read_text()
        self.assertNotIn('url_choice',dashboard)
        self.assertIn('self.drop_bar.payload_dropped.connect(self.drop_payload_requested)',dashboard)
        self.assertIn('Ctrl+Shift+B: Beespector',dashboard)

if __name__=='__main__':
    unittest.main()

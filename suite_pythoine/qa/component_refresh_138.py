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
RETIRED = ('qrawlina', 'youlina', 'sbooqydoo', 'crawlindo', 'youlindo', 'sbookypad', 'qapytupad', 'kapitulindo', 'qapypad', 'kapipad')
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
        payload['components'] = [r for r in payload['components'] if r['id'] not in NEW and r['id'] != 'qapyturrinco']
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

    def test_qapyturrinco_reader_identity_and_no_legacy_aliases(self):
        import hashlib
        import struct
        from suite_pythoine.appimage_inspection import inspect_appimage
        from suite_pythoine.installer import InstallError
        from suite_pythoine.config import apply_routing_compatibility_migrations
        from suite_pythoine.registry import EditorEntry, UnknownComponentError, _profile_for
        from suite_pythoine.ui.shell.custom_organisation_model import reconcile
        p = catalog.load_catalog()['qapyturrinco']
        self.assertEqual((p.name,p.kind,p.repository,p.config_subdir),
                         ('Qapyturrinco','reader','pythoine/qapyturrinco','qapyturrinco'))
        self.assertEqual(p.extensions, ('.epub',))
        self.assertEqual(p.mime_types, ('application/epub+zip',))
        self.assertEqual(p.capabilities, ('routing','open'))
        self.assertEqual(p.identity_hints, ('qapyturrinco','Qapyturrinco'))
        self.assertEqual(p.appimage_prefixes, ('Qapyturrinco',))
        self.assertEqual(EXPECTED_PACKAGE_DIRECTORIES['qapyturrinco'], 'qapyturrinco')
        self.assertEqual([r.component_id for r in catalog.load_catalog().values() if r.is_routable and '.epub' in r.extensions],
                         ['qapyturrinco'])
        icon = catalog.bundled_catalog_icon_path('qapyturrinco')
        self.assertEqual(struct.unpack('>II',icon.read_bytes()[16:24]),(256,256))
        self.assertEqual(hashlib.sha256(icon.read_bytes()).hexdigest(), 'bfeeb239710aaab7c598e43c4a8fc448bd1367935991fe4e15e275c9291eda0c')
        rows = {r['component_id']:r for r in trusted_catalogue_projection()['components']}
        self.assertEqual(rows['qapyturrinco']['repository'],'pythoine/qapyturrinco')
        retired = ('qapytupad','Qapytu-Pad','Kapitulindo','QapyPad','Qapy-Pad','Kapipad')
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            # Minimal ELF/AppImage header is a name/metadata fixture, not a real executable.
            blob=bytearray(64); blob[:4]=b'\x7fELF'; blob[4:6]=b'\x02\x01'; blob[8:11]=b'AI\x02'
            struct.pack_into('<H',blob,18,62)
            image=base/'Qapyturrinco-0.5.3-x86_64.AppImage'; image.write_bytes(blob)
            info=inspect_appimage(image)
            self.assertEqual((info.editor_id,info.name,info.version,info.component_kind,info.extensions),
                             ('qapyturrinco','Qapyturrinco','0.5.3','reader',('.epub',)))
            for cid in retired:
                self.assertTrue(is_removed_component(cid))
                self.assertNotIn(cid.casefold(),rows)
                old=base/(cid+'-0.5.3-x86_64.AppImage'); old.write_bytes(blob)
                with self.assertRaises(InstallError): inspect_appimage(old)
                folder=base/cid/'0.5.3'/'Portable'; folder.mkdir(parents=True)
                with self.assertRaises(UnknownComponentError):
                    _profile_for(folder,{'id':cid,'name':cid})
                # Even a new-ID manifest may not silently adopt an old folder.
                with self.assertRaises(UnknownComponentError):
                    _profile_for(folder,{'id':'qapyturrinco','name':'Qapyturrinco'})
                self.assertTrue(folder.is_dir())
                prefs={'editor_overrides':{cid:{'active_version':'0.5.3'},'nuxpad':{'active_version':'2.0.0'}},
                       'extension_preferences':{'.epub':cid,'.txt':'nuxpad'},'last_selected_editor':cid,
                       'routing_index':{'components':[{'id':cid}]}}
                self.assertTrue(apply_routing_compatibility_migrations(prefs))
                self.assertEqual(prefs['editor_overrides'],{'nuxpad':{'active_version':'2.0.0'}})
                self.assertEqual(prefs['extension_preferences'],{'.txt':'nuxpad'})
                self.assertIsNone(prefs['last_selected_editor'])
                self.assertEqual(prefs['routing_index'],{})
            entries=[EditorEntry('qapyturrinco','Qapyturrinco',base/'new','reader')]
            layout={'schema_version':1,'groups':[{'id':'books','name':'Books','applications':[*retired,'portapad']}]}
            self.assertEqual(reconcile(layout,entries)['groups'],[
                {'id':'books','name':'Books','applications':['portapad']},
                {'id':'unassigned','name':'Unassigned','applications':['qapyturrinco']}])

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

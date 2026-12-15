"""Permanent catalogue/manifest/desktop/routing parity checks (no GUI required)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from suite_pythoine.catalogue import component_catalog as catalogue
from suite_pythoine.catalogue.component_policy import document_candidates
from suite_pythoine.catalogue.zip_package_directories import EXPECTED_PACKAGE_DIRECTORIES
from suite_pythoine.installer import write_desktop_entry, write_portable_desktop_entry, _primary_desktop_values
from suite_pythoine.registry import inspect_editor_root
from suite_pythoine.routing.routing_index import build_index_payload, load_index
from suite_pythoine.store.store_bridge import trusted_catalogue_projection
from suite_pythoine.qa.atlas_115_release import ROOT

EXPECTED = {
    'nuxpad': '.txt .log .ini .cfg .conf',
    'maqaronypad': '.md .markdown .mdown .mkd',
    'riqatonypad': '.rtf',
    'texdillo-pad': '.tex .bib',
    'sheepy-pad': '.py .pyw .sh .bash .zsh .fish',
    'timblee-pad': '.html .htm .css .xml .xsd .xsl .xslt',
    'jsts-pad': '.js .mjs .cjs .ts .mts .cts .jsx .tsx',
    'portapad': '.pdf',
    'qapytupad': '.epub',
    'dodo-pad': '.wav .flac',
}

class CatalogueRoutingTests(unittest.TestCase):
    def test_bundled_unions(self):
        profiles = catalogue.load_catalog()
        raw = json.loads(catalogue.BUNDLED_CATALOG_PATH.read_text())
        rows = [p for p in profiles.values() if p.is_routable]
        root = json.loads((ROOT/'suite-pythoine-component.json').read_text())
        extensions = catalogue.extension_union(rows)
        mimes = catalogue.mime_type_union(rows)
        self.assertEqual(set(extensions), set(root['extensions']))
        self.assertEqual(len(extensions), len(root['extensions']))
        hub = next(r for r in raw['components'] if r['id']=='suite-pythoine')
        self.assertEqual(set(extensions), set(hub['extensions']))
        self.assertEqual(len(extensions), len(hub['extensions']))
        self.assertEqual(set(mimes), set(hub['mime_types']))
        self.assertEqual(len(mimes), len(hub['mime_types']))
        self.assertEqual(len(extensions),37)
        self.assertEqual(len(mimes),24)
        self.assertEqual(set(EXPECTED_PACKAGE_DIRECTORIES),set(profiles)-{'linspectacles'})
        self.assertEqual(raw['catalog_revision'],22)

    def test_exact_formats_and_capabilities(self):
        profiles = catalogue.load_catalog()
        self.assertEqual({p.component_id for p in profiles.values() if p.is_routable},set(EXPECTED))
        for cid, formats in EXPECTED.items():
            self.assertEqual(set(profiles[cid].extensions),set(formats.split()),cid)
        dodo=profiles['dodo-pad']
        self.assertEqual((dodo.name,dodo.kind,dodo.publisher_id,dodo.repository),('DoDo Pad','editor','brunonlinespace','pythoine/dodo-pad'))
        self.assertEqual(set(dodo.capabilities),{'routing','open','create'})
        self.assertEqual(EXPECTED_PACKAGE_DIRECTORIES['dodo-pad'],'dodo_pad')
        self.assertTrue(catalogue.bundled_catalog_icon_path('dodo-pad').is_file())
        self.assertIsNone(dodo.config_subdir) # No configuration deletion target invented.
        self.assertNotIn('.svg',profiles['timblee-pad'].extensions)
        self.assertEqual(set(dodo.mime_types),{'audio/vnd.wave','audio/flac'})
        self.assertIn('application/x-fishscript',profiles['sheepy-pad'].mime_types)
        self.assertTrue({'application/xml','application/xslt+xml'}<=set(profiles['timblee-pad'].mime_types))

    def test_stale_routing_cache_and_discovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp); entries=[]
            for cid, formats in EXPECTED.items():
                profile=catalogue.COMPONENT_PROFILES[cid]
                root=base/profile.name/'9.0.0'/'Portable'; root.mkdir(parents=True)
                (root/'main.py').write_text('raise AssertionError("do not execute")\n')
                # Deliberately stale manifest extensions: live trusted catalogue wins.
                (root/'suite-pythoine-component.json').write_text(json.dumps(dict(id=cid,name=profile.name,version='9.0.0',publisher_id='brunonlinespace',extensions=['.unrelated'],portable_command=['main.py'],component_kind=profile.kind)))
                entry=inspect_editor_root(root,config={},installed_dir=base,python_executable=sys.executable)
                self.assertEqual(set(entry.extensions),set(formats.split()))
                entries.append(entry)
            payload=build_index_payload(entries,base)
            config={'routing_index':payload}
            targets=load_index(config,base); self.assertIsNotNone(targets)
            for cid, formats in EXPECTED.items():
                for ext in formats.split():
                    self.assertEqual([t.component_id for t in document_candidates(targets,ext)],[cid])
            self.assertFalse(document_candidates(targets,'.svg'))
            payload['catalog_fingerprint']='0'*64
            self.assertIsNone(load_index(config,base))

    def test_desktop_writers(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp); main=base/'main.py'; main.write_text('pass\n')
            image=base/'Suite.AppImage'; image.write_bytes(b'fixture not an executable AppImage')
            expected=set(catalogue.mime_type_union())
            portable=write_portable_desktop_entry('Suite Pythoine','suite-pythoine',(sys.executable,str(main)),applications_dir=base/'portable')
            appimage=write_desktop_entry('Suite Pythoine','suite-pythoine',image,applications_dir=base/'appimage')
            for entry in (portable,appimage):
                values=_primary_desktop_values(entry)
                types=values['MimeType'].strip(';').split(';')
                self.assertEqual(set(types),expected)
                self.assertEqual(len(types),len(expected))
                self.assertTrue({'audio/vnd.wave','audio/flac','application/xml','application/xslt+xml','application/x-fishscript'}<=set(types))

    def test_store_projection(self):
        rows={r['component_id']:r for r in trusted_catalogue_projection()['components']}
        for cid, formats in EXPECTED.items():
            self.assertEqual(set(rows[cid]['extensions']),set(formats.split()))
        self.assertEqual(rows['dodo-pad']['repository'],'pythoine/dodo-pad')
        self.assertNotIn('brunonlinespace',rows)

    def test_old_catalogue_revision_superseded(self):
        with tempfile.TemporaryDirectory() as tmp:
            cache=Path(tmp)/'components.json'
            old=json.loads(catalogue.BUNDLED_CATALOG_PATH.read_text()); old['catalog_revision']=21
            old['components']=[r for r in old['components'] if r['id']!='dodo-pad']
            cache.write_text(json.dumps(old))
            with patch.object(catalogue,'default_user_catalog_path',return_value=cache):
                self.assertEqual(catalogue._initial_catalog(),catalogue.load_catalog())

if __name__=='__main__': unittest.main()

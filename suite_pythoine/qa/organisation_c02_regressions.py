"""C02 model, persistence, controller and optional native UI regressions."""
from __future__ import annotations
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from types import SimpleNamespace
from suite_pythoine.config import ConfigService
from suite_pythoine.registry import EditorEntry
from suite_pythoine.ui.shell.custom_organisation_model import CustomLayout, reconcile, defaults, unsupported_schema, UNASSIGNED
from suite_pythoine.ui.shell.organisation_model import organise_applications, normalize_organisation_mode, CUSTOM, COMPONENT_TYPE, ALPHABETICAL
from suite_pythoine.qa.organisation_c01_regressions import sample, members, extracted, PACKAGE
from suite_pythoine.ui.shell.dashboard_model import filter_and_sort_editors
import importlib.util
import os

class CustomTests(unittest.TestCase):
    def setUp(self):
        self.entries = sample()
        self.model = CustomLayout(None, self.entries)

    def test_initial_and_modes(self):
        self.assertEqual(normalize_organisation_mode(CUSTOM), CUSTOM)
        self.assertEqual([g['id'] for g in self.model.groups], ['editor','reader','extension',UNASSIGNED])
        self.assertEqual(self.model.group('editor')['applications'], ['m','z'])
        self.assertEqual(self.model.group(UNASSIGNED)['applications'], [])

    def test_create_rename_reorder(self):
        gid = self.model.add(' Writing ')
        self.model.rename(gid, 'Documents')
        self.model.move_group(gid, 0)
        self.assertEqual(self.model.groups[0]['id'], gid)
        self.assertEqual(self.model.groups[0]['name'], 'Documents')
        for name in ('documents','Unassigned','  '):
            with self.assertRaises(ValueError): self.model.add(name)
        with self.assertRaises(ValueError): self.model.rename(UNASSIGNED,'Other')
        with self.assertRaises(ValueError): self.model.move_group(UNASSIGNED,0)
        with self.assertRaises(ValueError): self.model.move_group(gid,len(self.model.groups)-1)
        with self.assertRaises(ValueError): self.model.remove(UNASSIGNED)

    def test_moves_and_remove(self):
        self.model.move_app('z','editor',0)
        self.assertEqual(self.model.group('editor')['applications'],['z','m'])
        self.model.move_app('z','reader',0)
        self.assertEqual(self.model.group('reader')['applications'],['z','a'])
        self.model.move_app('z',UNASSIGNED)
        with self.assertRaises(ValueError): self.model.move_app('z','editor',99)
        self.model.remove('reader')
        self.assertEqual(self.model.group(UNASSIGNED)['applications'],['z','a'])
        self.assertCountEqual([a for g in self.model.groups for a in g['applications']], [e.editor_id for e in self.entries])

    def test_lifecycle_and_duplicate_records(self):
        self.model.move_app('z','reader',0)
        new = EditorEntry('new','New',Path('/new'),'editor')
        absent = [e for e in self.entries if e.editor_id != 'z']
        layout = reconcile(self.model.value, absent+[new])
        self.assertEqual(layout['groups'][1]['applications'],['z','a'])
        self.assertEqual(layout['groups'][-1]['applications'],['new'])
        duplicate = EditorEntry('z','Zulu',Path('/other'),'extension')
        result = organise_applications(self.entries+[new,duplicate],CUSTOM,layout)
        self.assertEqual([e.editor_id for e in next(g for g in result if g.label=='Readers').members],['z','z','a'])
        self.assertCountEqual(map(id,members(result)),map(id,self.entries+[new,duplicate]))

    def test_search_relative_order(self):
        self.model.move_app('z','editor',0)
        self.model.move_group('extension',0)
        full = members(organise_applications(self.entries,CUSTOM,self.model.value))
        subset = filter_and_sort_editors(self.entries,'e','modified')
        self.assertEqual(members(organise_applications(subset,CUSTOM,self.model.value)),[e for e in full if e in subset])

    def test_normalisation_and_future_schema(self):
        raw = {'schema_version':1,'groups':[None,{'id':'x','name':'X','applications':['absent','z',None]}, {'id':'x','name':'x','applications':['z','a']}, {'id':'unassigned','name':'Other','applications':['b']},{'id':'unassigned','applications':['m']}]}
        before = json.dumps(raw)
        value = reconcile(raw,self.entries)
        self.assertEqual(json.dumps(raw),before)
        self.assertEqual(value,reconcile(value,self.entries))
        groups = value['groups']
        self.assertEqual(groups[0]['applications'],['absent','z'])
        self.assertEqual(groups[1]['applications'],['a'])
        self.assertEqual(groups[-1]['applications'],['b','m','store-pythoine'])
        self.assertEqual(len({g['id'] for g in groups}),len(groups))
        self.assertEqual(len({g['name'].casefold() for g in groups}),len(groups))
        future={'schema_version':2,'groups':[]}
        self.assertTrue(unsupported_schema(future))
        self.assertEqual(reconcile(future,self.entries),defaults(self.entries))
        self.assertEqual(future,{'schema_version':2,'groups':[]})

    def test_restore_and_cancel_copy(self):
        raw = self.model.value
        prior = json.dumps(raw)
        working = CustomLayout(raw,self.entries)
        working.move_app('z','reader')
        working.add('Other')
        working.restore()
        self.assertEqual(working.value, defaults(self.entries))
        self.assertEqual(json.dumps(raw),prior)
        absent=CustomLayout(raw,self.entries[1:]); absent.restore()
        self.assertIn('z',absent.group(UNASSIGNED)['applications'])

    def test_atomic_save_and_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'prefs.json'; r=Path(tmp)/'registry.json'
            config=ConfigService(p,registry_path=r)
            self.assertIsNone(config.get('custom_organisation'))
            self.assertTrue(config.commit_organisation({'application_organisation':CUSTOM,'custom_organisation':self.model.value}))
            before=p.read_bytes()
            with patch.object(config,'save',return_value=False):
                self.assertFalse(config.commit_organisation({'application_organisation':ALPHABETICAL,'custom_organisation':{'bad':1}}))
            self.assertEqual(config.get('application_organisation'),CUSTOM)
            self.assertEqual(config.get('custom_organisation'),self.model.value)
            self.assertEqual(p.read_bytes(),before)
            fresh=ConfigService(p,registry_path=r)
            self.assertEqual(fresh.get('application_organisation'),CUSTOM)
            self.assertEqual(fresh.get('custom_organisation'),self.model.value)
            self.assertFalse(r.exists())
            future={'schema_version':2,'groups':[]}
            self.assertTrue(fresh.commit_organisation({'custom_organisation':future}))
            self.assertEqual(ConfigService(p,registry_path=r).get('custom_organisation'),future)

    def test_sidebar_eligibility_and_controller(self):
        self.model.move_app('z','reader',0)
        scope={'organise_applications':organise_applications}
        group=extracted(PACKAGE/'app.py','_sidebar_organisation_groups',scope)
        owner=SimpleNamespace(editors=[self.entries[0],self.entries[2]],readers=[self.entries[1]],extensions=self.entries[3:],_application_organisation=CUSTOM,config=Mock())
        owner.config.get.return_value=self.model.value
        self.assertEqual([e.editor_id for e in members(group(owner))],['m','z','a','b'])
        self.assertIn('store-pythoine',[e.editor_id for e in members(organise_applications(self.entries,CUSTOM,self.model.value))])
        switch=extracted(PACKAGE/'app.py','_set_application_organisation',{'normalize_organisation_mode':normalize_organisation_mode,'reconcile':reconcile,'unsupported_schema':unsupported_schema})
        owner=Mock(); owner._application_organisation=COMPONENT_TYPE; owner.config.get.return_value=None
        owner.config.commit_organisation.return_value=True; owner.organisation_actions={CUSTOM:Mock()}; owner._organisation_inventory.return_value=self.entries
        switch(owner,CUSTOM)
        owner.config.commit_organisation.assert_called_once_with({'application_organisation':CUSTOM,'custom_organisation':defaults(self.entries)})
        owner.refresh_editors.assert_not_called(); owner._rebuild_editor_pages.assert_not_called()

    def test_drop_dispatch_and_rejection(self):
        # Execute the actual tree drop handler using minimal stand-ins for Qt.
        from types import SimpleNamespace as NS
        D = NS(AboveItem=1, BelowItem=2, OnItem=3, OnViewport=4)
        handler = extracted(PACKAGE/'ui/dialogs/custom_organisation.py','dropEvent',{'QAbstractItemView':NS(DropIndicatorPosition=D),'ROLE':0})
        class Item:
            def __init__(self, key, parent=None): self.key, self.p = key, parent
            def parent(self): return self.p
            def data(self,*_): return self.key
            def indexOfChild(self,item): return 0
        group=Item('editor'); other=Item('reader'); app=Item('z',group)
        tree=Mock(); tree.owner=NS(layout_model=self.model,populate=Mock())
        tree._drag_item.return_value=app; tree.itemAt.return_value=other; tree.dropIndicatorPosition.return_value=D.OnItem
        event=Mock(); event.source.return_value=tree
        handler(tree,event)
        event.acceptProposedAction.assert_called_once()
        self.assertEqual(self.model.group('reader')['applications'],['a','z'])
        tree._drag_item.return_value=group; event=Mock(); event.source.return_value=tree
        handler(tree,event); event.ignore.assert_called_once()
        tree._drag_item.return_value=app; event=Mock(); event.source.return_value=object()
        handler(tree,event); event.ignore.assert_called_once()
        self.assertEqual(self.model.group('reader')['applications'],['a','z'])

    def test_reconcile_lifecycle_and_future_payload(self):
        update=extracted(PACKAGE/'app.py','_reconcile_custom_organisation',{'reconcile':reconcile,'unsupported_schema':unsupported_schema})
        owner=Mock(); owner._application_organisation=CUSTOM; owner._organisation_inventory.return_value=self.entries
        owner.config.get.return_value={'schema_version':2,'groups':[]}
        update(owner); owner.config.commit_organisation.assert_not_called()
        owner.config.get.return_value=None; owner.config.commit_organisation.return_value=True
        update(owner); owner.config.commit_organisation.assert_called_once_with({'custom_organisation':defaults(self.entries)})

@unittest.skipUnless(importlib.util.find_spec('PyQt6'),'PyQt6 not installed')
class NativeCustomTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PyQt6.QtWidgets import QApplication
        cls.app=QApplication.instance() or QApplication([])

    def test_dialog_model_and_accept(self):
        from suite_pythoine.ui.dialogs.custom_organisation import CustomOrganisationDialog, ROLE
        commit=Mock(return_value=True)
        dialog=CustomOrganisationDialog(None,sample(),commit)
        self.addCleanup(dialog.deleteLater)
        gid=dialog.layout_model.add('Writing'); dialog.layout_model.move_app('z',gid)
        dialog.populate((False,'z'))
        self.assertEqual(dialog.tree.currentItem().data(0,ROLE),'z')
        dialog.accept(); commit.assert_called_once_with(dialog.layout_model.value)

    def test_dashboard_custom_order(self):
        from suite_pythoine.ui.shell.dashboard import EditorDashboard,EditorCard
        dash=EditorDashboard('Suite Pythoine',Path('/tmp')); self.addCleanup(dash.deleteLater)
        model=CustomLayout(None,sample()); model.move_app('z','editor',0); model.move_group('extension',0)
        dash.set_components(sample()); dash.set_sort_mode('modified'); dash.set_custom_organisation(model.value); dash.set_organisation_mode(CUSTOM)
        for scroll in (dash.list_scroll,dash.grid_scroll):
            self.assertEqual([c.editor.editor_id for c in scroll.widget().findChildren(EditorCard)],['b','store-pythoine','z','m','a'])
        self.assertFalse(dash.sort.isEnabled()); self.assertEqual(dash.sort_mode(),'modified')

if __name__=='__main__': unittest.main(verbosity=2)

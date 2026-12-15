"""C03 resilience: real preference I/O, model invariants and controller boundaries."""
from __future__ import annotations
import copy
import importlib.util
import os
import random
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch
from suite_pythoine.config import ConfigService
from suite_pythoine.registry import EditorEntry
from suite_pythoine.ui.shell.custom_organisation_model import CustomLayout, reconcile, defaults, unsupported_schema
from suite_pythoine.ui.shell.organisation_model import organise_applications, normalize_organisation_mode, CUSTOM, COMPONENT_TYPE, ALPHABETICAL
from suite_pythoine.qa.organisation_c01_regressions import PACKAGE, sample, members, extracted

class ClosureTests(unittest.TestCase):
    def test_malformed_reconciliation_idempotence(self):
        entries = sample()
        raw = {'schema_version':1, 'groups':[None, {'id':'same','name':'Writing','applications':['z','unknown',None,'z']}, {'id':'same','name':'writing','applications':['a','unknown']}, {'name':'','applications':42}, {'id':'unassigned','applications':['b']}, {'name':'Unassigned','applications':['m','a']}]}
        snapshot = copy.deepcopy(raw)
        layout = reconcile(raw, entries)
        self.assertEqual(reconcile(layout, reversed(entries)),layout)
        self.assertEqual(raw,snapshot)
        ids = [aid for g in layout['groups'] for aid in g['applications']]
        self.assertCountEqual(ids,[e.editor_id for e in entries]+['unknown'])
        self.assertEqual(len(set(g['id'] for g in layout['groups'])),len(layout['groups']))
        self.assertEqual(len(set(g['name'].casefold() for g in layout['groups'])),len(layout['groups']))

    def test_filtered_fallback_uses_full_inventory(self):
        # Same component ID with differing technical kind: filtering cannot reclassify the group.
        entries = sample() + [EditorEntry('z','Zulu alternate',Path('/alt'),'reader')]
        for raw in (None, {'schema_version':2,'groups':[]}, {'groups':False}):
            whole = organise_applications(entries,CUSTOM,raw)
            subset = [entries[-1]]
            filtered = organise_applications(subset,CUSTOM,raw,inventory=entries)
            self.assertEqual(filtered[0].group_id, next(g.group_id for g in whole if entries[-1] in g.members))
            self.assertEqual(members(filtered),subset)
            self.assertCountEqual(map(id,members(whole)),map(id,entries))

    def test_randomized_layout_moves_preserve_membership(self):
        rng = random.Random(3)
        entries = sample()
        model = CustomLayout(None,entries)
        for n in range(8): model.add(f'Group {n}')
        for _ in range(200):
            group = rng.choice(model.groups)
            aid = rng.choice(entries).editor_id
            model.move_app(aid,group['id'])
            movable = rng.choice(model.groups[:-1])
            model.move_group(movable['id'],rng.randrange(len(model.groups)-1))
            self.assertEqual(model.value,reconcile(model.value,entries))
            self.assertCountEqual([a for g in model.groups for a in g['applications']],[e.editor_id for e in entries])

    def test_exception_rollback_and_future_schema_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'prefs.json'; reg=Path(tmp)/'registry.json'
            config=ConfigService(path,registry_path=reg)
            layout=defaults(sample())
            self.assertTrue(config.commit_organisation({'custom_organisation':layout,'application_organisation':CUSTOM}))
            prior=path.read_bytes()
            with patch.object(config,'save',side_effect=RuntimeError('simulated failure')), self.assertLogs('suite_pythoine.config',level='ERROR'):
                self.assertFalse(config.commit_organisation({'application_organisation':ALPHABETICAL,'custom_organisation':None}))
            self.assertEqual(config.get('custom_organisation'),layout)
            self.assertEqual(config.get('application_organisation'),CUSTOM)
            self.assertEqual(path.read_bytes(),prior)
            self.assertEqual(ConfigService(path,registry_path=reg).get('application_organisation'),CUSTOM)
            future={'schema_version':2,'groups':[{'id':'future'}]}
            self.assertTrue(config.commit_organisation({'custom_organisation':future}))
            self.assertFalse(config.commit_organisation({'custom_organisation':layout}))
            self.assertTrue(config.commit_organisation({'application_organisation':ALPHABETICAL}))
            self.assertEqual(ConfigService(path,registry_path=reg).get('custom_organisation'),future)
            self.assertFalse(reg.exists())

    def test_serialization_failure_cleans_temp_and_copies_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'prefs.json'; reg=Path(tmp)/'registry.json'
            config=ConfigService(path,registry_path=reg)
            layout=defaults(sample())
            self.assertTrue(config.commit_organisation({'custom_organisation':layout}))
            prior=path.read_bytes()
            layout['groups'].clear()
            self.assertNotEqual(config.get('custom_organisation'),layout)
            with self.assertLogs('suite_pythoine.config',level='ERROR'):
                self.assertFalse(config.commit_organisation({'custom_organisation':{'bad':object()}}))
            self.assertEqual(path.read_bytes(),prior)
            self.assertEqual(list(Path(tmp).glob('.*.tmp')),[])
            self.assertEqual(config.get('custom_organisation'),defaults(sample()))

    def test_watcher_merge_on_dialog_commit(self):
        initial=sample(); new=EditorEntry('new','New',Path('/new'),'reader')
        vanished=EditorEntry('vanished','Vanished',Path('/vanished'),'editor')
        raw=defaults(initial)
        saved=copy.deepcopy(raw)
        owner=Mock(); owner._application_organisation=CUSTOM
        owner.config.get.side_effect=lambda key: saved
        owner._organisation_inventory.side_effect=[initial,initial+[new]]
        owner.config.commit_organisation.return_value=True
        def dialog_factory(value,entries,commit,parent):
            model=CustomLayout(value,entries); model.move_app('z','reader',0)
            # A watcher discovers and subsequently loses a component while dialog open.
            saved['groups'][-1]['applications'].append(vanished.editor_id)
            self.assertTrue(commit(model.value))
            return NS(exec=lambda:1)
        edit=extracted(PACKAGE/'app.py','_edit_custom_organisation',{'unsupported_schema':unsupported_schema,'reconcile':reconcile,'CustomOrganisationDialog':dialog_factory,'QDialog':NS(DialogCode=NS(Accepted=1))})
        edit(owner)
        committed=owner.config.commit_organisation.call_args.args[0]['custom_organisation']
        self.assertEqual(committed['groups'][1]['applications'],['z','a'])
        self.assertEqual(committed['groups'][-1]['applications'],['new','vanished'])
        owner.refresh_editors.assert_not_called(); owner._rebuild_editor_pages.assert_not_called()

    def test_controller_failed_mode_change_preserves_state(self):
        switch=extracted(PACKAGE/'app.py','_set_application_organisation',{'normalize_organisation_mode':normalize_organisation_mode,'reconcile':reconcile,'unsupported_schema':unsupported_schema,'QMessageBox':Mock()})
        owner=Mock(); owner._application_organisation=COMPONENT_TYPE
        owner.config.get.return_value=None; owner.config.commit_organisation.return_value=False
        owner.organisation_actions={COMPONENT_TYPE:Mock(),ALPHABETICAL:Mock()}
        switch(owner,ALPHABETICAL)
        self.assertEqual(owner._application_organisation,COMPONENT_TYPE)
        owner.organisation_actions[COMPONENT_TYPE].setChecked.assert_called_once_with(True)
        owner.dashboard.set_organisation_mode.assert_not_called(); owner._render_application_sidebar.assert_not_called()

    def test_drag_identity_not_current_selection(self):
        lookup=extracted(PACKAGE/'ui/dialogs/custom_organisation.py','_drag_item',{'ROLE':0})
        a,b=Mock(),Mock(); a.data.return_value='z'; b.data.return_value='m'
        group=Mock(); group.childCount.return_value=2; group.child.side_effect=[a,b]
        tree=Mock(); tree._drag_source=(False,'z'); tree.topLevelItemCount.return_value=1; tree.topLevelItem.return_value=group; tree.currentItem.return_value=b
        self.assertIs(lookup(tree),a); tree.currentItem.assert_not_called()
        tree._drag_source=None; self.assertIsNone(lookup(tree))
        tree._drag_source=(False,'missing'); group.child.side_effect=[a,b]; self.assertIsNone(lookup(tree))

    def test_viewport_drop_does_not_mutate(self):
        D=NS(AboveItem=1,BelowItem=2,OnItem=3,OnViewport=4)
        drop=extracted(PACKAGE/'ui/dialogs/custom_organisation.py','dropEvent',{'QAbstractItemView':NS(DropIndicatorPosition=D),'ROLE':0})
        tree=Mock(); tree._drag_item.return_value=Mock(); tree.itemAt.return_value=Mock(); tree.dropIndicatorPosition.return_value=D.OnViewport
        event=Mock(); event.source.return_value=tree
        drop(tree,event); event.ignore.assert_called_once(); tree.owner.layout_model.move_app.assert_not_called(); tree.owner.populate.assert_not_called()

@unittest.skipUnless(importlib.util.find_spec('PyQt6'),'PyQt6 not installed')
class NativeClosureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PyQt6.QtWidgets import QApplication
        cls.app=QApplication.instance() or QApplication([])

    def test_save_exception_dialog_stays_open_and_retry(self):
        from PyQt6.QtWidgets import QDialog
        from suite_pythoine.ui.dialogs.custom_organisation import CustomOrganisationDialog
        commit=Mock(side_effect=[RuntimeError('simulated failure'),True])
        dialog=CustomOrganisationDialog(None,sample(),commit)
        self.addCleanup(dialog.deleteLater)
        with patch('suite_pythoine.ui.dialogs.custom_organisation.QMessageBox.warning') as warning, self.assertLogs('suite_pythoine.ui.dialogs.custom_organisation',level='ERROR'):
            dialog.accept(); warning.assert_called_once()
        self.assertNotEqual(dialog.result(),QDialog.DialogCode.Accepted)
        dialog.accept(); self.assertEqual(dialog.result(),QDialog.DialogCode.Accepted)

    def test_drag_identity_resolves_after_selection_change(self):
        from suite_pythoine.ui.dialogs.custom_organisation import CustomOrganisationDialog
        dialog=CustomOrganisationDialog(None,sample(),Mock(return_value=True)); self.addCleanup(dialog.deleteLater)
        group=dialog.tree.topLevelItem(0); a=group.child(0); b=group.child(1)
        dialog.tree._drag_source=(False,'m'); dialog.tree.setCurrentItem(b)
        self.assertIs(dialog.tree._drag_item(),a)

if __name__=='__main__': unittest.main(verbosity=2)

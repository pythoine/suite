"""Corrective regressions for retired custom memberships and file-only drops."""
from __future__ import annotations

import ast
import importlib.util
import json
import os
from enum import IntFlag
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from suite_pythoine.config import ConfigService
from suite_pythoine.catalogue.component_catalog import load_catalog
from suite_pythoine.registry import EditorEntry
from suite_pythoine.runtime.delegated_intake import should_delegate_drop
from suite_pythoine.ui.shell.custom_organisation_model import (
    CustomLayout, defaults, reconcile, unsupported_schema,
)

PACKAGE = Path(__file__).resolve().parents[1]
RETIRED = ('qrawlina', 'sbooqydoo', 'youlina', 'crawlindo', 'sbookypad', 'youlindo')
DASHBOARD = PACKAGE/'ui/shell/dashboard.py'
APP = PACKAGE/'app.py'


def function(path, name, scope, owner=None):
    tree = ast.parse(path.read_text())
    parent = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == owner) if owner else tree
    node = next(n for n in parent.body if isinstance(n, ast.FunctionDef) and n.name == name)
    node.decorator_list = []
    # Isolate the real method without importing a GUI; annotations must not
    # require Qt types in the headless namespace.
    node.returns = None
    for arg in node.args.args:
        arg.annotation = None
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(path), 'exec'), scope)
    return scope[name]


def saved_layout():
    return {'schema_version': 1, 'groups': [
        {'id':'writing', 'name':'Writing', 'applications':['nuxpad', 'qrawlina', 'future-component']},
        {'id':'tools', 'name':'My Tools', 'applications':['gitten','Youlina','crawlindo']},
        {'id':'unassigned', 'name':'Unassigned', 'applications':['qrawlina','sbooqydoo','youlina','linspectacles','sbookypad','youlindo']},
    ]}


def active_entries():
    return [EditorEntry('nuxpad','Nuxpad',Path('/nuxpad'),'editor'),
            EditorEntry('gitten','gitten',Path('/gitten'),'extension'),
            EditorEntry('pystellation','Pystellation',Path('/pystellation'),'extension'),
            EditorEntry('felina-fetcher','Felina Fetcher',Path('/felina'),'extension')]


class Modifier(IntFlag):
    ControlModifier = 1
    ShiftModifier = 2


class LocalURI:
    """Headless stand-in for Qt's URI representation; native cases below."""
    def __init__(self, text): self.text = text

    @classmethod
    def fromUserInput(cls, text):
        return cls('file://' + text if text.startswith('/') else text)

    def isLocalFile(self):
        return self.text.startswith('file://')

    def toLocalFile(self):
        return self.text[7:] if self.isLocalFile() else ''


class Mime:
    def __init__(self, urls=(), text=''):
        self._urls, self._text = list(urls), text

    def hasUrls(self): return bool(self._urls)
    def urls(self): return self._urls
    def hasText(self): return bool(self._text)
    def text(self): return self._text


class CorrectiveTests(unittest.TestCase):
    def test_retired_memberships_removed_without_reset(self):
        original=saved_layout()
        untouched=json.dumps(original)
        value=reconcile(original,active_entries())
        self.assertEqual(json.dumps(original),untouched)
        self.assertEqual(value['groups'][0], {'id':'writing','name':'Writing','applications':['nuxpad','future-component']})
        self.assertEqual(value['groups'][1], {'id':'tools','name':'My Tools','applications':['gitten']})
        self.assertEqual(value['groups'][2], {'id':'unassigned','name':'Unassigned',
            'applications':['linspectacles','felina-fetcher','pystellation']})
        self.assertEqual(reconcile(value,active_entries()),value)
        model=CustomLayout(original,active_entries())
        model.restore()
        self.assertIn('linspectacles',model.group('unassigned')['applications'])
        self.assertIn('future-component',model.group('unassigned')['applications'])
        self.assertFalse(set(RETIRED)&{a for g in model.groups for a in g['applications']})
        stale_entry=EditorEntry('qrawlina','Qrawlina',Path('/old'),'extension')
        reset=defaults(active_entries()+[stale_entry],RETIRED)
        self.assertFalse(set(RETIRED)&{a for g in reset['groups'] for a in g['applications']})
        self.assertEqual(load_catalog()['pystellation'].kind,'extension')

    def test_startup_reconciliation_persists_and_future_schema_is_preserved(self):
        reconcile_controller=function(APP,'_reconcile_custom_organisation',
            {'reconcile':reconcile,'unsupported_schema':unsupported_schema},'SuiteWindow')
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'prefs.json'; registry=Path(tmp)/'retired-registry.json'
            config=ConfigService(path,registry_path=registry)
            original=saved_layout()
            self.assertTrue(config.commit_organisation({'application_organisation':'component_type','custom_organisation':original}))
            owner=SimpleNamespace(config=config,_application_organisation='component_type',
                _organisation_inventory=active_entries,dashboard=Mock(),_status=Mock())
            reconcile_controller(owner)
            expected=reconcile(original,active_entries())
            self.assertEqual(ConfigService(path,registry_path=registry).get('custom_organisation'),expected)
            owner.dashboard.set_custom_organisation.assert_called_once_with(expected,render=False)
            before=path.read_bytes()
            reconcile_controller(owner)
            self.assertEqual(path.read_bytes(),before)
            future={'schema_version':2,'groups':original['groups']}
            self.assertTrue(config.commit_organisation({'custom_organisation':future}))
            before=path.read_bytes()
            reconcile_controller(owner)
            self.assertEqual(path.read_bytes(),before)
            self.assertEqual(config.get('custom_organisation'),future)

    def test_file_payload_gate_and_both_drop_surfaces(self):
        scope={'QUrl':LocalURI,'Qt':SimpleNamespace(DropAction=SimpleNamespace(CopyAction=1),
                      KeyboardModifier=Modifier),'Path':Path,'should_delegate_drop':should_delegate_drop}
        gate=function(DASHBOARD,'local_file_drop_payloads',scope)
        local=LocalURI('file:///tmp/example.py')
        archive=LocalURI('file:///tmp/application.zip')
        appimage=LocalURI('file:///tmp/application.AppImage')
        remote=LocalURI('https://example.org/video')
        cases=[
            (Mime([remote]),[]), (Mime(text='https://youtube.com/watch?v=x'),[]),
            (Mime(text='ftp://example.org/file'),[]), (Mime(text='random text'),[]),
            (Mime([LocalURI('file://')]),[]), (Mime(),[]),
            (Mime([local]),[local]), (Mime([remote,archive,appimage]),[archive,appimage]),
        ]
        for mime, expected in cases:
            self.assertEqual(gate(mime),expected)
        self.assertEqual(gate(Mime(text='/tmp/local.txt'))[0].toLocalFile(),'/tmp/local.txt')
        for path, owner_name in [(DASHBOARD,'DropBar'),(APP,'SuiteWindow')]:
            handlers={n:function(path,n,scope,owner_name) for n in ('dragEnterEvent','dragMoveEvent','dropEvent')}
            for mime,expected in cases:
                for name,handler in handlers.items():
                    owner=Mock(); event=Mock()
                    event.mimeData.return_value=mime
                    event.modifiers.return_value=SimpleNamespace(value=0)
                    handler(owner,event)
                    if expected:
                        event.accept.assert_called_once()
                        event.setDropAction.assert_called_once_with(1)
                        event.ignore.assert_not_called()
                        if name=='dropEvent':
                            call=owner.payload_dropped.emit if owner_name=='DropBar' else owner._handle_drop_payloads
                            call.assert_called_once_with(expected,0)
                    else:
                        event.ignore.assert_called_once()
                        event.accept.assert_not_called()
                        owner.payload_dropped.emit.assert_not_called()
                        owner._handle_drop_payloads.assert_not_called()

    def test_controller_routes_only_local_files(self):
        scope={'QUrl':LocalURI,'Qt':SimpleNamespace(KeyboardModifier=Modifier),
               'Path':Path,'should_delegate_drop':should_delegate_drop}
        override=function(APP,'_drop_override_from_modifiers',scope,'SuiteWindow')
        dispatch=function(APP,'_handle_drop_payloads',scope,'SuiteWindow')
        owner=Mock();owner._drop_override_armed='';owner._drop_letter_key=''
        owner._drop_override_from_modifiers.side_effect=override
        owner._developer_mode.enabled=False
        remote=LocalURI('https://example.org/file.py')
        local=LocalURI('file:///tmp/test.py');archive=LocalURI('file:///tmp/test.zip')
        image=LocalURI('file:///tmp/test.AppImage')
        dispatch(owner,[remote,local,archive,image],0)
        self.assertEqual([c.args[0] for c in owner.route_file.call_args_list],
                         [Path('/tmp/test.py'),Path('/tmp/test.zip'),Path('/tmp/test.AppImage')])
        owner.launcher.open_url.assert_not_called()
        owner._launch_component_argument.assert_not_called()
        owner._developer_mode.request.assert_not_called()
        owner.reset_mock();owner._developer_mode.enabled=True
        dispatch(owner,[archive,remote],0)
        owner._developer_mode.request.assert_called_once_with(Path('/tmp/test.zip'))
        owner.route_file.assert_not_called()
        owner.reset_mock();owner._drop_override_armed='beespector'
        dispatch(owner,[remote,local],0)
        owner._launch_component_argument.assert_called_once_with('beespector','/tmp/test.py','Beespector')
        owner.launcher.open_url.assert_not_called()
        owner.route_file.assert_not_called()
        self.assertEqual(owner._drop_override_armed,'')

    def test_visible_guidance_and_unrelated_help_links(self):
        dashboard=DASHBOARD.read_text()
        self.assertIn('Drop a file or application ZIP/AppImage here',dashboard)
        self.assertNotIn('Drop a file, URL',dashboard)
        self.assertNotIn('open web URLs',dashboard)
        self.assertNotIn('supported URL payloads',(PACKAGE/'ui/dialogs/quick_tour.py').read_text())
        app=APP.read_text()
        self.assertNotIn('def _route_url(',app)
        self.assertIn('self.launcher.open_url(GITHUB_URL)',app)
        self.assertIn('self.launcher.open_url(ISSUES_URL)',app)


@unittest.skipUnless(importlib.util.find_spec('PyQt6'),'PyQt6 not installed')
class NativeCorrectiveTests(unittest.TestCase):
    def test_native_mime_and_organiser(self):
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PyQt6.QtCore import QMimeData, QUrl
        from PyQt6.QtWidgets import QApplication
        from suite_pythoine.ui.shell.dashboard import local_file_drop_payloads, DropBar
        from suite_pythoine.ui.dialogs.custom_organisation import CustomOrganisationDialog, ROLE
        app=QApplication.instance() or QApplication([])
        mime=QMimeData()
        mime.setUrls([QUrl('https://example.org'),QUrl.fromLocalFile('/tmp/example.py')])
        self.assertEqual([p.toLocalFile() for p in local_file_drop_payloads(mime)],['/tmp/example.py'])
        mime=QMimeData(); mime.setText('https://example.org')
        self.assertEqual(local_file_drop_payloads(mime),[])
        bar=DropBar(); self.addCleanup(bar.deleteLater)
        self.assertEqual(bar.label.text(),'Drop a file or application ZIP/AppImage here')
        dialog=CustomOrganisationDialog(saved_layout(),active_entries(),Mock(return_value=True))
        self.addCleanup(dialog.deleteLater)
        rows=[g.child(i).data(0,ROLE) for g in (dialog.tree.topLevelItem(j) for j in range(dialog.tree.topLevelItemCount())) for i in range(g.childCount())]
        self.assertNotIn('qrawlina',rows); self.assertNotIn('sbooqydoo',rows); self.assertNotIn('youlina',rows)
        self.assertIn('linspectacles',rows)

if __name__=='__main__': unittest.main()

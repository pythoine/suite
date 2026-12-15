"""C01 headless tests and optional native Qt presentation tests."""
from __future__ import annotations

import ast
import importlib.util
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from suite_pythoine.config import ConfigService
from suite_pythoine.registry import EditorEntry
from suite_pythoine.ui.shell.dashboard_model import filter_and_sort_editors
from suite_pythoine.ui.shell.organisation_model import (
    ALPHABETICAL, COMPONENT_TYPE, normalize_organisation_mode, organise_applications,
)

PACKAGE = Path(__file__).resolve().parents[1]


def sample():
    return [EditorEntry('z', 'Zulu', Path('/z'), 'editor', modified=3),
            EditorEntry('a', 'alpha', Path('/a'), 'reader', modified=1),
            EditorEntry('m', 'Middle', Path('/m'), 'editor', modified=2),
            EditorEntry('b', 'Beta', Path('/b'), 'extension', modified=4),
            EditorEntry('store-pythoine', 'Store Pythoine', Path('/store'), 'extension')]


def members(groups):
    return [entry for group in groups for entry in group.members]


def extracted(path, name, namespace=None):
    """Execute actual isolated controller methods without substituting Qt runtime."""
    tree = ast.parse(path.read_text())
    node = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == name)
    node.decorator_list = []
    scope = dict(namespace or {})
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(path), 'exec'), scope)
    return scope[name]


class OrganisationTests(unittest.TestCase):
    def test_technical_parity(self):
        entries = sample()
        groups = organise_applications(entries)
        self.assertEqual([g.label for g in groups], ['Editors', 'Readers', 'Extensions'])
        self.assertEqual([[e.editor_id for e in g.members] for g in groups], [['z', 'm'], ['a'], ['b', 'store-pythoine']])
        for sort in ('title_az', 'title_za', 'modified'):
            ordered = filter_and_sort_editors(entries, '', sort)
            self.assertEqual(members(organise_applications(ordered)),
                             [e for kind in ('editor','reader','extension') for e in ordered if e.component_kind == kind])

    def test_alphabetical_identity_and_ties(self):
        entries = sample() + [EditorEntry('a2', 'ALPHA', Path('/x')), EditorEntry('a', 'alpha', Path('/0'))]
        groups = organise_applications(reversed(entries), ALPHABETICAL)
        self.assertEqual([(g.group_id, g.label) for g in groups], [('applications', 'Applications')])
        self.assertEqual([str(e.root) for e in groups[0].members], ['/0', '/a', '/x', '/b', '/m', '/store', '/z'])
        self.assertCountEqual(map(id, entries), map(id, members(groups)))
        self.assertEqual(groups, organise_applications(entries, ALPHABETICAL))

    def test_empty_and_search(self):
        for mode in (COMPONENT_TYPE, ALPHABETICAL):
            self.assertEqual(organise_applications([], mode), ())
            found = filter_and_sort_editors(sample(), 'middle', 'title_az')
            self.assertEqual([e.editor_id for e in members(organise_applications(found, mode))], ['m'])

    def test_lifecycle_and_no_mutation(self):
        entries = sample()
        before = [(e.editor_id,e.component_kind,e.root) for e in entries]
        organise_applications(entries, ALPHABETICAL)
        self.assertEqual(before, [(e.editor_id,e.component_kind,e.root) for e in entries])
        new = EditorEntry('new', 'Aardvark', Path('/new'), 'extension')
        self.assertIs(members(organise_applications(entries + [new], ALPHABETICAL))[0], new)
        self.assertNotIn(entries[0], members(organise_applications(entries[1:], ALPHABETICAL)))

    def test_invalid_modes(self):
        for value in (None, {}, [], False, 7, 'ALPHABETICAL', '', 'unknown'):
            self.assertEqual(normalize_organisation_mode(value), COMPONENT_TYPE)
        self.assertEqual(normalize_organisation_mode(ALPHABETICAL), ALPHABETICAL)

    def test_config_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'preferences.json'
            registry = Path(tmp)/'obsolete-registry.json'
            config = ConfigService(path, registry_path=registry)
            self.assertEqual(config.get('application_organisation'), COMPONENT_TYPE)
            config.update({'application_organisation': ALPHABETICAL, 'dashboard_sort':'modified'}, save=True)
            loaded = ConfigService(path, registry_path=registry)
            self.assertEqual(loaded.get('application_organisation'), ALPHABETICAL)
            self.assertEqual(loaded.get('dashboard_sort'), 'modified')
            self.assertFalse(registry.exists())
            for invalid in ('unknown', [], {}, 2, None):
                path.write_text(json.dumps({'application_organisation': invalid}))
                self.assertEqual(ConfigService(path, registry_path=registry).get('application_organisation'), COMPONENT_TYPE)

    def test_controller_is_presentation_only(self):
        switch = extracted(PACKAGE/'app.py', '_set_application_organisation',
                           {'normalize_organisation_mode': normalize_organisation_mode, 'unsupported_schema': lambda raw: False})
        owner = Mock()
        owner._application_organisation = COMPONENT_TYPE
        owner.config.commit_organisation.return_value = True
        owner.organisation_actions = {mode: Mock() for mode in (COMPONENT_TYPE, ALPHABETICAL)}
        switch(owner, ALPHABETICAL)
        self.assertEqual(owner._application_organisation, ALPHABETICAL)
        owner.dashboard.set_organisation_mode.assert_called_once_with(ALPHABETICAL)
        owner._render_application_sidebar.assert_called_once_with(preserve_selection=True)
        owner._sync_launcher_inventory.assert_called_once_with()
        owner.config.commit_organisation.assert_called_once_with({'application_organisation': ALPHABETICAL})
        owner.refresh_editors.assert_not_called()
        owner._rebuild_editor_pages.assert_not_called()
        self.assertNotIn('stack', [call[0] for call in owner.mock_calls])
        switch(owner, ALPHABETICAL)
        owner.config.commit_organisation.assert_called_once()

    def test_sidebar_and_launcher_share_eligibility(self):
        scope = {'organise_applications': organise_applications}
        group = extracted(PACKAGE/'app.py', '_sidebar_organisation_groups', scope)
        sync = extracted(PACKAGE/'app.py', '_sync_launcher_inventory')
        entries = sample()
        owner = SimpleNamespace(editors=[entries[0],entries[2]], readers=[entries[1]],
                                extensions=entries[3:], _application_organisation=ALPHABETICAL,
                                _sidebar_launcher=Mock(), config=Mock(), _entry_key=lambda entry: str(entry.root))
        owner._sidebar_organisation_groups = lambda: group(owner)
        sync(owner)
        expected = [('APPLICATIONS', [(str(e.root),e) for e in members(group(owner))])]
        owner._sidebar_launcher.set_entries.assert_called_once_with(expected)
        self.assertEqual([e.editor_id for e in members(group(owner))], ['a','b','m','z'])
        self.assertIn('store-pythoine', [e.editor_id for e in members(organise_applications(entries, ALPHABETICAL))])

    def test_sort_preference_controller(self):
        path = PACKAGE/'ui/shell/dashboard.py'
        scope = {'ALPHABETICAL': ALPHABETICAL, 'COMPONENT_TYPE': COMPONENT_TYPE, 'normalize_organisation_mode': normalize_organisation_mode}
        sync = extracted(path, '_sync_sort_control', scope)
        switch = extracted(path, 'set_organisation_mode', scope)
        owner = SimpleNamespace(_organisation_mode=COMPONENT_TYPE, _sort_mode='modified', sort=Mock(), _apply=Mock())
        owner.sort.findData.side_effect = {'title_az':0,'modified':2}.__getitem__
        owner._sync_sort_control = lambda: sync(owner)
        switch(owner, ALPHABETICAL)
        owner.sort.setCurrentIndex.assert_called_with(0)
        owner.sort.setEnabled.assert_called_with(False)
        self.assertEqual(owner._sort_mode, 'modified')
        switch(owner, COMPONENT_TYPE)
        owner.sort.setCurrentIndex.assert_called_with(2)
        owner.sort.setEnabled.assert_called_with(True)
        self.assertEqual(owner._sort_mode, 'modified')
        close = (PACKAGE/'app.py').read_text()
        self.assertIn('"dashboard_sort": self.dashboard.sort_mode()', close)


@unittest.skipUnless(importlib.util.find_spec('PyQt6'), 'PyQt6 not installed')
class NativeOrganisationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from PyQt6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def test_dashboard_both_views_and_sort(self):
        from PyQt6.QtWidgets import QLabel
        from suite_pythoine.ui.shell.dashboard import EditorDashboard, EditorCard
        dashboard = EditorDashboard('Suite Pythoine', Path('/tmp'))
        self.addCleanup(dashboard.deleteLater)
        dashboard.set_components(sample())
        dashboard.set_sort_mode('modified')
        for mode, expected in ((ALPHABETICAL, ['a','b','m','store-pythoine','z']),
                               (COMPONENT_TYPE, ['z','m','a','b','store-pythoine'])):
            dashboard.set_organisation_mode(mode)
            for scroll in (dashboard.list_scroll, dashboard.grid_scroll):
                cards = scroll.widget().findChildren(EditorCard)
                self.assertEqual([c.editor.editor_id for c in cards], expected)
                labels = [label.text() for label in scroll.widget().findChildren(QLabel)]
                self.assertIn('Applications' if mode == ALPHABETICAL else 'Editors', labels)
            self.assertEqual(dashboard.sort.isEnabled(), mode == COMPONENT_TYPE)
            self.assertEqual(dashboard.sort_mode(), 'modified')
        dashboard.set_organisation_mode(ALPHABETICAL)
        dashboard.set_search_text('middle')
        self.assertEqual([c.editor.editor_id for c in dashboard.grid_scroll.widget().findChildren(EditorCard)], ['m'])

    def test_sidebar_selection_and_launcher(self):
        from PyQt6.QtCore import Qt, QSize
        from PyQt6.QtGui import QIcon
        from PyQt6.QtWidgets import QListWidget, QListWidgetItem
        from suite_pythoine.ui.shell.sidebar_launcher import SidebarLauncher
        scope = {'Qt':Qt,'QSize':QSize,'QIcon':QIcon,'QListWidgetItem':QListWidgetItem,
                 'EditorEntry':EditorEntry,'organise_applications':organise_applications}
        group = extracted(PACKAGE/'app.py','_sidebar_organisation_groups',scope)
        render = extracted(PACKAGE/'app.py','_render_application_sidebar',scope)
        sync = extracted(PACKAGE/'app.py','_sync_launcher_inventory')
        entries = sample()
        widget = QListWidget()
        launcher = SidebarLauncher()
        self.addCleanup(widget.deleteLater)
        self.addCleanup(launcher.deleteLater)
        owner = SimpleNamespace(editors=[entries[0],entries[2]],readers=[entries[1]],extensions=entries[3:],
                                _application_organisation=COMPONENT_TYPE,editor_list=widget,
                                _sidebar_application_keys=set(), config=Mock(), _entry_key=lambda e:str(e.root), _sidebar_launcher=launcher)
        owner._sidebar_organisation_groups=lambda:group(owner)
        render(owner)
        widget.setCurrentRow(1)
        self.assertEqual(widget.currentItem().data(Qt.ItemDataRole.UserRole), '/z')
        signal=Mock()
        widget.currentItemChanged.connect(signal)
        owner._application_organisation=ALPHABETICAL
        render(owner,preserve_selection=True)
        signal.assert_not_called()
        self.assertEqual(widget.currentItem().data(Qt.ItemDataRole.UserRole), '/z')
        sync(owner)
        self.assertEqual([launcher.entries.item(i).data(Qt.ItemDataRole.UserRole) for i in range(1,launcher.entries.count())], ['/a','/b','/m','/z'])


if __name__ == '__main__':
    unittest.main(verbosity=2)

"""1.3.5 menu hierarchy and signal wiring; native check when Qt is available."""
import ast
import importlib.util
import os
import unittest
from types import SimpleNamespace
from unittest.mock import Mock
from suite_pythoine.qa.organisation_c01_regressions import PACKAGE


def menu_fragment(owner, view, action, group):
    tree = ast.parse((PACKAGE / 'app.py').read_text())
    method = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == '_make_menu')
    start = next(i for i, n in enumerate(method.body) if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) and n.targets[0].id == 'dashboard_settings')
    end = next(i for i, n in enumerate(method.body) if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) and n.targets[0].id == 'current_theme')
    exec(compile(ast.Module(body=method.body[start:end], type_ignores=[]), '<actual dashboard menu>', 'exec'), {'self': owner, 'view': view, 'QAction': action, 'QActionGroup': group})


class Action:
    def __init__(self, label, parent, checkable=False):
        self.label, self.checkable, self.checked, self.shortcut = label, checkable, False, None
        self.triggered = SimpleNamespace(connect=lambda callback: setattr(self, 'callback', callback))
    def setChecked(self, value): self.checked = value
    def setShortcut(self, value): self.shortcut = value


class Menu:
    def __init__(self, label): self.label, self.items = label, []
    def addMenu(self, label):
        item = Menu(label); self.items.append(item); return item
    def addAction(self, action): self.items.append(action)
    def addSeparator(self): self.items.append(None)


class DashboardSettingsTests(unittest.TestCase):
    def test_hierarchy_and_original_actions(self):
        for mode in ('component_type', 'alphabetical', 'custom'):
            owner = Mock(); owner._application_organisation = mode
            view = Menu('View')
            menu_fragment(owner, view, Action, lambda parent: Mock())
            self.assertEqual([m.label for m in view.items], ['Dashboard Settings'])
            layout, visibility, scheme = view.items[0].items
            self.assertEqual([m.label for m in (layout, visibility, scheme)], ['Layout', 'Visibility', 'Scheme'])
            self.assertEqual(layout.items, [owner.list_action, owner.grid_action])
            self.assertEqual(visibility.items, [owner.icons_action, owner.drop_bar_action])
            self.assertEqual([a.label if a else None for a in scheme.items], ['Default','Alphabetical','Custom',None,'Custom Settings…'])
            self.assertEqual(scheme.items[:3], list(owner.organisation_actions.values()))
            self.assertIs(scheme.items[-1], owner.custom_organisation_settings_action)
            self.assertEqual([a.checked for a in scheme.items[:3]], [k == mode for k in owner.organisation_actions])
            self.assertTrue(all(a.checkable for a in layout.items + visibility.items + scheme.items[:3]))
            self.assertEqual(owner.icons_action.shortcut, 'Ctrl+Alt+Shift+I')
            self.assertEqual(owner.drop_bar_action.shortcut, 'Ctrl+Alt+Shift+B')
            owner.organisation_group.setExclusive.assert_called_once_with(True)
            for key, action in owner.organisation_actions.items():
                action.callback(False)
                owner._set_application_organisation.assert_called_with(key)
            for action, value in ((owner.list_action, 'list'), (owner.grid_action, 'grid')):
                action.callback(); owner._set_dashboard_view.assert_called_with(value)
            owner.icons_action.callback(); owner._toggle_dashboard_icons.assert_called_once()
            owner.drop_bar_action.callback(); owner._toggle_drop_bar.assert_called_once()
            scheme.items[-1].callback(); owner._edit_custom_organisation.assert_called_once()


@unittest.skipUnless(importlib.util.find_spec('PyQt6'), 'PyQt6 not installed')
class NativeDashboardSettingsTests(unittest.TestCase):
    def test_native_menu(self):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from PyQt6.QtWidgets import QApplication, QMenu, QWidget
        from PyQt6.QtGui import QAction, QActionGroup
        app = QApplication.instance() or QApplication([])
        owner = QWidget(); owner._application_organisation = 'custom'
        for name in ('_set_dashboard_view','_toggle_dashboard_icons','_toggle_drop_bar','_set_application_organisation','_edit_custom_organisation'):
            setattr(owner, name, Mock())
        view = QMenu('View', owner)
        menu_fragment(owner, view, QAction, QActionGroup)
        settings = view.actions()[0].menu()
        self.assertEqual([a.text() for a in settings.actions()], ['Layout','Visibility','Scheme'])
        scheme = settings.actions()[2].menu()
        self.assertEqual([a.text() for a in scheme.actions()], ['Default','Alphabetical','Custom','','Custom Settings…'])
        self.assertTrue(owner.organisation_actions['custom'].isChecked())
        owner.organisation_actions['component_type'].trigger()
        owner._set_application_organisation.assert_called_once_with('component_type')
        self.assertTrue(owner.organisation_actions['component_type'].isChecked())
        self.assertFalse(owner.organisation_actions['custom'].isChecked())
        owner.deleteLater()

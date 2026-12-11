"""Headless checks of the actual installer identity rows and narrow UI changes."""
from __future__ import annotations

import ast
import hashlib
from pathlib import Path
from types import SimpleNamespace

PACKAGE = Path(__file__).resolve().parents[1]


def baseline_appimage_wizard(text: str) -> str:
    new = ('        form.addRow("Application ID:", _plain_label(inspection.editor_id or "Not declared", wrap=False))\n'
           '        form.addRow("Publisher ID:", _plain_label(inspection.publisher_id or "Not declared", wrap=False))')
    old = '        form.addRow("Application ID:", _plain_label(inspection.publisher_id, wrap=False))'
    assert text.count(new) == 1
    return text.replace(new, old)


def method(filename: str, classname: str, name: str) -> ast.FunctionDef:
    tree = ast.parse((PACKAGE / filename).read_text(encoding='utf8'))
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == classname)
    return next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == name)


def identity_rows(filename: str, classname: str, layout: str) -> None:
    node = method(filename, classname, '__init__')
    rows = [n for n in node.body if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
            and isinstance(n.value.func, ast.Attribute) and n.value.func.attr == 'addRow'
            and isinstance(n.value.func.value, ast.Name) and n.value.func.value.id == layout]
    names = [n.value.args[0].value for n in rows if isinstance(n.value.args[0], ast.Constant)]
    assert names.count('Application ID:') == names.count('Publisher ID:') == 1
    assert names.index('Publisher ID:') == names.index('Application ID:') + 1
    selected = [n for n in rows if isinstance(n.value.args[0], ast.Constant)
                and n.value.args[0].value in ('Application ID:', 'Publisher ID:')]
    code = compile(ast.Module(body=selected, type_ignores=[]), filename, 'exec')
    for appid, publisher, expected in (
        ('nuxpad', 'brunonlinespace', ('nuxpad', 'brunonlinespace')),
        ('texdillopad', 'brunonlinespace', ('texdillopad', 'brunonlinespace')),
        ('brunonlinespace', 'brunonlinespace', ('brunonlinespace', 'brunonlinespace')),
        ('another-app', 'another-publisher', ('another-app', 'another-publisher')),
        ('', '', ('Not declared', 'Not declared')),
    ):
        seen = []
        exec(code, {'inspection': SimpleNamespace(editor_id=appid, publisher_id=publisher),
                    layout: SimpleNamespace(addRow=lambda label, value: seen.append((label, value))),
                    '_plain_label': lambda value, *, wrap: value})
        assert seen == [('Application ID:', expected[0]), ('Publisher ID:', expected[1])], seen


def run() -> None:
    identity_rows('install_wizard.py', 'WelcomePage', 'details')
    identity_rows('appimage_wizard.py', 'AppImageWelcomePage', 'form')
    menu = method('app.py', 'SuiteWindow', '_make_menu')
    entries = []
    for statement in menu.body:
        call = statement.value if isinstance(statement, (ast.Assign, ast.Expr)) else None
        if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Attribute):
            continue
        if not isinstance(call.func.value, ast.Name) or call.func.value.id != 'view':
            continue
        if call.func.attr == 'addSeparator':
            entries.append('|')
        elif call.func.attr == 'addMenu':
            entries.append(call.args[0].value)
        elif call.func.attr == 'addAction':
            entries.append(ast.unparse(call.args[0]))
    assert entries == ['self.dashboard_action', 'Dashboard Settings', '|', 'self.sidebar_action',
                       'Sidebar Position', 'self.fullscreen_action', 'App Theme'], entries
    menu_text = ast.unparse(menu)
    assert "self.fullscreen_action.setShortcut('F11')" in menu_text
    assert 'self.fullscreen_action.triggered.connect(self._toggle_fullscreen)' in menu_text
    assert 'theme_menu.addAction(self.theme_actions[value])' in menu_text
    about = method('app.py', 'SuiteWindow', 'about')
    text = ast.unparse(about)
    assert 'ricopad' not in text.casefold() and 'RiqatonyPad' in text
    assert 'dialog.resize(980, dialog.height())' in text
    assert 'dialog.adjustSize()' in text and 'dialog.setMinimumWidth(390)' in text
    print('PASS: both welcome-page identity rows executed for five distinct/matching/absent ID cases each')
    print('PASS: exact View action order, Full Screen shortcut and handler, theme submenu wiring, About text and width')

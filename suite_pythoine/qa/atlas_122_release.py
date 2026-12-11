"""1.2.2 scoped Dashboard regression gate; optional real Qt test via --qt."""
from __future__ import annotations

import ast
import hashlib
import json
import sys
from pathlib import Path
from types import SimpleNamespace
from enum import IntFlag

from suite_pythoine import __version__
from suite_pythoine.qa import atlas_115_release as atlas
from suite_pythoine.qa.atlas_116_release import verify_view_menu
from suite_pythoine.qa.atlas_119_release import _dynamic_launch_test
from suite_pythoine.qa.atlas_121_release import check_actual_status

ROOT = atlas.ROOT
PKG = atlas.MODULE
CHANGED = {
    'README.md', 'suite-pythoine.json', 'suite_pythoine/SOURCE_MANIFEST.sha256',
    'suite_pythoine/__init__.py', 'suite_pythoine/app.py',
    'suite_pythoine/docs/RELEASE_NOTES.md', 'suite_pythoine/qa/static-qa.sh',
    'suite_pythoine/tools/release_check.py', 'suite_pythoine/ui/shell/dashboard.py',
    'suite_pythoine/qa/atlas_122_release.py',
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def check_card_events(source):
    # Execute the production event handlers with observable Qt-free doubles.
    class Modifier(IntFlag):
        NoModifier = 0
        KeypadModifier = 1
        ControlModifier = 2
        ShiftModifier = 4
    Qt = SimpleNamespace(MouseButton=SimpleNamespace(LeftButton=1, RightButton=2),
                         FocusReason=SimpleNamespace(MouseFocusReason=1),
                         Key=SimpleNamespace(Key_Return=1, Key_Enter=2),
                         KeyboardModifier=Modifier)
    class Base:
        def __init__(self):
            self.editor = object()
            self.focus = False
            self.calls = []
            self.details_requested = SimpleNamespace(emit=lambda entry: self.calls.append(('details', entry)))
        def hasFocus(self): return self.focus
        def setFocus(self, reason): self.focus = True
        def update(self): self.calls.append('repaint')
        def mousePressEvent(self, event): self.calls.append('base press')
        def mouseDoubleClickEvent(self, event): self.calls.append('base double')
        def keyPressEvent(self, event): self.calls.append('base key')
        def focusInEvent(self, event): self.calls.append('base focus in')
        def focusOutEvent(self, event): self.calls.append('base focus out')
    class Event:
        def __init__(self, *, button=1, key=1, modifiers=Modifier.NoModifier, repeat=False):
            self.accepted = False
            self.button = lambda: button
            self.key = lambda: key
            self.modifiers = lambda: modifiers
            self.isAutoRepeat = lambda: repeat
        def accept(self): self.accepted = True
    tree = ast.parse(source)
    card = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'EditorCard')
    handlers = {'mousePressEvent', 'mouseDoubleClickEvent', 'keyPressEvent', 'focusInEvent', 'focusOutEvent'}
    card.body = [n for n in card.body if isinstance(n, ast.FunctionDef) and n.name in handlers]
    assert len(card.body) == len(handlers)
    card.bases = [ast.Name(id='Base', ctx=ast.Load())]
    ns = {'Base': Base, 'Qt': Qt}
    exec(compile(ast.fix_missing_locations(ast.Module(body=[card], type_ignores=[])), '<production card handlers>', 'exec'), ns)
    a, b = ns['EditorCard'](), ns['EditorCard']()
    e = Event(); a.mousePressEvent(e)
    assert e.accepted and a.focus and a.calls == []
    e = Event(); a.mouseDoubleClickEvent(e)
    assert e.accepted and a.calls == [('details', a.editor)]
    for key, mod in [(1, Modifier.NoModifier), (2, Modifier.KeypadModifier), (2, Modifier.NoModifier)]:
        a.calls.clear(); e = Event(key=key, modifiers=mod); a.keyPressEvent(e)
        assert e.accepted and a.calls == [('details', a.editor)]
    a.calls.clear(); e = Event(repeat=True); a.keyPressEvent(e)
    assert e.accepted and not a.calls
    for key, mod in [(1, Modifier.ControlModifier), (1, Modifier.ShiftModifier), (3, Modifier.NoModifier)]:
        a.calls.clear(); e = Event(key=key, modifiers=mod); a.keyPressEvent(e)
        assert not e.accepted and a.calls == ['base key']
    e = Event(); b.keyPressEvent(e)
    assert not e.accepted and b.calls == ['base key']
    a.calls.clear(); a.mousePressEvent(Event(button=2)); a.mouseDoubleClickEvent(Event(button=2))
    assert a.calls == ['base press', 'base double']
    a.calls.clear(); a.focusInEvent(Event()); a.focusOutEvent(Event())
    assert a.calls == ['base focus in', 'repaint', 'base focus out', 'repaint']


def run():
    assert __version__ == '1.2.2'
    assert json.loads((ROOT/'suite-pythoine.json').read_text())['version'] == __version__
    readme = (ROOT/'README.md').read_bytes()
    assert readme.count(b'**Current release:** `1.2.2`') == 1
    assert digest(readme.replace(b'**Current release:** `1.2.2`', b'**Current release:** `1.2.1`', 1)) == '5c076ef76f49fb58a75ddd284795969135e564deb084c8ce162de3710af58604'
    atlas.verify_manifest()
    actual = {p.relative_to(ROOT).as_posix(): atlas.digest(p) for p in ROOT.rglob('*')
              if p.is_file() and not any(t in atlas.IGNORED for t in p.relative_to(ROOT).parts)}
    assert len(actual) == 259 and CHANGED <= actual.keys()
    fingerprint = ''.join(f'{p}={sha}\n' for p, sha in sorted(actual.items()) if p not in CHANGED)
    assert digest(fingerprint.encode()) == 'c44a35e6f62fcd33266363153ea7d78c42d1e2dbc75705cac6d02d5b3304ffa6'
    atlas.verify_ui(); verify_view_menu()
    app = (PKG/'app.py').read_text()
    dash = (PKG/'ui/shell/dashboard.py').read_text()
    tree = ast.parse(app)
    _dynamic_launch_test(tree); check_actual_status(tree)
    assert 'QLabel("APPLICATION WORKSPACE", hero)' in dash and 'YOUR APPLICATION WORKSPACE' not in dash
    assert '"Discover, launch and manage your applications from one place."\n            " Each installed tool stays independent and ready to use."' in dash
    assert dash.count('QPushButton("Launch…")') == 1 and 'QPushButton("New File…")' not in dash
    assert 'self.launch_button.hide()' not in dash and 'set_launcher_button_visible' not in dash + app
    assert 'self.launch_button.clicked.connect(self.launch_prompt_requested.emit)' in dash
    assert 'self.dashboard.launch_prompt_requested.connect(self.launch_prompt)' in app
    assert 'self.new_action.setShortcut("Ctrl+N")' in app and 'self.new_action.triggered.connect(self.new_file_prompt)' in app
    assert 'self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)' in dash
    assert 'card.details_requested.connect(self.details_requested)' in dash
    assert 'self.dashboard.details_requested.connect(self.show_editor_details)' in app
    assert dash.count('self._wire_card(card)') == 2
    assert 'tools.addAction(self.store_action)\n        tools.addAction(self.refresh_action)\n        tools.addSeparator()' in app
    assert app.count('tools.addAction(self.refresh_action)') == 1
    assert 'tools = self.menuBar().addMenu("Tools")\n        self.hub_details_action' in app
    assert 'self.refresh_action.setShortcut("Shift+F5")' in app and 'self.refresh_action.triggered.connect(self.refresh_editors)' in app
    assert '("Store Pythoine" if self._store_is_installed() else "Get More Applications", self.store_action),\n                ("Refresh Applications", self.refresh_action),' in app
    check_card_events(dash)
    notes = (PKG/'docs/RELEASE_NOTES.md').read_bytes()
    start = notes.index(b'## Suite Pythoine 1.2.1')
    assert digest(notes[start:]) == '1998e998f4ba078de0dd1a211e5fe75149e809fa4561e7f6c2f400fc56cfe010'
    print('PASS: 1.2.2 Dashboard wording, chooser wiring, card event handlers and Tools ordering')
    print('PASS: full parent preservation fingerprint, exact README substitution, manifest, inherited launch/status/View checks')
    print('NOTE: live Qt interaction and visual acceptance require separate Qt test')


def qt_test():
    from PyQt6.QtCore import Qt
    from PyQt6.QtTest import QTest
    from PyQt6.QtWidgets import QApplication, QLabel, QPushButton
    from suite_pythoine.registry import EditorEntry
    from suite_pythoine.ui.shell.dashboard import EditorDashboard, EditorCard
    app = QApplication.instance() or QApplication([])
    dashboard = EditorDashboard('Suite Pythoine', ROOT)
    entries = [EditorEntry('nuxpad', 'Nuxpad', ROOT, portable_command=('python', 'main.py')),
               EditorEntry('beespector', 'Beespector', ROOT, component_kind='reader')]
    dashboard.set_components(entries)
    dashboard.resize(1000, 800); dashboard.show(); dashboard.activateWindow(); app.processEvents()
    seen = []; launches = []
    dashboard.details_requested.connect(seen.append)
    dashboard.launch_prompt_requested.connect(lambda: launches.append('chooser'))
    for mode in ('list', 'grid'):
        dashboard.set_view_mode(mode); app.processEvents()
        cards = dashboard.pages.currentWidget().widget().findChildren(EditorCard)
        assert len(cards) == 2
        for card in cards:
            label = card.findChildren(QLabel)[0]
            seen.clear(); QTest.mouseClick(label, Qt.MouseButton.LeftButton)
            assert card.hasFocus() and not seen
            QTest.keyClick(card, Qt.Key.Key_Return); assert seen == [card.editor]
            seen.clear(); QTest.keyClick(card, Qt.Key.Key_Enter, Qt.KeyboardModifier.KeypadModifier)
            assert seen == [card.editor]
            seen.clear(); QTest.mouseDClick(label, Qt.MouseButton.LeftButton)
            assert seen == [card.editor]
            seen.clear(); button = next(b for b in card.findChildren(QPushButton) if b.text() == 'Details')
            QTest.mouseClick(button, Qt.MouseButton.LeftButton); assert seen == [card.editor]
        assert dashboard.launch_button.isVisible()
    QTest.mouseClick(dashboard.launch_button, Qt.MouseButton.LeftButton)
    assert launches == ['chooser']
    dashboard.close()
    print('PASS: real Qt List/Grid card focus, Return/keypad Enter, double-click, Details and chooser signal')


if __name__ == '__main__':
    run()
    if '--qt' in sys.argv:
        qt_test()

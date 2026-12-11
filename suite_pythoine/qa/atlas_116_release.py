"""Suite Pythoine 1.1.6 narrow View-menu separator release gate.

The 1.1.3 check expecting no separator is historical; the current View
order now intentionally includes a divider before Full Screen.
"""
from __future__ import annotations
import ast
import json
from pathlib import Path
from suite_pythoine import __version__
from suite_pythoine.qa import atlas_115_release as parent

ROOT = Path(__file__).resolve().parents[2]
PKG = ROOT/'suite_pythoine'

def verify_view_menu():
    tree = ast.parse((PKG/'app.py').read_text(encoding='utf-8'))
    suite_window = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'SuiteWindow')
    menu = next(node for node in suite_window.body if isinstance(node, ast.FunctionDef) and node.name == '_make_menu')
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
    assert entries == [
        'self.dashboard_action', 'Dashboard Settings', '|',
        'self.sidebar_action', 'Sidebar Position', '|',
        'self.fullscreen_action', 'App Theme',
    ], entries
    body = ast.unparse(menu)
    assert "self.fullscreen_action.setShortcut('F11')" in body
    assert 'self.fullscreen_action.triggered.connect(self._toggle_fullscreen)' in body
    assert 'theme_menu.addAction(self.theme_actions[value])' in body

def run():
    assert __version__ == '1.1.6'
    assert json.loads((ROOT/'suite-pythoine.json').read_text(encoding='utf-8'))['version'] == __version__
    assert (ROOT/'README.md').read_text(encoding='utf-8').count('**Current release:** `1.1.6`') == 1
    parent.verify_manifest()
    # Preserve parent locks and Atlas UI test logic, except its historical
    # release-version assertions and prior menu-order check.
    readme = (ROOT/'README.md').read_bytes().replace(b'**Current release:** `1.1.6`', b'**Current release:** `1.1.5`', 1)
    assert parent.hashlib.sha256(readme.replace(b'**Current release:** `1.1.5`', b'**Current release:** `1.1.3`', 1)).hexdigest() == parent.README_BASE_SHA256
    for path, sha in parent.FROZEN.items():
        assert parent.digest(ROOT/path) == sha, path
    images = {p.relative_to(ROOT).as_posix(): parent.digest(p) for p in ROOT.rglob('*')
              if p.is_file() and p.suffix.lower() in ('.png','.jpg','.jpeg','.webp','.svg','.ico')}
    assert len(images) == parent.IMAGE_COUNT
    fingerprint = ''.join(f'{k}={v}\n' for k,v in sorted(images.items())).encode()
    assert parent.hashlib.sha256(fingerprint).hexdigest() == parent.IMAGE_SHA256
    parent.verify_ui()
    verify_view_menu()
    print('PASS: Suite 1.1.6 View menu separator directly before Full Screen; App Theme and actions preserved')
    print('PASS: 1.1.6 identity, manifest and inherited Atlas UI contracts')

if __name__ == '__main__':
    run()

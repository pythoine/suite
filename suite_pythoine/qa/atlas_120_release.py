"""Suite Pythoine 1.2.0 — focused sidebar status typography / accent gate.

Executes the actual status refresh and message dispatch methods with Qt-free
palette/label doubles, including light/dark contrast, escaping and theme refresh.
"""
from __future__ import annotations
import ast
import hashlib
import html
import json
from pathlib import Path
from types import SimpleNamespace

from suite_pythoine import __version__
from suite_pythoine.qa import atlas_115_release as atlas
from suite_pythoine.qa.atlas_116_release import verify_view_menu
from suite_pythoine.qa.atlas_119_release import _dynamic_launch_test

ROOT = Path(__file__).resolve().parents[2]
PKG = ROOT / 'suite_pythoine'
PARENT_APP_SHA = '20073b76dec6bbaafbb839fc099c520ed1b86a2c2ac6ad6facf11bdc27fb8384'
PARENT_GUARD_SHA = '14e6ccea5506393ddfdbc62fa6ec4e23a5a1cfafedd48a93be9dcdbf010b7a8a'
UNMODIFIED_SHA = 'b38f6dc217c53b69b960a0b189340b041d4826c37391169bd4524b5ae9683d54'


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _check_parent_deltas(app: str, guard: str) -> None:
    # Reconstruct 1.1.9 sources by reversing only approved insertions.
    app = app.replace('QAction, QActionGroup, QPalette, QCloseEvent',
                      'QAction, QActionGroup, QCloseEvent', 1)
    current = '''        self.status = QLabel()
        self.status.setObjectName("suiteSidebarStatus")
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.RichText)
        status_font = self.status.font()
        if status_font.pointSizeF() > 8.0:
            status_font.setPointSizeF(max(8.0, status_font.pointSizeF() - 1.0))
            self.status.setFont(status_font)
        self._sidebar_status_message = "Ready."
        layout.addWidget(self.status)
        self._refresh_sidebar_status()
        return frame'''
    original = '''        self.status = QLabel("Ready.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        return frame'''
    assert app.count(current) == 1
    app = app.replace(current, original, 1)
    begin = app.index('    def _refresh_sidebar_status(self) -> None:\n')
    end = app.index('    def _watcher_refresh_requested(self) -> None:\n',begin)
    app = app[:begin] + '''    def _status(self, text: str) -> None:
        self.status.setText(f"Status: {text}")
        self.statusBar().showMessage(text, 8000)

''' + app[end:]
    assert _digest(app.encode()) == PARENT_APP_SHA, 'Unexpected app.py changes'
    guard = guard.replace('            window._refresh_sidebar_status()\n','',1)
    assert _digest(guard.encode()) == PARENT_GUARD_SHA, 'Unexpected theme-guard changes'


def _execute_real_status(tree: ast.Module) -> None:
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'SuiteWindow')
    names = {'_refresh_sidebar_status','_status'}
    methods = [n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name in names]
    assert len(methods) == 2

    class MockPalette:
        class ColorRole:
            Window = 1

    class MockColor:
        def __init__(self, lightness): self._lightness=lightness
        def lightness(self): return self._lightness

    class Palette:
        def __init__(self, lightness): self._lightness=lightness
        def color(self, role):
            assert role == MockPalette.ColorRole.Window
            return MockColor(self._lightness)

    class Label:
        def __init__(self): self.text=''; self.name=''
        def setText(self, text): self.text=text
        def setAccessibleName(self, text): self.name=text

    class StatusBar:
        def __init__(self): self.events=[]
        def showMessage(self, *args): self.events.append(args)

    active = SimpleNamespace(palette=lambda: Palette(30))
    QApplication = SimpleNamespace(instance=lambda: active)
    ns = {'html':html, 'QApplication':QApplication, 'QPalette':MockPalette}
    exec(compile(ast.fix_missing_locations(ast.Module(body=methods, type_ignores=[])), '<actual Suite status methods>', 'exec'), ns)

    class Window:
        _refresh_sidebar_status = ns['_refresh_sidebar_status']
        _status = ns['_status']
        def __init__(self):
            self.status=Label()
            self._sidebar_status_message='Ready.'
            self.bar=StatusBar()
        def statusBar(self): return self.bar

    w=Window()
    message='Launched JSTS Pad & opened <draft>. 🟠'
    w._status(message)
    assert '#D7954E' in w.status.text and '#FFC180' in w.status.text
    assert html.escape(message) in w.status.text and '<draft>' not in w.status.text
    assert w.status.name=='Status: '+message
    assert w.bar.events==[(message,8000)]
    active.palette=lambda: Palette(218)
    w._refresh_sidebar_status()
    assert '#914309' in w.status.text and '#783400' in w.status.text
    assert w.bar.events==[(message,8000)]  # palette change must not re-emit status
    active.palette=lambda: Palette(26)
    w._refresh_sidebar_status()
    assert '#FFC180' in w.status.text and w.status.name=='Status: '+message


def run() -> None:
    assert __version__ == '1.2.0'
    assert json.loads((ROOT/'suite-pythoine.json').read_text())['version']=='1.2.0'
    readme = (ROOT/'README.md').read_bytes()
    assert readme.count(b'**Current release:** `1.2.0`') == 1
    assert _digest(readme.replace(b'`1.2.0`',b'`1.1.3`',1))==atlas.README_BASE_SHA256
    atlas.verify_manifest()
    atlas.verify_ui()
    verify_view_menu()
    for name, sha in atlas.FROZEN.items():
        if name != 'suite_pythoine/ui/shell/theme_guard.py':
            assert atlas.digest(ROOT/name)==sha,name
    images = {p.relative_to(ROOT).as_posix(): atlas.digest(p)
              for p in ROOT.rglob('*') if p.is_file() and p.suffix.lower()
              in ('.png','.jpg','.jpeg','.webp','.svg','.ico')}
    assert len(images) == atlas.IMAGE_COUNT
    fingerprint=''.join(f'{key}={value}\n' for key,value in sorted(images.items())).encode()
    assert _digest(fingerprint)==atlas.IMAGE_SHA256
    excluded = {
        'README.md','suite-pythoine.json','suite_pythoine/__init__.py',
        'suite_pythoine/app.py','suite_pythoine/ui/shell/theme_guard.py',
        'suite_pythoine/qa/static-qa.sh','suite_pythoine/tools/release_check.py',
        'suite_pythoine/docs/RELEASE_NOTES.md','suite_pythoine/SOURCE_MANIFEST.sha256',
        'suite_pythoine/qa/atlas_120_release.py'
    }
    current={p.relative_to(ROOT).as_posix(): atlas.digest(p) for p in ROOT.rglob('*')
             if p.is_file() and p.relative_to(ROOT).as_posix() not in excluded}
    assert _digest('\n'.join(f'{k}={v}' for k,v in sorted(current.items())).encode())==UNMODIFIED_SHA
    app=(PKG/'app.py').read_text()
    guard=(PKG/'ui/shell/theme_guard.py').read_text()
    _check_parent_deltas(app,guard)
    tree=ast.parse(app)
    _dynamic_launch_test(tree)
    assert 'self.status.setTextFormat(Qt.TextFormat.RichText)' in app
    assert 'status_font.setPointSizeF(max(8.0, status_font.pointSizeF() - 1.0))' in app
    assert guard.count('window._refresh_sidebar_status()') == 1
    _execute_real_status(tree)
    print('PASS Suite 1.2.0: 1.1.9 functionality preserved, protected source and 29 images unchanged')
    print('PASS Suite 1.2.0: sidebar typography, orange contrast, escaped status, KDE theme refresh')
    print('NOTE: native Qt/KDE visual acceptance remains pending')

if __name__ == '__main__': run()

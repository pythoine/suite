"""Suite Pythoine 1.1.9 — contextual File Launch / Shift+F5 release gate.

Runs without Qt; dynamically executes the *actual* contextual dispatch function
using small substitutes for page metadata and existing launch callbacks.
Historical version-specific checks remain untouched.
"""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

from suite_pythoine import __version__
from suite_pythoine.qa import atlas_115_release as atlas
from suite_pythoine.qa.atlas_116_release import verify_view_menu

ROOT = Path(__file__).resolve().parents[2]
PKG = ROOT / 'suite_pythoine'
PARENT_APP_SHA = '19d70f49b8d311ffc248d6f32f74a01fd0e5ac00ef189824c5ec4125fe6e9898'
PARENT_TOUR_SHA = 'b7b8680412f360403dc001fc1db4aaade830c4472f00e77e15ea8c9cd2a279e7'
PARENT_NOTES_SHA = '725a7c30aa1868db9691f8d40e2860860bac2d17af7d1a4874ca264d475af18f'
RELEASE_HEADING = '''## Suite Pythoine 1.1.9 — Contextual File Launch and refresh shortcut

- File → Launch… (F5) launches the application shown on an installed App Page or its Version History page using the existing normal/active-runtime launch route. The page identity, not sidebar selection, determines the target.
- On Dashboard and non-application Hub pages, File → Launch… retains its existing application-chooser dialogue. An uninstalled catalogue component reports unavailable rather than launching an unrelated application.
- File → Launch… shortcut changes from F4 to **F5**; Tools → Refresh Applications moves from F5 to **Shift+F5**. Its handler, menu location and discovery behaviour are unchanged.
- Quick Tour and the live shortcut inventory reflect the new binding. Existing launch, dashboard, navigation, catalogue, installation, routing, recovery, layout, theme, and artwork code remain unchanged.
- Based exclusively on the issued 1.1.8 archive. Root README changes only the current-version reference.

'''


def _digest_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _dynamic_launch_test(tree: ast.Module) -> None:
    suite = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'SuiteWindow')
    method = next(n for n in suite.body if isinstance(n, ast.FunctionDef) and n.name == 'launch_from_current_page')

    # Compile the real production function, not a copy of its logic.
    fn_tree = ast.fix_missing_locations(ast.Module(body=[method], type_ignores=[]))
    warnings = []
    QMessageBox = SimpleNamespace(information=lambda *args: warnings.append(args))
    ns = {'QMessageBox': QMessageBox, 'is_hub': lambda e: e.editor_id == 'hub',
          'is_backend_only_component': lambda e: e.editor_id == 'backend',
          'app_dialog_title': lambda title: title}
    exec(compile(fn_tree, str(PKG / 'app.py'), 'exec'), ns)
    action = ns['launch_from_current_page']

    class Page:
        def __init__(self, root=None, component_id=None):
            self.values = {'editor_root': root, 'suite_component_id': component_id}
        def property(self, name):
            return self.values.get(name)

    a = SimpleNamespace(editor_id='alpha', root='/managed/alpha', name='Alpha')
    b = SimpleNamespace(editor_id='bravo', root='/managed/bravo', name='Bravo')
    hub = SimpleNamespace(editor_id='hub', root='/managed/hub', name='Suite')
    backend = SimpleNamespace(editor_id='backend', root='/managed/backend', name='Backend')
    session = SimpleNamespace(
        stack=SimpleNamespace(currentWidget=lambda: None),
        components=[a, b, hub, backend],
        _entry_key=lambda e: str(e.root),
        calls=[],
    )
    session.launch_editor = lambda entry: session.calls.append(('launch', entry.editor_id))
    session.launch_prompt = lambda: session.calls.append(('chooser', None))
    def check(page, expected, *, warning=False):
        session.stack.currentWidget = lambda: page
        session.calls.clear(); warnings.clear()
        action(session)
        assert session.calls == expected, (page, session.calls, expected)
        assert bool(warnings) == warning, (page, warnings)

    check(None, [('chooser', None)])
    check(Page(), [('chooser', None)])  # Dashboard
    check(Page('/managed/alpha', 'alpha'), [('launch', 'alpha')])
    check(Page('/managed/bravo', 'bravo'), [('launch', 'bravo')])
    check(Page('__versions__:/managed/alpha', 'alpha'), [('launch', 'alpha')])
    check(Page('__versions__:/managed/bravo', 'bravo'), [('launch', 'bravo')])
    check(Page('__suite__', 'alpha'), [('chooser', None)])  # stale sidebar selection
    check(Page('__installed_applications__', 'alpha'), [('chooser', None)])
    check(Page('__catalogue__', 'alpha'), [('chooser', None)])
    check(Page('__catalog__:missing', 'missing'), [], warning=True)
    check(Page('/managed/alpha', 'bravo'), [], warning=True)  # inconsistent page data
    check(Page('/managed/hub', 'hub'), [], warning=True)
    check(Page('/managed/backend', 'backend'), [], warning=True)


def run() -> None:
    assert __version__ == '1.1.9'
    assert json.loads((ROOT / 'suite-pythoine.json').read_text(encoding='utf-8'))['version'] == '1.1.9'
    readme = (ROOT / 'README.md').read_bytes()
    assert readme.count(b'**Current release:** `1.1.9`') == 1
    assert _digest_bytes(readme.replace(b'`1.1.9`', b'`1.1.3`', 1)) == atlas.README_BASE_SHA256

    atlas.verify_manifest()
    atlas.verify_ui()
    verify_view_menu()
    for name, sha in atlas.FROZEN.items():
        assert atlas.digest(ROOT / name) == sha, name
    images = {p.relative_to(ROOT).as_posix(): atlas.digest(p)
              for p in ROOT.rglob('*') if p.is_file() and p.suffix.lower() in
              ('.png', '.jpg', '.jpeg', '.webp', '.svg', '.ico')}
    assert len(images) == atlas.IMAGE_COUNT
    fingerprint = ''.join(f'{key}={value}\n' for key, value in sorted(images.items())).encode()
    assert _digest_bytes(fingerprint) == atlas.IMAGE_SHA256

    app = (PKG / 'app.py').read_text(encoding='utf-8')
    assert app.count('self.launch_action.setShortcut("F5")') == 1
    assert app.count('self.launch_action.triggered.connect(self.launch_from_current_page)') == 1
    assert app.count('self.refresh_action.setShortcut("Shift+F5")') == 1
    assert 'self.refresh_action.setShortcut("F5")' not in app
    assert app.count('self.refresh_action.triggered.connect(self.refresh_editors)') == 1
    tree = ast.parse(app)
    _dynamic_launch_test(tree)
    begin = app.index('    def launch_from_current_page(self) -> None:\n')
    end = app.index('    def launch_prompt(self) -> None:\n', begin)
    previous_app = (app[:begin] + app[end:])
    previous_app = previous_app.replace('self.launch_action.setShortcut("F5")',
                                        'self.launch_action.setShortcut("F4")', 1)
    previous_app = previous_app.replace('self.launch_action.triggered.connect(self.launch_from_current_page)',
                                        'self.launch_action.triggered.connect(self.launch_prompt)', 1)
    previous_app = previous_app.replace('self.refresh_action.setShortcut("Shift+F5")',
                                        'self.refresh_action.setShortcut("F5")', 1)
    assert _digest_bytes(previous_app.encode()) == PARENT_APP_SHA, 'Unapproved app.py modifications'

    quick = (PKG / 'ui/dialogs/quick_tour.py').read_text(encoding='utf-8')
    text = quick.replace('F5: Launch · ', '', 1).replace(
        'File → Launch… (F5) opens the application chooser on the Dashboard and launches the displayed application on an installed App Page or Version History page. ', '', 1,
    ).replace('with Shift+F5.', 'with F5.', 1).replace('Shift+F5: Refresh Applications', 'F5: Refresh Applications', 1)
    assert _digest_bytes(text.encode()) == PARENT_TOUR_SHA, 'Unapproved Quick Tour changes'
    assert quick.count('Shift+F5: Refresh Applications') == 1
    assert quick.count('F5: Launch') == 1

    notes = (PKG / 'docs/RELEASE_NOTES.md').read_text(encoding='utf-8')
    assert notes.startswith(RELEASE_HEADING)
    assert _digest_bytes(notes[len(RELEASE_HEADING):].encode()) == PARENT_NOTES_SHA
    print('PASS Suite 1.1.9: source-manifest, 29 artworks, original management engines, README lock')
    print('PASS Suite 1.1.9: Dashboard chooser, contextual App/Version launch, unavailable-app guard')
    print('PASS Suite 1.1.9: F5 contextual Launch, Shift+F5 Refresh remapped, current Quick Tour / menu / shortcuts')
    print('NOTE: Native PyQt6/KDE GUI testing not available in this environment')


if __name__ == '__main__':
    run()

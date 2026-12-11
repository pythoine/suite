"""Suite Pythoine 1.1.3 scoped release gate (no Qt runtime needed).

Historical pre-retirement regression scripts are retained untouched; tests that
require now-retired Developer Mode / AppImage Builder code cannot be run against
this product surface. This gate checks the retained live contracts explicitly.
"""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

from suite_pythoine import __version__

PACKAGE = Path(__file__).resolve().parents[1]
ROOT = PACKAGE.parent
EXCLUDED = {'.git', '.venv', 'venv', 'env', 'ENV', 'build', 'dist', '__pycache__', '.pytest_cache', '.mypy_cache', '.ruff_cache'}
PRESERVED_SHA256 = {
    'suite_pythoine/recovery.py': 'ef6022441d845a8c489f1c798fedb2cca1787e17514bf59ce12a9da2f9cb7c5b',
    'suite_pythoine/prune_policy.py': '91b0c15cbc9f456923aac99aa19bdca08457b7bc9088204d34ba0bd05597e8d2',
    'suite_pythoine/asset_removal.py': 'c09283c8c6171057e0b2cdcda963829fae848784745748c0bd995e17dc107329',
    'suite_pythoine/appimage_wizard.py': '30cc1d93cecd03815d86de742797476e339314f94903b0fb634d7419d8cad0c8',
    'suite_pythoine/installation_state.py': 'f014818e0706dfdefe129f4eda54592c5fe2772dc18be5ebff84d1672f85ea19',
}
# Verified byte-for-byte from 1.0.8: only the build-only condition and five
# irrelevant build checklist skips were removed; the Portable transaction body
# itself retains exactly its original source text and indentation.
PORTABLE_INSTALL_SHA256 = 'e869a9f35eacbf3d61bbc447e59294e000c7f45b066df32f1d02b30ed7c80df0'


def check(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def source(rel: str) -> str:
    return (ROOT / rel).read_text(encoding='utf8')


def method(tree: ast.AST, cls: str, name: str) -> ast.FunctionDef:
    klass = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == cls)
    return next(node for node in klass.body if isinstance(node, ast.FunctionDef) and node.name == name)


def run() -> None:
    check(__version__ == '1.1.3', 'runtime version')
    check(json.loads(source('suite-pythoine.json'))['version'] == '1.1.3', 'manifest version')
    check('**Current release:** `1.1.3`' in source('README.md'), 'root README version')
    check(not (PACKAGE / 'developer').exists(), 'retired Developer Mode code still bundled')
    check(not (PACKAGE / 'appimage_build').exists(), 'retired built-in builder still bundled')
    check(not (PACKAGE / 'packaging').exists(), 'retired per-app packaging reintroduced')

    # Verify exact content and membership, including QA records, without executing
    # historical regression scripts that assert retired functionality is present.
    declared = {}
    for line in source('suite_pythoine/SOURCE_MANIFEST.sha256').splitlines():
        digest, name = line.split('  ', 1)
        check(name not in declared, 'duplicate source manifest entry: ' + name)
        declared[name] = digest
    actual = {}
    for file in ROOT.rglob('*'):
        if file.is_file() and not any(part in EXCLUDED for part in file.relative_to(ROOT).parts):
            name = file.relative_to(ROOT).as_posix()
            if name != 'suite_pythoine/SOURCE_MANIFEST.sha256':
                actual[name] = hashlib.sha256(file.read_bytes()).hexdigest()
    check(set(declared) == set(actual), f'source membership mismatch: missing={set(actual)-set(declared)}, stale={set(declared)-set(actual)}')
    check(declared == actual, 'source SHA-256 mismatch')
    for name, digest in PRESERVED_SHA256.items():
        if name == 'suite_pythoine/appimage_wizard.py':
            # Reverse only the authorised welcome-page display correction before
            # checking the original full-file preservation hash.
            from suite_pythoine.qa.corrections_113_checks import baseline_appimage_wizard
            actual_digest = hashlib.sha256(baseline_appimage_wizard(source(name)).encode()).hexdigest()
        else:
            actual_digest = actual.get(name)
        check(actual_digest == digest, 'preserved management implementation changed: ' + name)

    app = source('suite_pythoine/app.py')
    wizard = source('suite_pythoine/install_wizard.py')
    app_page = source('suite_pythoine/ui/pages/application.py')
    versions = source('suite_pythoine/ui/pages/version_history_page.py')
    preferences = source('suite_pythoine/ui/dialogs/preferences.py')
    entry = source('main.py')
    check('handle_developer_cli' not in entry, 'retired Developer Mode CLI remains')
    check('setShortcut("F12")' in app and 'self.launch_editor(tool)' in app, 'F12 not wired to normal extension launch')
    check('"brunonlinespace"' in app and 'Developer Tool Unavailable' in app, 'F12 availability handling missing')
    check('self.developer_config' not in app and 'self.developer_mode' not in app, 'main window still owns Developer Mode')
    check('self.developer_config' not in preferences and 'self.developer_config' not in app_page, 'obsolete mode gate remains')
    check('"Technical Details…"' in app_page and 'button.setVisible(self.developer_config.enabled)' not in app_page,
          'Technical Details may still be gated')
    check('def _prune_editor(' in app and 'select_prune_records(' in app and 'Developer Mode Required' not in app,
          'Prune gate or reviewed removal logic is incorrect')
    check('build_appimage' not in app and 'build_appimage' not in wizard and 'build_appimage' not in versions,
          'built-in AppImage build entry point remains')
    check('install_portable_with_recovery(' in wizard and 'def install_editor_appimage(' in app,
          'existing Portable/Recovery or direct AppImage installation missing')
    check('"AppImage Runtime", (launch_appimage, open_appimage, uninstall_appimage)' in versions,
          'normal AppImage version controls changed')

    start = wizard.index('            if not self.options.make_active_after_install:\n')
    end = wizard.index('        except (InstallError, UnknownComponentError, OSError, shutil.Error) as exc:\n', start)
    check(hashlib.sha256(wizard[start:end].encode()).hexdigest() == PORTABLE_INSTALL_SHA256,
          'Portable installation, desktop rollback, Recovery and version policy body was rewritten')

    # Exercise the live F12 method without constructing Qt, using only the
    # method already wired into SuiteWindow; no substitute launch algorithm.
    tree = ast.parse(app)
    node = method(tree, 'SuiteWindow', '_launch_developer_tool')
    namespace = {'QMessageBox': SimpleNamespace(information=lambda *args: notices.append(args)),
                 'app_dialog_title': lambda title: title}
    notices = []
    exec(compile(ast.fix_missing_locations(ast.Module(body=[node], type_ignores=[])), '<F12-method>', 'exec'), namespace)
    launch = namespace['_launch_developer_tool']
    launches = []
    tool = SimpleNamespace(editor_id='brunonlinespace', available=True)
    host = SimpleNamespace(components=[tool], launch_editor=lambda e: launches.append(e))
    launch(host)
    check(launches == [tool] and not notices, 'installed extension did not launch normally')
    launch(SimpleNamespace(components=[], launch_editor=lambda e: launches.append(e)))
    check(len(notices) == 1 and launches == [tool], 'missing extension must not invoke a launcher')
    notices.clear()
    launch(SimpleNamespace(components=[SimpleNamespace(editor_id='brunonlinespace', available=False)],
                           launch_editor=lambda e: launches.append(e)))
    check(len(notices) == 1 and launches == [tool], 'unavailable extension must not be launched')

    for module in PACKAGE.rglob('*.py'):
        if '/qa/' in module.as_posix() or '/tools/release_check.py' in module.as_posix():
            continue
        tree = ast.parse(module.read_text(encoding='utf8'), filename=str(module))
        for item in ast.walk(tree):
            if isinstance(item, ast.ImportFrom) and item.module and ('developer' in item.module or 'appimage_build' in item.module):
                raise AssertionError(f'live import of retired code: {module}')
            if isinstance(item, ast.Import) and any('.developer.' in entry.name or '.appimage_build.' in entry.name for entry in item.names):
                raise AssertionError(f'live import of retired code: {module}')
    print('PASS: 1.1.3 source inventory, SHA-256 and version')
    print('PASS: retired mode/builders absent; normal AppImage installation retained')
    print('PASS: Portable/Recovery transaction text byte-identical to 1.0.8')
    print('PASS: shared asset-removal and Prune algorithms byte-identical to 1.0.8')
    print('PASS: F12 installed/missing/unavailable extension dispatch')
    print('PASS: Prune and Technical Details no longer gated')


def main() -> int:
    try:
        run()
        from suite_pythoine.qa.catalogue_110_checks import run as catalogue_checks
        catalogue_checks()
        from suite_pythoine.qa.catalogue_112_checks import run as branding_checks
        branding_checks()
        from suite_pythoine.qa.corrections_113_checks import run as ui_checks
        ui_checks()
    except Exception as exc:
        print(f'FAIL: {type(exc).__name__}: {exc}')
        return 1
    print('PASS: Suite Pythoine 1.1.3 scoped source gate')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

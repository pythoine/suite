"""1.0.2 Developer Intake/Recovery-only and developer ZIP-drop transfer QA.

Qt-free: source-preservation reconstruction, exact source-method AST fidelity,
mode/drop action tests using the transferred real method compiled with Qt stubs.
"""
from __future__ import annotations

import ast
import hashlib
from pathlib import Path
from types import SimpleNamespace

from suite_pythoine.developer.developer_controller import DeveloperModeController
from .developer_operations_102_compat import app_101_source, _live_operation_method

PACKAGE = Path(__file__).resolve().parents[1]
APP_101_SHA256 = 'c0916fe6a7dff55dcff8fd9d12e664281a1479bf86b5548c7617a3b1013737ce'


def run_regressions(errors: list[str]) -> None:
    prefix = '1.0.2 developer operations: '
    def check(value, message):
        if not value:
            errors.append(prefix + message)
    from .developer_ui_103_compat import app_102_source
    app = app_102_source((PACKAGE / 'app.py').read_text(encoding='utf-8'))
    actions = (PACKAGE / 'developer/developer_actions.py').read_text(encoding='utf-8')
    try:
        reconstructed = app_101_source(app)
        check(hashlib.sha256(reconstructed.encode('utf-8')).hexdigest() == APP_101_SHA256,
              'reverse live-source projection differs from exact 1.0.1 app.py')
    except Exception as exc:
        check(False, 'source reconstruction failed: ' + str(exc))
    check('from .developer.developer_actions import DeveloperOperations' in app,
          'SuiteWindow has no developer operations adapter')
    check('return DeveloperOperations._run_developer_intake(self, zip_path)' in app and
          'return DeveloperOperations.retain_developer_source_zip_prompt(self, zip_path)' in app,
          'original Developer Intake/Recovery-only public entry points not delegated')
    check('DeveloperOperations.handle_developer_zip_drop(self, path, modifier_value, forced)' in app and
          'self.route_file(path)' in app and 'if forced == "beespector":' in app,
          'developer ZIP handling changes ordinary/forced file route')
    check('dialog.cleanup_session_vault()' in actions and
          'return self.install_editor_zip(install_zip)' in actions and
          'dialog.load_zip(zip_path.expanduser().resolve(strict=False))' in actions,
          'exact ZIP vault, installer handoff or intake archive preload changed')
    check('retain_developer_source_zip(inspection, self.editors_root)' in actions and
          'self.refresh_editors(automatic=True)' in actions and
          'if response != QMessageBox.StandardButton.Yes:' in actions,
          'Recovery-only confirmation, exact retention or refresh changed')
    check('from .developer_intake import DeveloperIntakeDialog' in actions and
          'from .developer.developer_intake import DeveloperIntakeDialog' not in app,
          'Developer Intake dialog implementation dependency was not extracted')
    for name in ('_run_developer_intake', 'retain_developer_source_zip_prompt'):
        check(_live_operation_method(name).startswith('    def ' + name),
              f'{name} executable body is missing from developer_actions')

    # Execute the *live* dispatch function AST without requiring PyQt6 (not
    # available on some release builders). Use the actual preserved controller.
    tree = ast.parse(actions)
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'DeveloperOperations')
    method = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == 'handle_developer_zip_drop')
    # Runtime uses the actual method body: stripping its staticmethod decorator
    # only allows compile as a standalone test function.
    node = ast.FunctionDef(name=method.name, args=method.args, body=method.body,
                           decorator_list=[], returns=method.returns, type_comment=None)
    class Flags:
        def __init__(self, v): self.value = v
        def __or__(self, other): return Flags(self.value | other.value)
    modifiers = SimpleNamespace(ShiftModifier=Flags(1), ControlModifier=Flags(2),
                                AltModifier=Flags(4), MetaModifier=Flags(8))
    namespace = {'Qt': SimpleNamespace(KeyboardModifier=modifiers), 'Path': Path}
    exec(compile(ast.fix_missing_locations(ast.Module(body=[node], type_ignores=[])),
                 '<production developer actions>', 'exec'), namespace)
    dispatch = namespace['handle_developer_zip_drop']
    for enabled in (False, True):
        for filename in ('Example.zip', 'Example.ZIP', 'Example.txt'):
            for mask in range(16):
                for forced in (None, 'beespector'):
                    calls = []
                    cfg = SimpleNamespace(enabled=enabled)
                    window = SimpleNamespace(developer_mode=DeveloperModeController(cfg),
                        _open_developer_intake_zip=lambda path: calls.append(('intake',path)),
                        retain_developer_source_zip_prompt=lambda path: calls.append(('retain',path)))
                    actual = dispatch(window,Path(filename),mask,forced)
                    intake = window.developer_mode.intake_drop(filename,mask,
                        shift_mask=1,other_modifiers=14,forced_override=bool(forced))
                    retain = window.developer_mode.retain_drop(filename,mask,
                        ctrl_mask=2,other_modifiers=13,forced_override=bool(forced))
                    expected_action = 'intake' if intake else ('retain' if retain else None)
                    check(actual == bool(expected_action) and
                          [c[0] for c in calls] == ([expected_action] if expected_action else []),
                          f'developer drop mismatch for {enabled=} {filename=} {mask=} {forced=}')
    if not any(item.startswith(prefix) for item in errors):
        print('PASS: 1.0.2 developer operations, exact 1.0.1 reconstruction, '
              '192 exhaustive developer ZIP routing cases')

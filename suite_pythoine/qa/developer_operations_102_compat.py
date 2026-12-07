"""Fail-closed 1.0.1 source projection for frozen QA after 1.0.2 extraction.

Extracted developer method bodies come from the *live* developer_actions module.
The small routing block below is the exact pre-transfer 1.0.1 GUI dispatch;
1.0.2 regressions separately enforce the new dispatch semantics.
"""
from __future__ import annotations

import ast
from pathlib import Path

from .developer_mode_101_compat import app_100_source  # historical consumer only

PACKAGE = Path(__file__).resolve().parents[1]
RETAIN_DELEGATE = '    def retain_developer_source_zip_prompt(self, zip_path: Path | None = None) -> bool:\n        return DeveloperOperations.retain_developer_source_zip_prompt(self, zip_path)\n'
INTAKE_DELEGATE = '    def _run_developer_intake(self, zip_path: Path | None = None) -> bool:\n        return DeveloperOperations._run_developer_intake(self, zip_path)\n'
NEW_DROP = '                elif DeveloperOperations.handle_developer_zip_drop(self, path, modifier_value, forced):\n                    pass\n'
OLD_DROP = '                elif self.developer_mode.intake_drop(\n                    path.name, modifier_value,\n                    shift_mask=int(Qt.KeyboardModifier.ShiftModifier.value),\n                    other_modifiers=int((Qt.KeyboardModifier.ControlModifier\n                                         | Qt.KeyboardModifier.AltModifier\n                                         | Qt.KeyboardModifier.MetaModifier).value),\n                    forced_override=bool(forced),\n                ):\n                    self._open_developer_intake_zip(path)\n                elif self.developer_mode.retain_drop(\n                    path.name, modifier_value,\n                    ctrl_mask=int(Qt.KeyboardModifier.ControlModifier.value),\n                    other_modifiers=int((Qt.KeyboardModifier.ShiftModifier\n                                         | Qt.KeyboardModifier.AltModifier\n                                         | Qt.KeyboardModifier.MetaModifier).value),\n                    forced_override=bool(forced),\n                ):\n                    self.retain_developer_source_zip_prompt(path)\n'


def _live_operation_method(name: str) -> str:
    source = (PACKAGE / 'developer/developer_actions.py').read_text(encoding='utf-8')
    tree = ast.parse(source)
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'DeveloperOperations')
    method = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == name)
    lines = source.splitlines(keepends=True)
    first = min((d.lineno for d in method.decorator_list), default=method.lineno)
    return ''.join(lines[first - 1: method.end_lineno])


def app_101_source(source: str) -> str:
    from .theme_x210_compat import app_106_identity_source
    source = app_106_identity_source(source)
    if 'from .appimage_build.appimage_build_controller import AppImageBuildController' in source:
        from .appimage_build_105_compat import app_104_source
        source = app_104_source(source)
    from .appimage_build_104_compat import app_103_source
    if 'from .appimage_build.appimage_build_wizard import ManagedAppImageBuildWizard' in source:
        source = app_103_source(source)
    from .developer_ui_103_compat import app_102_source
    if "from .developer.developer_ui import DeveloperModeUI\n" in source:
        source = app_102_source(source)
    operations = {
        RETAIN_DELEGATE: _live_operation_method('retain_developer_source_zip_prompt'),
        INTAKE_DELEGATE: _live_operation_method('_run_developer_intake'),
        NEW_DROP: OLD_DROP,
        'from .developer.developer_controller import DeveloperModeController\nfrom .developer.developer_actions import DeveloperOperations\n':
            'from .developer.developer_controller import DeveloperModeController\n',
        'from .developer.developer_intake import (\n    DeveloperComponentCatalog,\n    DeveloperIntakeConfig,\n)':
            'from .developer.developer_intake import (\n    DeveloperComponentCatalog,\n    DeveloperIntakeConfig,\n    DeveloperIntakeDialog,\n)',
        'from .developer.developer_controller import DeveloperModeController\n':
            'from .developer.developer_archive import exact_source_version, retain_developer_source_zip\nfrom .developer.developer_controller import DeveloperModeController\n',
    }
    for current, prior in operations.items():
        assert source.count(current) == 1, (current[:85], source.count(current))
        source = source.replace(current, prior, 1)
    return source

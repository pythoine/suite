"""Fail-closed reverse projection for 1.0.5's build coordination transfer.

For historical and release QA only; never used by production imports.
"""
from __future__ import annotations

import ast
import textwrap
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[1]
NEW_IMPORT = 'from .appimage_build.appimage_build_controller import AppImageBuildController'
OLD_IMPORT = 'from .appimage_build.appimage_build_wizard import ManagedAppImageBuildWizard'
RESTORED_INSTALLER_IMPORT = '    find_appimage_build_script,\n'
NAMES = (
    '_reconcile_direct_built_appimage_desktop',
    '_finalize_direct_built_appimage_desktop',
    'build_appimage_from_portable',
)


def live_build_method(name: str) -> str:
    source = (PACKAGE/'appimage_build/appimage_build_controller.py').read_text(encoding='utf-8')
    tree = ast.parse(source)
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'AppImageBuildController')
    method = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == name)
    assert len(method.decorator_list) == 1 and isinstance(method.decorator_list[0], ast.Name)
    assert method.decorator_list[0].id == 'staticmethod'
    lines = source.splitlines(keepends=True)
    # decorators are newly introduced; original method body starts on `def`.
    live = ''.join(lines[method.lineno-1:method.end_lineno])
    # 1.0.6 introduces typing-only host signatures; historic 1.0.5 exact
    # source reconstruction must still use the original unannotated bodies.
    annotated = 'self: "AppImageBuildHost"'
    if annotated in live:
        assert live.count(annotated) == 1
        live = live.replace(annotated, 'self', 1)
    return live


def app_104_source(source: str) -> str:
    from .theme_x210_compat import app_106_identity_source
    source = app_106_identity_source(source)
    assert source.count(NEW_IMPORT) == 1
    assert source.count(OLD_IMPORT) == 0
    source=source.replace(NEW_IMPORT,OLD_IMPORT,1)
    anchor = '    portable_desktop_entry_status,\n'
    assert source.count(anchor) == 1
    source = source.replace(anchor, RESTORED_INSTALLER_IMPORT + anchor, 1)
    start = source.index('    def _reconcile_direct_built_appimage_desktop(\n')
    stop = source.index('    def restore_portable_from_recovery_action(',start)
    delegations = source[start:stop]
    expect = {
        '_reconcile_direct_built_appimage_desktop': 'return AppImageBuildController._reconcile_direct_built_appimage_desktop(self, editor, version, before_command)',
        '_finalize_direct_built_appimage_desktop': 'return AppImageBuildController._finalize_direct_built_appimage_desktop(self, editor, version, runtime, desktop, changed)',
        'build_appimage_from_portable': 'return AppImageBuildController.build_appimage_from_portable(self, editor, version)',
    }
    tree=ast.parse(textwrap.dedent(delegations))
    methods=[node for node in tree.body if isinstance(node,ast.FunctionDef)]
    assert tuple(x.name for x in methods) == NAMES
    assert all(len(n.body)==1 and isinstance(n.body[0],ast.Return) for n in methods)
    assert all(expect[n.name] in delegations for n in methods)
    restored=''.join(live_build_method(name)+'\n' for name in NAMES)
    return source[:start] + restored + source[stop:]

"""Fail-closed source projections for the approved 1.0.3 Developer UI extraction.

Reconstruction is solely for historical QA; production imports the live UI.
"""
from __future__ import annotations

import ast
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[1]


def _method_body(method_name: str) -> str:
    source = (PACKAGE/'developer/developer_ui.py').read_text(encoding='utf-8')
    tree = ast.parse(source)
    cls = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'DeveloperModeUI')
    method = next(node for node in cls.body if isinstance(node, ast.FunctionDef) and node.name == method_name)
    lines = source.splitlines(keepends=True)
    return ''.join(lines[method.body[0].lineno-1:method.end_lineno]) + '\n'


def app_102_source(source: str) -> str:
    if 'from .appimage_build.appimage_build_controller import AppImageBuildController' in source:
        from .appimage_build_105_compat import app_104_source
        source = app_104_source(source)
    replacements = (
        ('        DeveloperModeUI.install_menu_actions(self, tools)\n', _method_body('install_menu_actions').rstrip('\n') + '\n'),
        ('        DeveloperModeUI.install_status_badge(self)\n', _method_body('install_status_badge').rstrip('\n') + '\n'),
        ('        DeveloperModeUI.install_sidebar_badge(self, layout)\n', _method_body('install_sidebar_badge')),
        ('    def _sync_developer_mode_ui(self) -> None:\n        DeveloperModeUI.sync(self)\n\n',
         '    def _sync_developer_mode_ui(self) -> None:\n' + _method_body('sync')),
        ('from .developer.developer_actions import DeveloperOperations\nfrom .developer.developer_ui import DeveloperModeUI\n',
         'from .developer.developer_actions import DeveloperOperations\n'),
    )
    for current, previous in replacements:
        assert source.count(current) == 1, (current[:95], source.count(current))
        source = source.replace(current, previous, 1)
    return source


def install_wizard_102_source(source: str) -> str:
    for widget in ('build_appimage','keep_failed_build_files','install_icon','prefer_installed'):
        current = f'        DeveloperModeUI.set_installer_option_visible(self.{widget}, self.developer_mode)'
        previous = f'        self.{widget}.setVisible(self.developer_mode)'
        assert source.count(current) == 1
        source = source.replace(current, previous, 1)
    current = '            DeveloperModeUI.add_installer_builder_detail(details, inspection, _plain_label)'
    previous = ('            builder = inspection.builder_relative or "No AppImage builder detected"\n'
                '            details.addRow("AppImage builder:", _plain_label(builder, wrap=False))')
    assert source.count(current) == 1
    source = source.replace(current, previous, 1)
    current = 'from .developer.developer_ui import DeveloperModeUI\n'
    assert source.count(current) == 1
    return source.replace(current, '', 1)

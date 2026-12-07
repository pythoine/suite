"""Exact reverse projection of 1.0.4's AppImage Build Wizard relocation.

For historical QA only. Production imports the relocated wizard directly.
"""
from __future__ import annotations

import re

OLD_IMPORT = 'from .appimage_build_wizard import ManagedAppImageBuildWizard'
NEW_IMPORT = 'from .appimage_build.appimage_build_wizard import ManagedAppImageBuildWizard'


def app_103_source(source: str) -> str:
    from .theme_x210_compat import app_106_identity_source
    source = app_106_identity_source(source)
    if 'from .appimage_build.appimage_build_controller import AppImageBuildController' in source:
        from .appimage_build_105_compat import app_104_source
        source = app_104_source(source)
    assert source.count(NEW_IMPORT) == 1
    return source.replace(NEW_IMPORT, OLD_IMPORT, 1)


def wizard_103_source(source: str) -> str:
    assert not re.search(r'(?m)^from \.(?=[a-z_])', source)
    restored, count = re.subn(r'(?m)^from \.\.(?=[a-z_])', 'from .', source)
    assert count == 9, f'unexpected relocated import count: {count}'
    return restored

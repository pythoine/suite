"""Exact x2.7 source reconstruction for retained historical freeze assertions.

Only the authorized x2.8 theme edits are reversed. Current x2.8 regression
independently protects their presence and content.
"""
from __future__ import annotations


def x27_source(relative: str, source: str) -> str:
    if relative in ("suite_pythoine/app.py", "app.py"):
        if 'from .appimage_build.appimage_build_controller import AppImageBuildController' in source:
            from .appimage_build_105_compat import app_104_source
            source = app_104_source(source)
        from .theme_x210_compat import x29_app_source
        source = x29_app_source(source)
        change = "from .ui.shell.theme_guard import AppearanceThemeGuard\n"
        wiring = ('        # Keep the saved explicit theme when the desktop changes appearance.\n'
                  '        self._appearance_theme_guard = AppearanceThemeGuard(self)\n')
        assert source.count(change) == 1 and source.count(wiring) == 1
        return source.replace(change, "").replace(wiring, "")
    if relative.endswith("ui/shell/suite_theme.py"):
        marker = "    # Disabled is a separate neutral palette group."
        assert source.count(marker) == 1
        return source[:source.index(marker)] + "    app.setPalette(palette)\n"
    if relative.endswith("ui/diagnostic_helpers.py"):
        marker = "    # Save the native/theme-disabled roles before the two-argument overload,"
        assert source.count(marker) == 1
        return source[:source.index(marker)] + (
            '    palette.setColor(QPalette.ColorRole.Button, tint)\n'
            '    palette.setColor(QPalette.ColorRole.ButtonText, accent)\n'
            '    button.setPalette(palette)\n'
            '    button.setProperty("suite_destructive", True)\n'
            '    # Text colour only: do not override border/shape, which belongs to the native theme.\n'
            '    button.setStyleSheet("QPushButton { color: #dc6262; }")\n')
    return source

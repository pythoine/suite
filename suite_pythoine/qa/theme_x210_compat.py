"""Reverse only x2.10's approved SuiteWindow close-time Qt filter cleanup."""
from __future__ import annotations

ORIGINAL = """        self._closing = True
        self.watcher.stop()
"""
UPDATED = """        self._closing = True
        self._appearance_theme_guard.shutdown()
        app = QApplication.instance()
        if app is not None:
            try:
                app.removeEventFilter(self)
            except RuntimeError:
                pass
        self.watcher.stop()
"""


# Recover only the identity-link edits approved after 1.0.6 for historical
# exact-source comparisons. Production never calls this projection.
IDENTITY_EDITS = (
    ('GITHUB_URL = "https://github.com/brunonlinespace/suite-pythoine"',
     'GITHUB_URL = "https://github.com/suite-pythoine/suite-pythoine"'),
    ("f\"<a href='{GITHUB_URL}'>{GITHUB_URL}</a><br>\"",
     "\"<a href='https://github.com/suite-pythoine/'>https://github.com/suite-pythoine/</a><br>\""),
    ('"Copyright © 2026 Bruno Machado<br>"\n            "[<a href=\'https://github.com/brunonlinespace/\'>https://github.com/brunonlinespace/</a>]<br>"',
     '"Copyright © 2026 Bruno Machado "\n            "(<a href=\'https://github.com/brunonlinespace/\'>brunonlinespace</a>)<br>"'),
)


def app_106_identity_source(source: str) -> str:
    if 'profile.component_id != "brunonlinespace"' in source:
        from .catalogue_108_compat import app_107_source
        source = app_107_source(source)
    for before, after in IDENTITY_EDITS:
        if after in source:
            assert source.count(after) == 1, (after[:90], source.count(after))
            source = source.replace(after, before, 1)
        else:
            assert source.count(before) == 1, (before[:90], source.count(before))
    return source


def x29_app_source(source: str) -> str:
    source = app_106_identity_source(source)
    if 'from .appimage_build.appimage_build_controller import AppImageBuildController' in source:
        from .appimage_build_105_compat import app_104_source
        source = app_104_source(source)
    from .developer_mode_101_compat import app_100_source
    from .developer_operations_102_compat import app_101_source
    source = app_100_source(app_101_source(source))
    assert source.count(UPDATED) == 1, 'x2.10 close-time cleanup altered or missing'
    return source.replace(UPDATED, ORIGINAL, 1)

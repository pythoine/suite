"""x2.10 shutdown-lifecycle patch; strict x2.9 source-preservation checks."""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path

from .theme_x210_compat import x29_app_source

ROOT = Path(__file__).resolve().parents[2]
PKG = ROOT / "suite_pythoine"
LEDGER = PKG / "docs/WAVE2_X210_THEME_SHUTDOWN.json"


def run_regressions(errors: list[str]) -> None:
    prefix = "x2.10 shutdown lifecycle: "
    def check(ok, message):
        if not ok:
            errors.append(prefix + message)

    ledger = json.loads(LEDGER.read_text(encoding="utf-8"))
    for rel, sha in ledger["unchanged_production_sha256"].items():
        path = ROOT / rel
        if rel == "suite_pythoine/appimage_build_wizard.py":
            path = PKG / "appimage_build/appimage_build_wizard.py"
        if rel == "suite_pythoine/appimage_build_wizard.py" and path.is_file():
            from .appimage_build_104_compat import wizard_103_source
            candidate = wizard_103_source(path.read_text(encoding="utf-8")).encode("utf-8")
        elif rel == "suite_pythoine/install_wizard.py" and path.is_file():
            from .developer_ui_103_compat import install_wizard_102_source
            candidate = install_wizard_102_source(path.read_text(encoding="utf-8")).encode("utf-8")
        elif rel == "suite_pythoine/store/store_bridge.py" and path.is_file():
            from .catalogue_108_compat import store_107_source
            candidate = store_107_source(path.read_text(encoding="utf-8")).encode("utf-8")
        else:
            candidate = path.read_bytes() if path.is_file() else b""
        check(path.is_file() and hashlib.sha256(candidate).hexdigest() == sha,
              "unapproved production modification: " + rel)
    app = (PKG / "app.py").read_text(encoding="utf-8")
    check(hashlib.sha256(x29_app_source(app).encode()).hexdigest() == ledger["old_app_sha256"],
          "SuiteWindow was changed beyond approved close-event cleanup")
    guard = (PKG / "ui/shell/theme_guard.py").read_text(encoding="utf-8")
    check(hashlib.sha256(guard.encode()).hexdigest() != ledger["old_guard_sha256"],
          "theme shutdown guard not patched")
    check(hashlib.sha256((ROOT / "README.md").read_bytes()).hexdigest() == "4b82d6cb027b622ec34c2e0778a83eafbbf86300fb403efdab759fe9ff162377",
          "approved root README changed")
    tree = ast.parse(guard)
    cls = next(node for node in tree.body if isinstance(node, ast.ClassDef)
               and node.name == "AppearanceThemeGuard")
    methods = {node.name for node in cls.body if isinstance(node, ast.FunctionDef)}
    check({"shutdown", "_window", "_restore", "_schedule", "_system_scheme_changed", "eventFilter"} <= methods,
          "guard lifecycle or theme restoration methods missing")
    for piece in (
        'weakref.ref(window)', 'QTimer(self)', 'self._restore_timer.stop()',
        'self._restore_timer.timeout.connect(self._restore)',
        'app.aboutToQuit.connect(self.shutdown)', 'app.removeEventFilter(self)',
        'colorSchemeChanged.disconnect(self._system_scheme_changed)',
        'app.aboutToQuit.disconnect(self.shutdown)',
        'self._window_ref = None', 'if not self._active:',
    ):
        check(piece in guard, "missing MaqaronyPad-derived shutdown contract: " + piece)
    check(app.count('self._appearance_theme_guard.shutdown()') == 1,
          "Suite close path must shut down theme guard exactly once")
    check(app.count('app.removeEventFilter(self)') == 1,
          "Suite main-window filter not detached on close")
    check('self._suite_uninstall_exiting:' in app,
          "uninstall early-return path changed")
    from .theme_x28_regressions import _check_theme_runtime
    try:
        _check_theme_runtime(check)
    except Exception as exc:
        check(False, "theme lifecycle simulation failed: " + repr(exc))
    if not any(line.startswith(prefix) for line in errors):
        print('PASS: x2.10 lifecycle cleanup, MaqaronyPad-derived timer/signal teardown, strict source preservation')

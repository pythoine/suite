"""1.0.4: exact AppImage build wizard relocation and launch-import preservation."""
from __future__ import annotations

import ast
import hashlib
from pathlib import Path

from .appimage_build_104_compat import app_103_source, wizard_103_source

PACKAGE = Path(__file__).resolve().parents[1]
WIZARD_103_SHA256 = "33cec36c89ccd90ff6dff0a1c5d75a4d828a30539e429ab22a662b82a65f7bcb"
APP_103_SHA256 = "7e47640fbc206169cb7d25a6c16eeb1a7e6d0eb7f3040c07e5859f848c6e8dfb"


def run_regressions(errors: list[str]) -> None:
    prefix = "1.0.4 AppImage Builder relocation: "
    def check(ok: bool, message: str) -> None:
        if not ok:
            errors.append(prefix + message)

    prior_path = PACKAGE / "appimage_build_wizard.py"
    moved_path = PACKAGE / "appimage_build/appimage_build_wizard.py"
    init_path = PACKAGE / "appimage_build/__init__.py"
    check(not prior_path.exists(), "former root wizard remains bundled")
    check(moved_path.is_file(), "relocated build wizard missing")
    check(init_path.is_file() and init_path.read_bytes() == b"", "package initializer changed")
    if not moved_path.is_file():
        return
    wizard = moved_path.read_text(encoding="utf-8")
    app = (PACKAGE / "app.py").read_text(encoding="utf-8")
    from .appimage_build_105_compat import app_104_source
    app = app_104_source(app)
    try:
        check(hashlib.sha256(wizard_103_source(wizard).encode()).hexdigest() == WIZARD_103_SHA256,
              "wizard does not reconstruct issued 1.0.3 byte-for-byte")
        check(hashlib.sha256(app_103_source(app).encode()).hexdigest() == APP_103_SHA256,
              "app import does not reconstruct issued 1.0.3 byte-for-byte")
    except (ValueError, AssertionError) as exc:
        check(False, f"unapproved import/source modifications: {exc}")
    tree = ast.parse(wizard)
    classes = {x.name for x in tree.body if isinstance(x, ast.ClassDef)}
    check({"ManagedAppImageBuildWizard", "BuildPlanPage", "BuildProgressPage"}.issubset(classes),
          "build wizard/page ownership changed")
    from_imports = [(n.level,n.module) for n in tree.body if isinstance(n, ast.ImportFrom)]
    check((2,"installer") in from_imports and (2,"installation_state") in from_imports
          and (2,"runtime.runtime_launcher") in from_imports,
          "package-relative runtime imports are not mapped to their original owners")
    app_tree = ast.parse(app)
    expected_import = [n for n in app_tree.body if isinstance(n,ast.ImportFrom)
                       and n.module == "appimage_build.appimage_build_wizard" and n.level == 1]
    check(len(expected_import) == 1 and
          any(a.name == "ManagedAppImageBuildWizard" for a in expected_import[0].names),
          "main window does not import the relocated wizard")
    check('wizard = ManagedAppImageBuildWizard(' in app,
          "existing AppImage build invocation changed")
    check('def build_appimage_from_portable(' in app,
          "build launch orchestration moved prematurely")
    check((PACKAGE/'appimage_wizard.py').is_file()
          and (PACKAGE/'appimage_inspection.py').is_file(),
          "existing AppImage installation subsystem was changed")
    if not any(e.startswith(prefix) for e in errors):
        print("PASS: 1.0.4 exact wizard/app reconstruction, imports and builder boundaries")

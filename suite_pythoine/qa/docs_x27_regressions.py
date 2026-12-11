"""x2.7: one root README for Portable/F1; legacy AppImage packaging retired in 1.0.0."""
from __future__ import annotations

import ast
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
PKG = ROOT / "suite_pythoine"
README_SHA256 = "4b82d6cb027b622ec34c2e0778a83eafbbf86300fb403efdab759fe9ff162377"
APP_X26_SHA256 = "c5dca9e31be57d60974742bc1b388e02a73ea5d26ed49e629391785065f82664"

PRIOR_DOC_METHOD = '    def _documentation_path(self) -> Path | None:\n        candidates = (\n            self.runtime.package_root / "docs" / "README.md",\n            Path(__file__).resolve().parent / "docs" / "README.md",\n        )\n        for candidate in candidates:\n            if candidate.is_file():\n                return candidate.resolve(strict=False)\n        return None\n'
CURRENT_DOC_METHOD = '    def _documentation_path(self) -> Path | None:\n        candidate = self.runtime.package_root.parent / "README.md"\n        if candidate.is_file():\n            return candidate.resolve(strict=False)\n        return None\n'


def run_regressions(errors: list[str]) -> None:
    def check(condition: bool, message: str) -> None:
        if not condition:
            errors.append("x2.7 documentation consolidation: " + message)

    readme = ROOT / "README.md"
    check(readme.is_file(), "root README missing")
    if readme.is_file():
        check(hashlib.sha256(readme.read_bytes()).hexdigest() == README_SHA256,
              "approved root README contents changed")
    check(not (PKG / "docs/README.md").exists(), "retired internal README still present")
    check(not (PKG / "packaging").exists(), "retired per-app packaging tree restored")

    from .theme_x28_compat import x27_source
    app = x27_source("app.py", (PKG / "app.py").read_text(encoding="utf-8"))
    check(app.count(CURRENT_DOC_METHOD) == 1, "documentation locator not exactly as approved")
    if app.count(CURRENT_DOC_METHOD) == 1:
        original = app.replace(CURRENT_DOC_METHOD, PRIOR_DOC_METHOD)
        check(hashlib.sha256(original.encode("utf-8")).hexdigest() == APP_X26_SHA256,
              "app.py contains unrelated changes beyond the Documentation locator")
    check('self.documentation_action.setShortcut("F1")' in app
          and 'self.documentation_action.triggered.connect(self.open_documentation)' in app
          and 'self.launcher.open_path(documentation)' in app,
          "Documentation action/shortcut/launch flow changed")

    # Extract the unmodified method AST; test without importing Qt or altering the GUI.
    try:
        tree = ast.parse(app)
        suite = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "SuiteWindow")
        fn = next(n for n in suite.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                  and n.name == "_documentation_path")
        module = ast.Module(body=[fn], type_ignores=[])
        ast.fix_missing_locations(module)
        env = {"Path": Path}
        exec(compile(module, "<documentation-method>", "exec"), env)
        with TemporaryDirectory(prefix="suite-x27-docs-") as tmp:
            for label in ("portable", "frozen/_internal"):
                base = Path(tmp) / label
                package = base / "suite_pythoine"
                package.mkdir(parents=True)
                target = base / "README.md"
                target.write_bytes(b"approved root content mock")
                docs = package / "docs"
                docs.mkdir()
                (docs / "README.md").write_bytes(b"obsolete content")
                obj = SimpleNamespace(runtime=SimpleNamespace(package_root=package))
                check(env["_documentation_path"](obj) == target.resolve(),
                      label + " lookup does not select the root README")
                target.unlink()
                check(env["_documentation_path"](obj) is None,
                      label + " unexpectedly falls back to the retired README")
    except (AttributeError, NameError, StopIteration, SyntaxError, TypeError, ValueError, OSError) as exc:
        check(False, "Qt-free documentation resolution test failed: " + repr(exc))

    if not any(e.startswith("x2.7 documentation consolidation:") for e in errors):
        print("PASS: x2.7 single root README and F1 source/frozen resolution")

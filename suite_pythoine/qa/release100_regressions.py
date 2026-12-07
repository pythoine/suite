"""1.0.0 release-promotion regression: factory-owned packaging, retained Suite behaviors."""
from __future__ import annotations
from pathlib import Path
import json
import hashlib
from suite_pythoine import __version__

ROOT = Path(__file__).resolve().parents[2]
PKG = ROOT / "suite_pythoine"


def run_regressions(errors: list[str]) -> None:
    def check(value: bool, message: str) -> None:
        if not value:
            errors.append("1.0.0 release promotion: " + message)
    manifest = json.loads((ROOT / "suite-pythoine.json").read_text(encoding="utf-8"))
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    check(__version__ == manifest.get("version") and
          all(part.isdecimal() for part in __version__.split(".")) and
          len(__version__.split(".")) == 3,
          "release identity mismatch")
    check(f"**Current release:** `{__version__}`" in readme,
          "root README version was not promoted")
    check(not (PKG / "packaging").exists(),
          "retired per-application packaging tree reintroduced")
    check((PKG / "appimage_build/appimage_build_wizard.py").is_file(),
          "Suite's independent in-app builder was inadvertently removed")
    check((PKG / "suite_uninstall_worker.py").is_file() and
          (PKG / "suite_self_restore_worker.py").is_file(),
          "post-exit lifecycle workers were inadvertently removed")
    check((PKG / "portable/run-suite-pythoine.sh").is_file(),
          "Portable entry point was inadvertently removed")
    if not any(e.startswith("1.0.0 release promotion:") for e in errors):
        print("PASS: 1.0.0 identity, packaging retirement, preserved in-app/runtime components")

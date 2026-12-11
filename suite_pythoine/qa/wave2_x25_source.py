"""Restore x2.4 source views for pre-x2.5 historical byte comparisons."""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LEDGER = ROOT/'suite_pythoine/docs/WAVE2_X25_TRANSFER.json'

def old_relative(relative: str) -> str:
    moves = json.loads(LEDGER.read_text(encoding='utf-8'))['moves']
    if relative == "suite_pythoine/appimage_build/appimage_build_wizard.py":
        return "suite_pythoine/appimage_build_wizard.py"
    return {value: key for key, value in moves.items()}.get(relative,relative)

def current_path(relative: str) -> Path:
    moves = json.loads(LEDGER.read_text(encoding='utf-8'))['moves']
    if relative == "suite_pythoine/appimage_build_wizard.py":
        return ROOT/"suite_pythoine/appimage_build/appimage_build_wizard.py"
    return ROOT/moves.get(relative,relative)

def source_x24(path: Path) -> str:
    data = json.loads(LEDGER.read_text(encoding='utf-8'))
    relative = path.relative_to(ROOT).as_posix()
    prior = old_relative(relative)
    text = path.read_text(encoding='utf-8')
    if prior == "suite_pythoine/appimage_build_wizard.py":
        from .appimage_build_104_compat import wizard_103_source
        text = wizard_103_source(text)
    if prior == 'suite_pythoine/app.py':
        from .catalogue_108_compat import app_107_source
        text = app_107_source(text)
    if prior in ('suite_pythoine/store_bridge.py', 'suite_pythoine/store/store_bridge.py'):
        from .catalogue_108_compat import store_107_source
        text = store_107_source(text)
    if prior == 'suite_pythoine/app.py':
        from .appimage_build_104_compat import app_103_source
        text = app_103_source(text)
    if prior == 'suite_pythoine/install_wizard.py':
        from .developer_ui_103_compat import install_wizard_102_source
        text = install_wizard_102_source(text)
    if prior == 'suite_pythoine/ui/pages/application.py':
        from .app_page_x29_compat import x28_application_source
        text = x28_application_source(text)
    from .theme_x28_compat import x27_source
    text = x27_source(prior, text)
    # x2.6/x2.7 change release identity outside this historical transfer; compare historical transfer against x2.5.
    # x2.7 changes only the documentation locator; undo it for frozen x2.4 comparisons.
    if prior == 'suite_pythoine/app.py':
        from suite_pythoine.qa.docs_x27_regressions import CURRENT_DOC_METHOD, PRIOR_DOC_METHOD
        assert text.count(CURRENT_DOC_METHOD) == 1, relative
        text = text.replace(CURRENT_DOC_METHOD, PRIOR_DOC_METHOD)
    if prior == 'suite_pythoine/__init__.py':
        text = text.replace('1.0.8', '1.0.0-x2.5')
    for before, after in data['edits'].get(prior, []):
        assert text.count(after) >= 1, (relative,after)
        text = text.replace(after,before)
    return text

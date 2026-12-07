"""1.0.3 Developer UI extraction: exact source restoration and Qt-free semantics."""
from __future__ import annotations

import hashlib
from pathlib import Path
from types import SimpleNamespace

from .developer_ui_103_compat import app_102_source, install_wizard_102_source

PACKAGE = Path(__file__).resolve().parents[1]
APP_102_SHA256 = "225e70a984c5e6513192ffa68a29be3f1764b7b309f39c2008f3329aaeb2d46e"
WIZARD_102_SHA256 = "95a59a54678706a69f6b1762a79e1fe26ad5983fadc36846563c5dea8e66722b"


def run_regressions(errors: list[str]) -> None:
    prefix = '1.0.3 developer UI: '
    def check(ok, description):
        if not ok: errors.append(prefix + description)
    from .appimage_build_104_compat import app_103_source
    source = app_103_source((PACKAGE/'app.py').read_text(encoding='utf-8'))
    wizard = (PACKAGE/'install_wizard.py').read_text(encoding='utf-8')
    try:
        previous = app_102_source(source)
        check(hashlib.sha256(previous.encode()).hexdigest() == APP_102_SHA256,
              'app.py does not reconstruct issued 1.0.2 exactly')
        previous_wizard = install_wizard_102_source(wizard)
        check(hashlib.sha256(previous_wizard.encode()).hexdigest() == WIZARD_102_SHA256,
              'install_wizard.py does not reconstruct issued 1.0.2 exactly')
    except Exception as exc:
        check(False, f'exact source projection failed: {exc}')
    ui = (PACKAGE/'developer/developer_ui.py').read_text(encoding='utf-8')
    check('DeveloperModeUI.install_menu_actions(self, tools)' in source and
          'DeveloperModeUI.install_status_badge(self)' in source and
          'DeveloperModeUI.install_sidebar_badge(self, layout)' in source and
          'DeveloperModeUI.sync(self)' in source,
          'Developer Mode creation or sync bypasses extracted UI')
    check('for control in self.findChildren(QWidget):' in ui and
          'control.setVisible(active)' in ui and
          'action.setVisible(active)' in ui and
          'self.dev_sidebar_badge.setVisible(active)' in ui,
          'existing developer-only cached page/menu/badge visibility contract changed')
    check('DeveloperModeUI.set_installer_option_visible' in wizard and
          'DeveloperModeUI.add_installer_builder_detail' in wizard and
          'widget.setVisible(developer_mode)' in ui,
          'Developer Mode installer presentation escaped UI owner')
    # Execute only the live UI policy as AST via a fake QWidget (headless).
    namespace = {}
    import ast
    tree = ast.parse(ui)
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name=='DeveloperModeUI')
    m = next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='set_installer_option_visible')
    node = ast.FunctionDef(name=m.name,args=m.args,body=m.body,decorator_list=[],returns=m.returns,type_comment=None)
    exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<live UI>','exec'),namespace)
    for enabled in (False,True):
        calls = []
        widget = SimpleNamespace(setVisible=lambda value: calls.append(value))
        namespace['set_installer_option_visible'](widget,enabled)
        check(calls == [enabled], f'installer visibility was not exact for {enabled=}')
    if not any(x.startswith(prefix) for x in errors):
        print('PASS: 1.0.3 exact app/wizard restoration, developer-only UI and installer visibility')

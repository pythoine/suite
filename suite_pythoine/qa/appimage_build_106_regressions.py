"""1.0.6 builder boundary consolidation: exact-code and interface gates."""
from __future__ import annotations

import ast
import hashlib
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[1]
BASE_CONTROLLER_SHA = '99a7a655ec43a1f256d4e1cd20c714e5c32ff478343e4c3c2a577e74bd738453'
BASE_WIZARD_SHA = 'b8287eaf37d6c1eb0fff4f3f88a99a1b8527ec5713ab7183685cbdad6508b9d8'
BASE_VERSION_PAGE_SHA = '0aa11b17817c11c432f3bc5e5a685b4862040a2939e45e30fc4932b0e0d1e26b'
BASE_DEV_CONTROLLER_SHA = 'df14d2acd1f9681869cac244c529aaa11aec8964301295878359b7ce41606db9'
BUILDER_METHODS = (
    '_reconcile_direct_built_appimage_desktop',
    '_finalize_direct_built_appimage_desktop',
    'build_appimage_from_portable',
)
HOST_METHODS = (
    '_installed_dir', '_close_about_dialog', '_register_managed_installation',
    '_reconcile_direct_built_appimage_desktop', '_finalize_direct_built_appimage_desktop',
    '_refresh_desktop_database', '_sync_suite_appimage_sidecars',
    '_sync_component_appimage_sidecars', 'refresh_editors', '_status',
)


def run_regressions(errors: list[str]) -> None:
    prefix = '1.0.6 AppImage Builder interface acceptance: '
    def check(truth: bool, problem: str) -> None:
        if not truth:
            errors.append(prefix + problem)

    controller = (PACKAGE/'appimage_build/appimage_build_controller.py').read_text(encoding='utf-8')
    original = controller
    new_type_import = 'from typing import TYPE_CHECKING\n'
    typing_boundary = 'if TYPE_CHECKING:\n    from .host_contract import AppImageBuildHost\n'
    annotation = 'self: "AppImageBuildHost"'
    check(original.count(new_type_import) == 1, 'controller must use TYPE_CHECKING only')
    check(original.count(typing_boundary) == 1, 'host contract must not load in production')
    check(original.count(annotation) == len(BUILDER_METHODS), 'three static controller methods must be annotated')
    if original.count(new_type_import) != 1 or original.count(typing_boundary) != 1 or original.count(annotation) != 3:
        return
    restored = original.replace(new_type_import, '', 1).replace(typing_boundary+'\n', '', 1)
    restored = restored.replace(annotation, 'self')
    check(hashlib.sha256(restored.encode()).hexdigest() == BASE_CONTROLLER_SHA,
          'controller implementation does not reconstruct issued 1.0.5 byte-for-byte')

    wizard = (PACKAGE/'appimage_build/appimage_build_wizard.py').read_bytes()
    check(hashlib.sha256(wizard).hexdigest() == BASE_WIZARD_SHA,
          'wizard build/commit/rollback implementation changed')
    page = (PACKAGE/'ui/pages/version_history_page.py').read_bytes()
    check(hashlib.sha256(page).hexdigest() == BASE_VERSION_PAGE_SHA,
          'developer-only Version History build action changed')
    dev = (PACKAGE/'developer/developer_controller.py').read_bytes()
    check(hashlib.sha256(dev).hexdigest() == BASE_DEV_CONTROLLER_SHA,
          'Developer Mode state persistence/policy changed')

    ctree = ast.parse(controller)
    ctrl = next(x for x in ctree.body if isinstance(x, ast.ClassDef) and x.name=='AppImageBuildController')
    methods = {x.name:x for x in ctrl.body if isinstance(x,ast.FunctionDef)}
    check(set(BUILDER_METHODS).issubset(methods), 'builder orchestration methods missing')
    check(all(len(methods[name].args.args) >= 1 and
              isinstance(methods[name].args.args[0].annotation,ast.Constant) and
              methods[name].args.args[0].annotation.value == 'AppImageBuildHost'
              for name in BUILDER_METHODS), 'builder host type contract detached')
    check(all(any(isinstance(d,ast.Name) and d.id=='staticmethod' for d in methods[name].decorator_list)
              for name in BUILDER_METHODS), 'original static host-hosted callback identity changed')
    check('if not self.developer_mode.enabled:' in controller, 'Developer Mode permission gate removed')
    check('finished_callback=lambda: None,' in controller, 'original build completion callback changed')
    check('self.refresh_editors(automatic=True)' in controller, 'inventory refresh lost')
    for callback in ('register_callback', 'reconcile_callback', 'finalize_desktop_callback', 'refresh_desktop_callback'):
        check(callback+'=self.' in controller, f'{callback} not supplied by SuiteWindow host')
    app = (PACKAGE/'app.py').read_text(encoding='utf-8')
    check('from .appimage_build.appimage_build_controller import AppImageBuildController' in app,
          'main-window builder controller import changed')
    check(all(f'return AppImageBuildController.{name}(self,' in app for name in BUILDER_METHODS),
          'public main-window entry points no longer thin delegates')

    host_source = (PACKAGE/'appimage_build/host_contract.py').read_text(encoding='utf-8')
    htree = ast.parse(host_source)
    check(not any(isinstance(n,(ast.Import,ast.ImportFrom)) and
                  ((isinstance(n,ast.ImportFrom) and 'PyQt' in str(n.module)) or
                   (isinstance(n,ast.Import) and any('PyQt' in x.name for x in n.names)))
                  for n in ast.walk(htree)), 'typing boundary unexpectedly imports Qt')
    host = next(x for x in htree.body if isinstance(x,ast.ClassDef) and x.name=='AppImageBuildHost')
    host_names = {n.name for n in host.body if isinstance(n,ast.FunctionDef)}
    host_attrs = {n.target.id for n in host.body if isinstance(n,ast.AnnAssign) and isinstance(n.target,ast.Name)}
    check(set(HOST_METHODS).issubset(host_names), 'host method dependencies undocumented')
    check({'developer_mode','runtime','config','launcher','editors_root'}.issubset(host_attrs),
          'host state dependencies undocumented')
    check('build_appimage_from_portable' not in (PACKAGE/'developer/developer_controller.py').read_text(),
          'Developer Mode controller must not take ownership of the builder implementation')
    check((PACKAGE/'appimage_wizard.py').is_file() and (PACKAGE/'appimage_inspection.py').is_file(),
          'AppImage installation subsystem inadvertently moved')
    check(not (PACKAGE/'packaging').exists(), 'retired external packaging incorrectly reintroduced')
    if not any(e.startswith(prefix) for e in errors):
        print('PASS: 1.0.6 exact 1.0.5 builder reconstruction, typed host boundary and cross-module gates')

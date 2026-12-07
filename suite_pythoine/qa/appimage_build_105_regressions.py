"""1.0.5 AppImage build orchestration extraction: exact source and headless policy tests."""
from __future__ import annotations

import ast
import hashlib
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import zipfile

from .appimage_build_105_compat import NAMES, app_104_source, live_build_method

PACKAGE=Path(__file__).resolve().parents[1]
APP_104_SHA256='c61ab9fb8c02e54ecf9f008bb51e4649e77e5bc0bf010437cffc3a7129eee78a'


def run_regressions(errors: list[str]) -> None:
    prefix='1.0.5 AppImage build coordination: '
    def check(ok: bool, label: str) -> None:
        if not ok: errors.append(prefix+label)
    app=(PACKAGE/'app.py').read_text(encoding='utf-8')
    controller=(PACKAGE/'appimage_build/appimage_build_controller.py').read_text(encoding='utf-8')
    try:
        previous=app_104_source(app)
        check(hashlib.sha256(previous.encode('utf-8')).hexdigest()==APP_104_SHA256,
              'app.py does not reconstruct issued 1.0.4 byte-for-byte')
    except Exception as exc:
        check(False, f'fail-closed exact projection: {exc}')
        return
    app_tree=ast.parse(app)
    suite=next(n for n in app_tree.body if isinstance(n,ast.ClassDef) and n.name=='SuiteWindow')
    ctrl_tree=ast.parse(controller)
    ctrl=next(n for n in ctrl_tree.body if isinstance(n,ast.ClassDef) and n.name=='AppImageBuildController')
    window_methods={n.name:n for n in suite.body if isinstance(n,ast.FunctionDef)}
    ctrl_methods={n.name:n for n in ctrl.body if isinstance(n,ast.FunctionDef)}
    check(all(n in window_methods and n in ctrl_methods for n in NAMES), 'missing original window delegate or extracted method')
    check(all(len(window_methods[n].body)==1 and isinstance(window_methods[n].body[0],ast.Return) for n in NAMES),
          'window build entry points no longer simple delegates')
    check(all(len(ctrl_methods[n].decorator_list)==1 and isinstance(ctrl_methods[n].decorator_list[0],ast.Name)
              and ctrl_methods[n].decorator_list[0].id=='staticmethod' for n in NAMES),
          'extracted original method is not static host-hosted method')
    check('from .appimage_build_wizard import ManagedAppImageBuildWizard' in controller,
          'controller does not use relocated wizard')
    check('from .appimage_build.appimage_build_controller import AppImageBuildController' in app and
          'from .appimage_build.appimage_build_wizard import ManagedAppImageBuildWizard' not in app,
          'main window still owns wizard')
    check('self.refresh_editors(automatic=True)' in live_build_method('build_appimage_from_portable'),
          'build completion must refresh inventory')
    check('reconcile_callback=self._reconcile_direct_built_appimage_desktop' in controller and
          'finalize_desktop_callback=self._finalize_direct_built_appimage_desktop' in controller,
          'build desktop callbacks are not attached to public window methods')
    # Compile the actual controller class in isolation, replacing only imports with fakes.
    messages=[]; statuses=[]; refreshed=[]; calls=[]; scripted={}
    class FakeQtMessage:
        @staticmethod
        def information(owner, title, body): messages.append(('info',title,body))
        @staticmethod
        def warning(owner,title,body): messages.append(('warning',title,body))
        @staticmethod
        def critical(owner,title,body): messages.append(('critical',title,body))
    class FakeBuildWizard:
        def __init__(self, owner, editor, version, **kw):
            calls.append(('wizard',owner,editor,version,kw))
            if scripted.get('init_error'): raise ValueError('wizard startup failure')
            self.succeeded=bool(scripted.get('succeeded',False))
            self.rebuild=bool(scripted.get('rebuild',False))
            self.started=bool(scripted.get('started',True))
            self.finished=bool(scripted.get('finished',True))
            self.error_message='simulated error'
        def exec(self): calls.append(('exec',))
    class FakeInstallError(Exception):pass
    ns={
        'sys':SimpleNamespace(platform='linux'), '__version__':'1.0.5',
        'Path':Path, 'QMessageBox':FakeQtMessage, 'InstallError':FakeInstallError,
        'EditorEntry':object, 'EditorVersionInfo':object, 'ManagedAppImageBuildWizard':FakeBuildWizard,
        'find_appimage_build_script':lambda path: scripted.get('builder',Path('/test/builder.sh')),
        'is_hub':lambda editor: bool(editor.is_hub), 'app_dialog_title':lambda label: label,
    }
    # Class only; actual AST bodies/branching and callbacks exercised without PyQt.
    exec(compile(ast.fix_missing_locations(ast.Module(body=[ctrl],type_ignores=[])), '<live 1.0.5 controller>', 'exec'),ns)
    owner=SimpleNamespace(
        developer_mode=SimpleNamespace(enabled=True),
        runtime=SimpleNamespace(running_as_appimage=False),
        editors_root=Path('/test/managed'),config=object(),launcher=object(),
        _installed_dir=lambda:Path('/test/installed'),_close_about_dialog=lambda: calls.append(('close_about',)),
        _register_managed_installation=lambda *a,**kw: None,
        _reconcile_direct_built_appimage_desktop=lambda *a,**kw: (None,None,False),
        _finalize_direct_built_appimage_desktop=lambda *a,**kw: None,
        _refresh_desktop_database=lambda *a,**kw: None,
        refresh_editors=lambda **kw: refreshed.append(kw),_status=lambda v:statuses.append(v),
        _sync_suite_appimage_sidecars=lambda *args:calls.append(('sync_hub',args)),
        _sync_component_appimage_sidecars=lambda *args:calls.append(('sync_component',args)),
    )
    editor=SimpleNamespace(name='Sample',is_hub=False)
    version=SimpleNamespace(version='9.1',validation_issue=None,has_portable=True,
                            portable_root=Path('/test/Portable'),has_appimage=False,managed_record=None)
    build=ns['AppImageBuildController'].build_appimage_from_portable
    def reset():messages.clear();statuses.clear();refreshed.clear();calls.clear();scripted.clear()
    for field,value,expected in (
        ('developer_mode',False,'Developer Mode Required'),
        ('validation_issue','invalid source','Unverified Version'),
        ('platform','windows','AppImage Not Supported'),
        ('hub_self',True,'Running AppImage'),
        ('portable',False,'Portable Source Unavailable'),
        ('builder',None,'AppImage Builder Not Found'),
    ):
        reset()
        owner.developer_mode.enabled=True; version.validation_issue=None; version.has_portable=True
        version.portable_root=Path('/test/Portable'); ns['sys'].platform='linux'; editor.is_hub=False
        if field=='developer_mode': owner.developer_mode.enabled=value
        elif field=='validation_issue': version.validation_issue=value
        elif field=='platform': ns['sys'].platform=value
        elif field=='hub_self':
            editor.is_hub=True;version.version='1.0.5';version.has_appimage=True
            version.managed_record={'x':1};owner.runtime.running_as_appimage=True
        elif field=='portable':version.has_portable=False
        elif field=='builder': scripted['builder']=None
        build(owner,editor,version)
        check(len(messages)==1 and messages[0][1]==expected and not calls and not refreshed,
              f'original preflight failure contract changed: {field}')
        version.version='9.1';version.has_appimage=False;version.managed_record=None
        owner.runtime.running_as_appimage=False
    owner.developer_mode.enabled=True;editor.is_hub=False;version.validation_issue=None
    version.has_portable=True; version.portable_root=Path('/test/Portable');ns['sys'].platform='linux'
    for outcome,expected in [('succeeded','Built managed AppImage'),('rebuild','Rebuilt managed AppImage'),('failed','stopped'),('cancelled',None),('exception',None)]:
        reset()
        if outcome=='succeeded': scripted['succeeded']=True
        elif outcome=='rebuild': scripted.update(succeeded=True,rebuild=True)
        elif outcome=='failed':scripted['succeeded']=False
        elif outcome=='cancelled':scripted.update(started=False,finished=False)
        else: scripted['init_error']=True
        build(owner,editor,version)
        check((len(refreshed)==1 and refreshed==[{'automatic':True}]) == (outcome!='exception'),
              f'refresh after {outcome} changed')
        check(bool(statuses)==(expected is not None) and (expected is None or expected in statuses[0]),
              f'status after {outcome} changed')
        check(bool(messages)==(outcome=='exception') and
              (outcome!='exception' or messages[0][1]=='Build AppImage Failed'),
              f'dialog after {outcome} changed')
        if outcome!='exception':
            wizard=calls[1] if calls and calls[0][0]=='close_about' else None
            check(wizard is not None and wizard[0]=='wizard' and wizard[4]['editors_root'] is owner.editors_root
                  and wizard[4]['reconcile_callback'] is owner._reconcile_direct_built_appimage_desktop
                  and wizard[4]['finalize_desktop_callback'] is owner._finalize_direct_built_appimage_desktop,
                  f'wizard dependency/callback wiring after {outcome} changed')
    reset()
    reconcile=ns['AppImageBuildController']._reconcile_direct_built_appimage_desktop
    check(reconcile(owner,editor,version,('a','b'))==(None,None,False),
          'direct build must not silently retarget desktop')
    finalize=ns['AppImageBuildController']._finalize_direct_built_appimage_desktop
    with tempfile.TemporaryDirectory(prefix='suite-x105-') as tmp:
        desktop=Path(tmp)/'example.desktop';desktop.write_text('[Desktop Entry]\n')
        finalize(owner,editor,version,'appimage',desktop,False)
        check(len([v for v in calls if v[0]=='sync_component'])==1,
              'component sidecar synchronization changed')
        calls.clear()
        editor.is_hub=True
        finalize(owner,editor,version,'appimage',desktop,True)
        check(len([v for v in calls if v[0]=='sync_hub'])==1,
              'Suite sidecar synchronization changed')
        # refresh is a stub that does not append to calls, ensure source independently asserts it.
        calls.clear();finalize(owner,editor,version,None,desktop,True)
        check(not calls, 'no-op desktop runtime must be preserved')
    if not any(e.startswith(prefix) for e in errors):
        print('PASS: 1.0.5 exact 1.0.4 restoration, preflight/launch/completion and desktop callbacks')

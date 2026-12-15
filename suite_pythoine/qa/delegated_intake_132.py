"""Focused protocol, target selection and controller checks.
The controller uses a deterministic fake Qt process/timer in these headless
checks; this is NOT native QProcess, GUI or AppImage qualification.
"""
import ast
from collections import deque
from dataclasses import dataclass
from pathlib import Path
import importlib.util
import sys
import tempfile
import types
import unittest
from unittest.mock import Mock, patch

from suite_pythoine.registry import EditorEntry, EditorVersionInfo
from suite_pythoine.runtime.delegated_intake import (
    active_target, compatible_version, protocol_reply_ok, version_reply_ok, should_delegate_drop,
    PROTOCOL_QUERY, INTAKE_COMMAND)


class Signal:
    def __init__(self): self.callbacks = []
    def connect(self, fn): self.callbacks.append(fn)
    def emit(self, *args):
        for fn in list(self.callbacks): fn(*args)


class FakeProcess:
    class ProcessState:
        NotRunning = 0
        Running = 1
    class ProcessError:
        FailedToStart = 0
    class ExitStatus:
        NormalExit = 0
        CrashExit = 1
    def __init__(self, parent):
        self.finished = Signal(); self.errorOccurred = Signal(); self.running = False
        self.output = b''; self.command = None
    def start(self): self.running = True
    def state(self): return int(self.running)
    def finish(self, code=0, output=b'', status=0):
        self.running = False; self.output = output; self.finished.emit(code, status)
    def kill(self): self.finish(1, status=1)
    def deleteLater(self): pass
    def readAllStandardOutput(self): return self.output


class FakeTimer:
    pending = deque()
    def __init__(self, parent): self.timeout = Signal(); self.active = False
    def setSingleShot(self, flag): pass
    def start(self, ms): self.active = True
    def stop(self): self.active = False
    @classmethod
    def singleShot(cls, delay, fn): cls.pending.append(fn)
    @classmethod
    def drain(cls):
        while cls.pending: cls.pending.popleft()()


class Action:
    def __init__(self): self.checked = False; self.enabled = False; self.toggled = Signal()
    def setChecked(self, value):
        changed = self.checked != value; self.checked = value
        if changed: self.toggled.emit(value)
    def isChecked(self): return self.checked
    def setEnabled(self, value): self.enabled = value
    def setToolTip(self, value): pass


@dataclass
class FakeCommand:
    program: str
    arguments: tuple
    working_directory: Path


def controller_class():
    core = types.ModuleType('PyQt6.QtCore')
    core.QObject = type('QObject', (), {'__init__': lambda self, parent: None})
    core.QProcess = FakeProcess; core.QTimer = FakeTimer
    widgets = types.ModuleType('PyQt6.QtWidgets'); widgets.QMessageBox = Mock()
    launcher = types.ModuleType('suite_pythoine.runtime.runtime_launcher'); launcher.LaunchCommand = FakeCommand
    path = Path(__file__).resolve().parents[1]/'runtime/developer_mode_controller.py'
    spec = importlib.util.spec_from_file_location('suite_pythoine.runtime._controller_test', path)
    module = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, {'PyQt6': types.ModuleType('PyQt6'), 'PyQt6.QtCore':core,
        'PyQt6.QtWidgets':widgets, launcher.__name__:launcher}): spec.loader.exec_module(module)
    return module.DeveloperModeController, widgets.QMessageBox


class DelegatedIntakeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)/'Applications'; self.root.mkdir()
        portable = self.root/'brunonlinespace/0.3.2/Portable'; portable.mkdir(parents=True)
        (portable/'main.py').write_text('# fixture')
        (portable/'suite-pythoine-component.json').write_text('{}')
        image = portable.parent/'AppImage'/'brunonlinespace-0.3.2.AppImage'; image.parent.mkdir()
        image.write_bytes(b'not a real AppImage: selection fixture only'); image.chmod(0o700)
        self.portable = portable; self.image = image
        self.version = EditorVersionInfo('0.3.2', portable_root=portable,
            portable_command=(sys.executable, str(portable/'main.py')), appimage_path=image, installed_command=(str(image),))
        self.entry = EditorEntry('brunonlinespace','brunonlinespace',portable, component_kind='extension',
            publisher_id='brunonlinespace', portable_command=self.version.portable_command,
            installed_command=self.version.installed_command, launch_mode='portable', active_version='0.3.2',
            versions=(self.version,), source_version='0.3.2', installed_version='0.3.2')
        self.first = self.root/'first with spaces.zip'; self.first.write_bytes(b'fixture')
        self.second = self.root/'second.zip'; self.second.write_bytes(b'fixture')
        FakeTimer.pending.clear()

    def target(self): return active_target([self.entry],self.root,platform='linux')

    def controller(self):
        cls, warning = controller_class()
        w = types.SimpleNamespace(components=[self.entry], editors_root=self.root, developer_mode_action=Action(),
            developer_intake_action=Action(), launcher=types.SimpleNamespace(configure_process=lambda p,c:setattr(p,'command',c)),
            _status=Mock(), _watcher_refresh_requested=Mock(), _begin_managed_mutation=Mock(), _end_managed_mutation=Mock())
        c = cls(w); w.developer_mode_action.toggled.connect(c.toggle)
        return c,w,warning

    def negotiate(self,c):
        c.refresh(); self.assertIsNotNone(c.probe)
        self.assertEqual(c.probe.command.arguments[-1], '--version')
        c.probe.finish(output=b'brunonlinespace 0.3.2\n')
        self.assertEqual(c.probe.command.arguments[-1], PROTOCOL_QUERY)
        c.probe.finish(output=b'1\n'); self.assertTrue(c.ready)

    def test_active_runtime_and_no_guessing(self):
        self.assertEqual(self.target().parts,self.version.portable_command)
        self.entry.launch_mode='installed'; self.assertEqual(self.target().parts,self.version.installed_command)
        self.image.unlink(); self.assertIsNone(self.target())
        self.entry.launch_mode='portable'; self.assertIsNotNone(self.target())
        self.entry.active_version='0.3.1'; self.assertIsNone(self.target())
        self.entry.active_version='0.3.2'; self.entry.desktop_issue='broken'; self.assertIsNone(self.target())
        self.entry.desktop_issue=''; self.entry.portable_command=('python3',str(self.portable/'main.py')); self.assertIsNone(self.target())
        self.entry.portable_command=self.version.portable_command
        self.assertIsNone(active_target([self.entry], self.root, platform='win32'))
        self.assertIsNone(active_target([self.entry], self.portable, platform='linux'))
        self.assertIsNone(active_target([], self.root, platform='linux'))

    def test_protocol_and_drop_matrix(self):
        self.assertFalse(compatible_version('0.3.1')); self.assertTrue(compatible_version('0.3.2'))
        self.assertTrue(version_reply_ok('brunonlinespace 0.3.2\n','0.3.2'))
        for output in ('brunonlinespace 0.3.1','Other 0.3.2','brunonlinespace 0.3.3','1'):
            self.assertFalse(version_reply_ok(output,'0.3.2'))
        self.assertTrue(protocol_reply_ok('1\n')); self.assertFalse(protocol_reply_ok('2'))
        for mode in (False,True):
            for shift in (False,True):
                for control in (False,True):
                    for forced in (None,'beespector','qrawlina','youlina'):
                        for suffix in ('.ZIP','.AppImage','.txt'):
                            self.assertEqual(should_delegate_drop('file'+suffix,enabled=mode,shift=shift,control=control,forced=forced),
                                mode and not shift and not control and not forced and suffix=='.ZIP')

    def test_probe_toggle_queue_and_close(self):
        c,w,warn=self.controller(); self.assertFalse(w.developer_mode_action.enabled)
        self.negotiate(c); self.assertTrue(w.developer_mode_action.enabled); self.assertFalse(c.enabled)
        w.developer_mode_action.setChecked(True); self.assertTrue(c.enabled)
        self.assertTrue(c.request(self.first)); proc=c.process
        self.assertEqual(proc.command.arguments[-2:],(INTAKE_COMMAND,str(self.first)))
        self.assertTrue(c.request(self.second)); self.assertIs(c.process,proc); self.assertEqual(len(c.queue),1)
        w._begin_managed_mutation.assert_called_once()
        self.assertFalse(c.shutdown()); warn.warning.assert_called_once()
        proc.finish(); FakeTimer.drain(); self.assertEqual(c.process.command.arguments[-1],str(self.second))
        c.process.finish(); FakeTimer.drain(); self.assertIsNone(c.process); self.assertTrue(c.shutdown())
        self.assertEqual(w._begin_managed_mutation.call_count,2); self.assertEqual(w._end_managed_mutation.call_count,2)

    def test_probe_refusal_timeout_and_runtime_removal(self):
        c,w,warn=self.controller(); c.refresh(); c.probe.finish(output=b'brunonlinespace 0.3.1\n')
        self.assertFalse(c.ready); self.assertIsNone(c.probe)
        c.refresh(retry=True); c.probe_timer.timeout.emit(); self.assertFalse(c.ready); self.assertIsNone(c.probe)
        self.negotiate_after_retry(c)
        w.developer_mode_action.setChecked(True); self.assertTrue(c.enabled)
        (self.portable/'main.py').unlink(); c.refresh(); self.assertFalse(c.enabled); self.assertFalse(w.developer_mode_action.enabled)
        self.assertFalse(c.request(self.first)); self.assertIsNone(c.process); warn.warning.assert_called_once()

    def negotiate_after_retry(self,c):
        c.refresh(retry=True); c.probe.finish(output=b'brunonlinespace 0.3.2\n'); c.probe.finish(output=b'1\n'); self.assertTrue(c.ready)

    def test_failed_launch_never_falls_back(self):
        c,w,warn=self.controller(); self.negotiate(c); self.assertTrue(c.request(self.first)); self.assertTrue(c.request(self.second))
        c.process.errorOccurred.emit(FakeProcess.ProcessError.FailedToStart); FakeTimer.drain()
        self.assertIsNone(c.process); self.assertFalse(c.queue); warn.warning.assert_called_once()
        self.assertTrue(c.request()); self.assertEqual(c.process.command.arguments[-1],INTAKE_COMMAND)
        c.process.finish(); FakeTimer.drain()

    def test_existing_explicit_routes_untouched(self):
        root=Path(__file__).resolve().parents[1]
        tree=ast.parse((root/'app.py').read_text())
        functions={n.name:n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef)}
        self.assertNotIn('developer_mode', ast.unparse(functions['route_file']))
        self.assertNotIn('developer_mode', ast.unparse(functions['run_store_install_wizard']))
        self.assertIn('delegate_mode = self._developer_mode.enabled',ast.unparse(functions['_handle_drop_payloads']))
        self.assertIn('Developer Mode',ast.unparse(functions['_make_menu']))

if __name__=='__main__': unittest.main()

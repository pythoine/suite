"""Asynchronous, optional Linux Developer Intake client owned by SuiteWindow."""
from collections import deque
from pathlib import Path

from PyQt6.QtCore import QObject, QProcess, QTimer
from PyQt6.QtWidgets import QMessageBox

from .runtime_launcher import LaunchCommand
from .delegated_intake import (active_target, version_reply_ok, protocol_reply_ok,
                               PROTOCOL_QUERY, INTAKE_COMMAND)
from ..ui_titles import app_dialog_title


class DeveloperModeController(QObject):
    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.target = None
        self.ready = False
        self.probe = None
        self.process = None
        self.queue = deque()
        self.closed = False
        self.probe_timer = QTimer(self)
        self.probe_timer.setSingleShot(True)
        self.probe_timer.timeout.connect(self._probe_timeout)
        self._sync_actions()

    @property
    def enabled(self):
        return self.ready and self.window.developer_mode_action.isChecked()

    def _sync_actions(self):
        action = self.window.developer_mode_action
        if not self.ready:
            action.setChecked(False)
        action.setEnabled(self.ready)
        self.window.developer_intake_action.setEnabled(self.ready)
        reason = ('Delegate ZIP drops to brunonlinespace Developer Intake.' if self.ready else
                  'Compatible active brunonlinespace runtime unavailable or being checked.')
        action.setToolTip(reason)
        self.window.developer_intake_action.setToolTip(reason)
        self._sync_badges()

    def _sync_badges(self):
        for name in ("dev_status_badge", "dev_sidebar_badge"):
            widget = getattr(self.window, name, None)
            if widget is not None:
                widget.setVisible(self.enabled)

    def refresh(self, *, retry=False):
        if self.closed:
            return
        target = active_target(self.window.components, self.window.editors_root)
        if target == self.target and (self.ready or self.probe is not None or not retry):
            return
        self._cancel_probe()
        self.target = target
        self.ready = False
        if self.queue:
            self.queue.clear()
            self.window._status('Pending Developer Intake requests cancelled: active runtime changed.')
        self._sync_actions()
        if target is not None:
            self._start_probe('--version')

    def _new_process(self, flag, args=()):
        target = self.target
        process = QProcess(self)
        command = LaunchCommand(target.parts[0], (*target.parts[1:], flag, *args), target.cwd)
        self.window.launcher.configure_process(process, command)
        return process

    def _start_probe(self, flag):
        process = self._new_process(flag)
        self.probe = process
        process.finished.connect(lambda code, status: self._probe_finished(process, flag, code, status))
        process.errorOccurred.connect(lambda error: self._probe_error(process, error))
        self.probe_timer.start(10000)
        process.start()

    def _cancel_probe(self):
        self.probe_timer.stop()
        process, self.probe = self.probe, None
        if process is not None:
            if process.state() != QProcess.ProcessState.NotRunning:
                process.finished.connect(lambda *_: process.deleteLater())
                process.kill()
            else:
                process.deleteLater()

    def _probe_timeout(self):
        self._cancel_probe()
        self.ready = False
        self._sync_actions()

    def _probe_error(self, process, error):
        if self.probe is process and error == QProcess.ProcessError.FailedToStart:
            self._cancel_probe()
            self.ready = False
            self._sync_actions()

    def _probe_finished(self, process, flag, code, status):
        if self.probe is not process:
            return
        self.probe = None
        self.probe_timer.stop()
        reply = bytes(process.readAllStandardOutput()).decode('utf-8', errors='replace')
        process.deleteLater()
        if self.closed or active_target(self.window.components, self.window.editors_root) != self.target:
            self.refresh()
            return
        if code != 0 or status != QProcess.ExitStatus.NormalExit:
            self._sync_actions()
            return
        if flag == '--version' and version_reply_ok(reply, self.target.version):
            self._start_probe(PROTOCOL_QUERY)
        elif flag == PROTOCOL_QUERY and protocol_reply_ok(reply):
            self.ready = True
            self._sync_actions()

    def toggle(self, checked):
        if checked and (not self.ready or active_target(self.window.components, self.window.editors_root) != self.target):
            self.refresh(retry=True)
            self.window.developer_mode_action.setChecked(False)
            return
        self._sync_badges()
        self.window._status('Developer Mode enabled.' if checked else 'Developer Mode disabled.')

    def request(self, path=None):
        if not self.ready or active_target(self.window.components, self.window.editors_root) != self.target:
            self.refresh(retry=True)
            self._warn('Compatible Developer Intake is unavailable. No installation was started.')
            return False
        if path is not None:
            try:
                path = Path(path).expanduser().resolve(strict=True)
                if not path.is_file() or path.suffix.casefold() != '.zip':
                    raise ValueError('Choose a source ZIP.')
            except (OSError, ValueError) as exc:
                self._warn(str(exc))
                return False
        self.queue.append(path)
        self._next()
        return True

    def _next(self):
        if self.closed or self.process is not None or not self.queue:
            return
        if not self.ready or active_target(self.window.components, self.window.editors_root) != self.target:
            self.queue.clear()
            self.refresh(retry=True)
            self._warn('Active Developer Intake runtime changed. Pending requests cancelled; no installation was started.')
            return
        path = self.queue.popleft()
        if path is not None and not path.is_file():
            self._warn(f'Source ZIP is no longer available: {path}')
            QTimer.singleShot(0, self._next)
            return
        process = self._new_process(INTAKE_COMMAND, () if path is None else (str(path),))
        self.process = process
        # The external wizard may mutate the managed tree. Defer automatic
        # inventory reconciliation until its Intake owner has finished.
        self.window._begin_managed_mutation()
        process.finished.connect(lambda code, status: self._finished(process, code, status))
        process.errorOccurred.connect(lambda error: self._start_error(process, error))
        process.start()
        self.window._status('Opening brunonlinespace Developer Intake…')

    def _start_error(self, process, error):
        if self.process is process and error == QProcess.ProcessError.FailedToStart:
            self._finished(process, 1, QProcess.ExitStatus.CrashExit)

    def _finished(self, process, code, status):
        if self.process is not process:
            return
        self.process = None
        self.window._end_managed_mutation()
        process.deleteLater()
        if code != 0 or status != QProcess.ExitStatus.NormalExit:
            self.queue.clear()
            self._warn('Developer Intake could not complete normally. Pending requests cancelled; no fallback installation was started.')
        else:
            self.window._status('Developer Intake closed.')
        # Installations performed by the child wizard may have changed inventory.
        # Use the existing inventory refresh, never a new registration path.
        self.window._watcher_refresh_requested()
        QTimer.singleShot(0, self._next)

    def _warn(self, message):
        QMessageBox.warning(self.window, app_dialog_title('Developer Intake'), message)
        self.window._status(message)

    def shutdown(self):
        # Do not kill an Intake dialog (it may own a retained ZIP while Suite's
        # separate installation wizard is running). The user closes it first.
        if self.process is not None:
            self._warn('Close the active Developer Intake dialogue before closing Suite Pythoine.')
            return False
        self.closed = True
        self.queue.clear()
        self._cancel_probe()
        return True

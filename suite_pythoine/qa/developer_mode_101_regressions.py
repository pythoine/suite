"""1.0.1 Developer Mode coordination extraction, preserving the 1.0.0 contract.

Qt-free checks assert exact reconstruction of the previous SuiteWindow source,
the new live delegation and unchanged ZIP-drop policy for every modifier case.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

from suite_pythoine.developer.developer_controller import DeveloperModeController
from suite_pythoine.developer.developer_policy import developer_intake_drop, developer_retain_drop
from .developer_mode_101_compat import app_100_source
from .developer_operations_102_compat import app_101_source

PACKAGE = Path(__file__).resolve().parent.parent
BASELINE_APP_SHA256 = 'c5b5858735e0d2f38d4cdb0820429ad1dd6fea12ac8dc51501fa6b8b75f4fef5'


class FakeDeveloperConfig:
    def __init__(self, enabled: bool = False, save_ok: bool = True) -> None:
        self.enabled = enabled
        self.save_ok = save_ok
        self.calls: list[tuple[bool, bool]] = []

    def set_enabled(self, value: bool, *, save: bool = True) -> bool:
        self.calls.append((value, save))
        self.enabled = value
        return self.save_ok


def run_regressions(errors: list[str]) -> None:
    prefix = '1.0.1 Developer Mode isolation: '

    def check(condition: bool, description: str) -> None:
        if not condition:
            errors.append(prefix + description)

    source = app_101_source((PACKAGE / 'app.py').read_text(encoding='utf-8'))
    controller = (PACKAGE / 'developer/developer_controller.py').read_text(encoding='utf-8')
    try:
        prior = app_100_source(source)
        check(hashlib.sha256(prior.encode('utf-8')).hexdigest() == BASELINE_APP_SHA256,
              'reverse transformation does not reconstruct issued 1.0.0 source')
    except AssertionError as exc:
        check(False, 'new source does not match approved delegation changes: ' + str(exc))
    check('from .developer.developer_controller import DeveloperModeController' in source,
          'main window does not consume the new controller')
    check('self.developer_mode = DeveloperModeController(self.developer_config)' in source,
          'controller is not wired to the existing separate Intake store')
    check('self.developer_mode.set_enabled(checked)' in source and
          'self._sync_developer_mode_ui(); return' in source and
          'self._sync_developer_mode_ui()' in source,
          'F12 preference failure and success UI synchronisation changed')
    check('self.developer_mode.intake_drop(' in source and
          'self.developer_mode.retain_drop(' in source,
          'drop policy is not delegated through the controller')
    check('self.developer_config.enabled' not in source,
          'main window bypasses the central mode state reader')
    check('from PyQt6' not in controller and 'QtWidgets' not in controller,
          'developer controller is coupled to the GUI toolkit')
    check('from .developer_intake import DeveloperIntakeConfig' in controller,
          'controller lost its type-only reference to existing persistent config')

    settings = FakeDeveloperConfig()
    mode = DeveloperModeController(settings)
    check(mode.enabled is False, 'initial state is not read from existing configuration')
    check(mode.set_enabled(True) and mode.enabled and settings.calls == [(True, True)],
          'enable state did not persist exactly once')
    settings.enabled = False  # Preferences changes the shared developer config directly.
    check(mode.enabled is False, 'external Preferences state is incorrectly cached')
    check(mode.set_enabled(True) and mode.set_enabled(False) and
          settings.calls == [(True, True), (True, True), (False, True)] and not mode.enabled,
          'repeated enable/disable ordering or persistence contract changed')
    settings.save_ok = False
    check(mode.set_enabled(True) is False and mode.enabled is True and
          settings.calls[-1] == (True, True),
          'failed persistence does not preserve existing state/UI-sync semantics')
    check(mode.status_message(True) ==
          'Developer Mode enabled (ZIP Intake; Shift+ZIP install; Ctrl+ZIP retain Recovery).' and
          mode.status_message(False) == 'Developer Mode disabled.',
          'existing user-visible F12 messages changed')

    settings.enabled = True
    for enabled in (False, True):
        settings.enabled = enabled
        for filename in ('Test.zip', 'Archive.ZIP', 'Test.txt', 'a.zip.old'):
            for modifiers in range(16):  # Shift=1, Control=2, Alt=4, Meta=8
                for overridden in (False, True):
                    kwargs = dict(shift_mask=1, other_modifiers=14,
                                  forced_override=overridden)
                    check(mode.intake_drop(filename, modifiers, **kwargs) ==
                          developer_intake_drop(enabled, filename, modifiers, **kwargs),
                          'normal/Shift ZIP routing deviates from established policy')
                    kwargs = dict(ctrl_mask=2, other_modifiers=13,
                                  forced_override=overridden)
                    check(mode.retain_drop(filename, modifiers, **kwargs) ==
                          developer_retain_drop(enabled, filename, modifiers, **kwargs),
                          'Ctrl ZIP Recovery routing deviates from established policy')
    if not any(item.startswith(prefix) for item in errors):
        print('PASS: 1.0.1 Developer controller, persistent F12 state, failure/UI sync, '
              '512 exact drop-policy comparisons, source-preservation baseline')

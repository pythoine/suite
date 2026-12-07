"""Recover the exact pre-1.0.1 app.py for frozen historical source audits.

Every transformation is fail-closed and 1.0.1 is independently tested against
its live source. No earlier frozen snapshots are embedded.
"""
from __future__ import annotations

INVERSE = (
    ('        self._status(self.developer_mode.status_message(checked))\n', '        self._status("Developer Mode enabled (ZIP Intake; Shift+ZIP install; Ctrl+ZIP retain Recovery)." if checked else "Developer Mode disabled.")\n', 1),
    ('self.developer_mode.set_enabled(checked)', 'self.developer_config.set_enabled(bool(checked), save=True)', 1),
    ('                elif self.developer_mode.retain_drop(\n                    path.name, modifier_value,\n', '                elif developer_retain_drop(\n                    self.developer_mode.enabled, path.name, modifier_value,\n', 1),
    ('                elif self.developer_mode.intake_drop(\n                    path.name, modifier_value,\n', '                elif developer_intake_drop(\n                    self.developer_mode.enabled, path.name, modifier_value,\n', 1),
    ('self.developer_mode.enabled', 'self.developer_config.enabled', 8),
    ('        self.developer_config = DeveloperIntakeConfig(runtime.developer_intake_config_path)\n        self.developer_mode = DeveloperModeController(self.developer_config)\n', '        self.developer_config = DeveloperIntakeConfig(runtime.developer_intake_config_path)\n', 1),
    ('from .developer.developer_controller import DeveloperModeController\n', 'from .developer.developer_policy import developer_intake_drop, developer_retain_drop\n', 1),
)

def app_100_source(source: str) -> str:
    for current, prior, count in INVERSE:
        assert source.count(current) == count, (current[:100], source.count(current), count)
        source = source.replace(current, prior)
    return source

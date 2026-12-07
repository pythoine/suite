"""Developer Mode state and policy coordination, independent of SuiteWindow.

Developer Intake owns the separate persisted settings; this controller reads them
directly rather than caching a second potentially stale enable flag. UI controls
and developer operations remain at their existing owners for the 1.0.1 boundary.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from .developer_policy import developer_intake_drop, developer_retain_drop

if TYPE_CHECKING:
    from .developer_intake import DeveloperIntakeConfig


class DeveloperModeController:
    def __init__(self, config: DeveloperIntakeConfig) -> None:
        self._config = config

    @property
    def enabled(self) -> bool:
        return self._config.enabled

    def set_enabled(self, checked: bool) -> bool:
        """Persist the requested state through the established Intake store."""
        return self._config.set_enabled(bool(checked), save=True)

    @staticmethod
    def status_message(checked: bool) -> str:
        return (
            "Developer Mode enabled (ZIP Intake; Shift+ZIP install; Ctrl+ZIP retain Recovery)."
            if checked else "Developer Mode disabled."
        )

    def intake_drop(self, name: str, modifiers: int, *, shift_mask: int,
                    other_modifiers: int, forced_override: bool = False) -> bool:
        return developer_intake_drop(
            self.enabled, name, modifiers, shift_mask=shift_mask,
            other_modifiers=other_modifiers, forced_override=forced_override,
        )

    def retain_drop(self, name: str, modifiers: int, *, ctrl_mask: int,
                    other_modifiers: int, forced_override: bool = False) -> bool:
        return developer_retain_drop(
            self.enabled, name, modifiers, ctrl_mask=ctrl_mask,
            other_modifiers=other_modifiers, forced_override=forced_override,
        )

"""Developer-only Qt presentation, separated from the Suite window (1.0.3).

The Qt controls belong to SuiteWindow, but their creation and visibility rules
live here. No Developer Mode state is persisted here; the existing controller
and Developer Intake config remain the sole authority. Installer option widgets
remain owned by their existing wizard pages.
"""
from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import QLabel, QWidget

from ..ui_titles import app_dialog_title


class DeveloperModeUI:
    @staticmethod
    def install_menu_actions(self, tools) -> None:
        self.developer_action = QAction("Developer Mode", self, checkable=True)
        self.developer_action.setShortcut("F12")
        self.developer_action.setToolTip("Normal installation plus optional build controls; normal ZIP drop opens Intake, Shift+ZIP bypasses Intake to install, and Ctrl+ZIP retains Recovery. State persists.")
        self.developer_action.triggered.connect(self._toggle_developer_mode)
        tools.addAction(self.developer_action)
        self.developer_intake_action = QAction("Developer Intake…", self)
        self.developer_intake_action.setShortcut("Ctrl+Alt+Shift+D")
        self.developer_intake_action.setToolTip("Open Developer Intake; in Developer Mode a normal ZIP drop also opens Intake, while Shift+ZIP bypasses it for normal installation.")
        self.developer_intake_action.triggered.connect(lambda _checked=False: self.developer_intake_prompt())
        tools.addAction(self.developer_intake_action)
        self.retain_source_zip_action = QAction("Retain Source ZIP (Recovery Only)…", self)
        self.retain_source_zip_action.setShortcut("Ctrl+Alt+Shift+R")
        self.retain_source_zip_action.setToolTip(
            "Developer Mode only: retain an exact-version, trusted source ZIP in managed Recovery "
            "without installing Portable, building AppImage or changing the active version. "
            "Alternatively hold Ctrl while dropping a source ZIP."
        )
        self.retain_source_zip_action.triggered.connect(lambda _checked=False: self.retain_developer_source_zip_prompt())
        tools.addAction(self.retain_source_zip_action)

    @staticmethod
    def install_status_badge(self) -> None:
        self.dev_status_badge = QLabel("DEV MODE")
        self.dev_status_badge.setStyleSheet("QLabel { font-weight: bold; padding: 2px 7px; border: 1px solid palette(mid); border-radius: 4px; }")
        self.dev_status_badge.setToolTip("Developer Mode adds optional build controls. Drop ZIP normally for Intake, Shift+drop to install normally, or Ctrl+drop to retain Recovery.")
        self.statusBar().addPermanentWidget(self.dev_status_badge)

    @staticmethod
    def install_sidebar_badge(self, layout) -> None:
        self.dev_sidebar_badge = QLabel("DEV MODE ACTIVE")
        self.dev_sidebar_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.dev_sidebar_badge.setStyleSheet("QLabel { font-weight: bold; padding: 4px; border: 1px solid palette(mid); border-radius: 4px; }")
        self.dev_sidebar_badge.setToolTip("Normal ZIP drops open Developer Intake; hold Shift while dropping to bypass Intake and install normally.")
        layout.addWidget(self.dev_sidebar_badge)


    @staticmethod
    def sync(self) -> None:
        active = self.developer_mode.enabled
        if hasattr(self, "developer_action"):
            self.developer_action.blockSignals(True)
            self.developer_action.setChecked(active)
            self.developer_action.blockSignals(False)
        for action_name in ("developer_intake_action", "retain_source_zip_action"):
            if hasattr(self, action_name):
                action = getattr(self, action_name)
                action.setVisible(active)
                action.setEnabled(active)
        if hasattr(self, "dev_sidebar_badge"):
            self.dev_sidebar_badge.setVisible(active)
        if hasattr(self, "dev_status_badge"):
            self.dev_status_badge.setVisible(active)
        # App Pages are cached. Developer-only controls therefore exist in the
        # page once and are shown/hidden in place instead of forcing discovery
        # and wholesale App Page reconstruction on every F12 toggle.
        for control in self.findChildren(QWidget):
            if bool(control.property("suite_developer_only")):
                control.setVisible(active)
        self.setWindowTitle(app_dialog_title("Dashboard") + (" — Developer Mode" if active else ""))


    @staticmethod
    def set_installer_option_visible(widget, developer_mode: bool) -> None:
        widget.setVisible(developer_mode)

    @staticmethod
    def add_installer_builder_detail(details, inspection, plain_label) -> None:
        builder = inspection.builder_relative or "No AppImage builder detected"
        details.addRow("AppImage builder:", plain_label(builder, wrap=False))

"""Developer-only commands owned outside the SuiteWindow implementation.

These stateless operations deliberately accept the existing SuiteWindow as their
receiver during the 1.0.2 preservation transfer. GUI ownership, dialog arguments,
transaction order and installer handoff remain unchanged; controller/interface
separation is reserved for later approved work.
"""
from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFileDialog, QMessageBox

from ..install_inspection import inspect_editor_zip
from ..installer import InstallError
from ..storage_layout import recovery_root
from ..ui_titles import app_dialog_title
from .developer_archive import exact_source_version, retain_developer_source_zip
from .developer_intake import DeveloperIntakeDialog


class DeveloperOperations:
    def retain_developer_source_zip_prompt(self, zip_path: Path | None = None) -> bool:
        """Menu or Ctrl+ZIP drop into Recovery only, without installing a runtime."""
        if not self.developer_mode.enabled:
            return False
        if zip_path is None:
            selected, _ = QFileDialog.getOpenFileName(
                self, app_dialog_title("Retain Source ZIP — Recovery Only"),
                str(Path.home()), "Source ZIP archives (*.zip)",
            )
            if not selected:
                return False
            zip_path = Path(selected)
        try:
            inspection = inspect_editor_zip(
                zip_path, python_executable=self.launcher.python_executable(),
            )
            version = exact_source_version(inspection)
            destination = recovery_root(self.editors_root, inspection.name, version)
        except (InstallError, OSError, ValueError) as exc:
            QMessageBox.critical(self, app_dialog_title("Cannot Retain Source ZIP"), str(exc))
            return False
        response = QMessageBox.question(
            self, app_dialog_title("Retain Source ZIP — Recovery Only"),
            f"Application: {inspection.name} ({inspection.editor_id})\n"
            f"Exact version: {version}\n"
            f"Source ZIP: {inspection.zip_path}\n"
            f"SHA-256: {inspection.archive_sha256}\n\n"
            f"Managed destination:\n{destination}\n\n"
            "Only the validated original ZIP and its Recovery metadata will be retained. "
            "No Portable will be extracted, no AppImage built, no desktop integration "
            "changed, and no version made active. Existing Recovery is never overwritten.\n\n"
            "Retain this source ZIP?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        if response != QMessageBox.StandardButton.Yes:
            return False
        try:
            result = retain_developer_source_zip(inspection, self.editors_root)
        except (InstallError, OSError, ValueError) as exc:
            QMessageBox.critical(self, app_dialog_title("Cannot Retain Source ZIP"), str(exc))
            return False
        self.refresh_editors(automatic=True)
        outcome = "Already retained" if result.already_retained else "Retained"
        self._status(f"{outcome}: {inspection.name} {version} source ZIP (Recovery only).")
        QMessageBox.information(
            self, app_dialog_title("Source ZIP Retained"),
            f"{outcome} in managed Recovery:\n{result.archive}\n\n"
            "The source ZIP was not installed or extracted. Restore Portable… "
            "remains available from the exact-version App Page.",
        )
        return True

    def _run_developer_intake(self, zip_path: Path | None = None) -> bool:
        """Open Developer Intake itself, optionally preloading a Developer Mode ZIP drop."""
        if not self.developer_mode.enabled:
            return False
        if zip_path is not None and zip_path.suffix.casefold() != '.zip':
            return False
        self._close_about_dialog()
        dialog = DeveloperIntakeDialog(
            self, self.developer_config, self.developer_catalog,
            open_path_callback=self.launcher.open_path,
        )
        if zip_path is not None and not dialog.load_zip(zip_path.expanduser().resolve(strict=False)):
            return False
        dialog.exec()
        install_zip = dialog.install_requested_zip
        try:
            if install_zip is not None:
                return self.install_editor_zip(install_zip)
            return True
        finally:
            # Keep the private exact archive alive through the synchronous guided
            # installer handoff, then remove it on success, failure or cancel.
            dialog.cleanup_session_vault()

    @staticmethod
    def handle_developer_zip_drop(window, path: Path, modifier_value: int, forced: str | None) -> bool:
        """Consume only developer-specific ZIP drops; otherwise let ordinary routing run."""
        if window.developer_mode.intake_drop(
            path.name, modifier_value,
            shift_mask=int(Qt.KeyboardModifier.ShiftModifier.value),
            other_modifiers=int((Qt.KeyboardModifier.ControlModifier
                                 | Qt.KeyboardModifier.AltModifier
                                 | Qt.KeyboardModifier.MetaModifier).value),
            forced_override=bool(forced),
        ):
            window._open_developer_intake_zip(path)
            return True
        if window.developer_mode.retain_drop(
            path.name, modifier_value,
            ctrl_mask=int(Qt.KeyboardModifier.ControlModifier.value),
            other_modifiers=int((Qt.KeyboardModifier.ShiftModifier
                                 | Qt.KeyboardModifier.AltModifier
                                 | Qt.KeyboardModifier.MetaModifier).value),
            forced_override=bool(forced),
        ):
            window.retain_developer_source_zip_prompt(path)
            return True
        return False

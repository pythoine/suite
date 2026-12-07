from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING

from PyQt6.QtWidgets import QMessageBox

from .. import __version__
from ..catalogue.component_policy import is_hub
from ..installer import InstallError, find_appimage_build_script
from ..registry import EditorEntry, EditorVersionInfo
from ..ui_titles import app_dialog_title
from .appimage_build_wizard import ManagedAppImageBuildWizard

if TYPE_CHECKING:
    from .host_contract import AppImageBuildHost


class AppImageBuildController:
    """Build orchestration using the established SuiteWindow host contract.

    Static entry points deliberately take the existing window as `self`: this
    preserves the issued 1.0.4 methods and their Qt callback identities exactly.
    The window retains public delegating methods for every existing caller.
    """

    @staticmethod
    def _reconcile_direct_built_appimage_desktop(
        self: "AppImageBuildHost", editor: EditorEntry, version: EditorVersionInfo, before_command: tuple[str, ...] | None
    ) -> tuple[str | None, Path | None, bool]:
        """Developer builds do not create or silently retarget desktop launchers."""
        return None, None, False

    @staticmethod
    def _finalize_direct_built_appimage_desktop(
        self: "AppImageBuildHost", editor: EditorEntry, version: EditorVersionInfo, runtime: str | None,
        desktop: Path | None, changed: bool
    ) -> None:
        """Mirror committed direct-build desktop ownership into sidecars/database."""
        if runtime is None or desktop is None or not desktop.is_file():
            return
        if is_hub(editor):
            self._sync_suite_appimage_sidecars(editor, version, desktop, runtime)
        else:
            self._sync_component_appimage_sidecars(editor, version, desktop, runtime)
        if changed:
            self._refresh_desktop_database(desktop.parent)

    @staticmethod
    def build_appimage_from_portable(self: "AppImageBuildHost", editor: EditorEntry, version: EditorVersionInfo) -> None:
        """Build/rebuild one exact managed AppImage from its managed Portable."""
        if not self.developer_mode.enabled:
            QMessageBox.information(self, app_dialog_title('Developer Mode Required'),
                                    'AppImage Build/Rebuild is available only in Developer Mode (F12).')
            return
        if version.validation_issue:
            QMessageBox.warning(self, app_dialog_title('Unverified Version'), version.validation_issue)
            return
        if not sys.platform.startswith("linux"):
            QMessageBox.information(self, app_dialog_title("AppImage Not Supported"), "Managed AppImage building is available only on Linux.")
            return
        if is_hub(editor) and version.version == __version__ and self.runtime.running_as_appimage and version.has_appimage and version.managed_record:
            QMessageBox.information(
                self, app_dialog_title("Running AppImage"),
                "The currently running Suite Pythoine AppImage cannot rebuild itself. Launch the Portable runtime or another Suite version first."
            )
            return
        if not version.has_portable or version.portable_root is None:
            QMessageBox.information(self, app_dialog_title("Portable Source Unavailable"), f"{editor.name} {version.version} has no buildable Portable source.")
            return
        builder = find_appimage_build_script(version.portable_root)
        if builder is None:
            QMessageBox.information(
                self, app_dialog_title("AppImage Builder Not Found"),
                f"No supported AppImage builder was found inside {editor.name} {version.version} Portable."
            )
            return

        self._close_about_dialog()
        try:
            wizard = ManagedAppImageBuildWizard(
                self, editor, version,
                editors_root=self.editors_root,
                installed_dir=self._installed_dir(),
                config=self.config,
                launcher=self.launcher,
                register_callback=self._register_managed_installation,
                reconcile_callback=self._reconcile_direct_built_appimage_desktop,
                finalize_desktop_callback=self._finalize_direct_built_appimage_desktop,
                refresh_desktop_callback=self._refresh_desktop_database,
                finished_callback=lambda: None,
            )
        except (InstallError, OSError, ValueError) as exc:
            QMessageBox.critical(self, app_dialog_title("Build AppImage Failed"), str(exc))
            return
        wizard.exec()
        self.refresh_editors(automatic=True)
        if wizard.succeeded:
            verb = "Rebuilt" if wizard.rebuild else "Built"
            self._status(f"{verb} managed AppImage for {editor.name} {version.version} from its exact Portable source.")
        elif wizard.started and wizard.finished:
            self._status(f"AppImage build for {editor.name} {version.version} stopped: {wizard.error_message}")


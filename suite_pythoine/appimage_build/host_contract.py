"""Typing-only boundary for the extracted in-Suite AppImage build controller.

The existing main window supplies these dependencies; the controller's original
preflight, launch, completion and desktop callback implementations are preserved.
This Protocol has no runtime enforcement or dependency on the external Factory.
"""
from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from ..registry import EditorEntry, EditorVersionInfo


class DeveloperModeGate(Protocol):
    @property
    def enabled(self) -> bool: ...


class RunningRuntime(Protocol):
    running_as_appimage: bool


class AppImageBuildHost(Protocol):
    """Subset of the established SuiteWindow contract used by the builder."""

    developer_mode: DeveloperModeGate
    runtime: RunningRuntime
    editors_root: Path
    config: object
    launcher: object

    def _installed_dir(self) -> Path: ...
    def _close_about_dialog(self) -> None: ...
    def _register_managed_installation(self, *args: object, **kwargs: object) -> object: ...
    def _reconcile_direct_built_appimage_desktop(
        self, editor: EditorEntry, version: EditorVersionInfo,
        before_command: tuple[str, ...] | None,
    ) -> tuple[str | None, Path | None, bool]: ...
    def _finalize_direct_built_appimage_desktop(
        self, editor: EditorEntry, version: EditorVersionInfo,
        runtime: str | None, desktop: Path | None, changed: bool,
    ) -> None: ...
    def _refresh_desktop_database(self, folder: Path | None = None) -> None: ...
    def _sync_suite_appimage_sidecars(
        self, editor: EditorEntry, version: EditorVersionInfo,
        desktop: Path, runtime: str,
    ) -> None: ...
    def _sync_component_appimage_sidecars(
        self, editor: EditorEntry, version: EditorVersionInfo,
        desktop: Path, runtime: str,
    ) -> None: ...
    def refresh_editors(self, automatic: bool = False) -> None: ...
    def _status(self, message: str) -> None: ...

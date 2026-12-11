"""Preserve Suite's selected appearance when Qt/KDE updates its native theme.

Separate from SuiteWindow's navigation event filter and preference commands.
"""
from __future__ import annotations

import weakref

from PyQt6.QtCore import QEvent, QObject, QTimer
from PyQt6.QtWidgets import QApplication, QPushButton

from .suite_theme import apply_theme, normalize_theme, theme_palette_matches
from ..diagnostic_helpers import _style_destructive_button


class AppearanceThemeGuard(QObject):
    """Preserve Suite's appearance and detach Qt hooks before SIP teardown."""

    def __init__(self, window) -> None:
        super().__init__(window)
        self._window_ref = weakref.ref(window)
        self._queued = False
        self._applying = False
        self._force = False
        self._active = True
        self._scheme_signal_connected = False
        self._restore_timer = QTimer(self)
        self._restore_timer.setSingleShot(True)
        self._restore_timer.setInterval(0)
        self._restore_timer.timeout.connect(self._restore)

        app = QApplication.instance()
        if app is None:
            self._active = False
            return
        app.installEventFilter(self)
        app.aboutToQuit.connect(self.shutdown)
        hints = app.styleHints()
        if hasattr(hints, "colorSchemeChanged"):
            hints.colorSchemeChanged.connect(self._system_scheme_changed)
            self._scheme_signal_connected = True

    def _window(self):
        return self._window_ref() if self._window_ref is not None else None

    def _system_scheme_changed(self, *_args) -> None:
        if self._active:
            self._schedule(force=True)

    def eventFilter(self, watched, event) -> bool:
        if not self._active:
            return False
        window = self._window()
        app = QApplication.instance()
        if window is None or app is None:
            return False
        if (watched is window or watched is app) and event.type() in (
            QEvent.Type.PaletteChange, QEvent.Type.ApplicationPaletteChange,
            QEvent.Type.StyleChange,
        ):
            self._schedule()
        return False  # Always let Qt and SuiteWindow process the original event.

    def _schedule(self, force: bool = False) -> None:
        if not self._active or self._applying:
            return
        window = self._window()
        app = QApplication.instance()
        if window is None or app is None or window._closing:
            return
        selected = normalize_theme(window.config.get("app_theme", "system"))
        if not force and theme_palette_matches(app, selected):
            return
        self._force |= force
        if not self._queued:
            self._queued = True
            self._restore_timer.start()

    def _restore(self) -> None:
        if not self._active:
            return
        self._queued = False
        force = self._force
        self._force = False
        if self._applying:
            return
        window = self._window()
        app = QApplication.instance()
        if window is None or app is None or window._closing:
            return
        selected = normalize_theme(window.config.get("app_theme", "system"))
        if not force and theme_palette_matches(app, selected):
            return
        self._applying = True
        try:
            if selected != "system":
                apply_theme(app, selected)
            # Repaint existing surfaces; do not rewrite preferences, status,
            # selected actions, window structure or managed app inventory.
            window.dashboard.refresh_theme()
            window._refresh_sidebar_status()
            for widget in (window.dev_status_badge, window.dev_sidebar_badge):
                style = widget.style()
                style.unpolish(widget)
                style.polish(widget)
                widget.update()
            if window._sidebar_launcher is not None:
                window._sidebar_launcher.refresh_theme()
            for button in window.findChildren(QPushButton):
                if bool(button.property("suite_destructive")):
                    _style_destructive_button(button)
        finally:
            self._applying = False

    def shutdown(self) -> None:
        """Detach application-wide callbacks before Qt destroys their wrappers."""
        if not self._active:
            return
        self._active = False
        self._queued = False
        self._force = False
        self._restore_timer.stop()

        app = QApplication.instance()
        if app is not None:
            try:
                app.removeEventFilter(self)
            except RuntimeError:
                pass
            if self._scheme_signal_connected:
                try:
                    app.styleHints().colorSchemeChanged.disconnect(self._system_scheme_changed)
                except (AttributeError, RuntimeError, TypeError):
                    pass
            try:
                app.aboutToQuit.disconnect(self.shutdown)
            except (RuntimeError, TypeError):
                pass
        self._scheme_signal_connected = False
        self._window_ref = None

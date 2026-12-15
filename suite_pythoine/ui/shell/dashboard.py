from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QRect, QRectF, QSize, Qt, QUrl, pyqtSignal
from PyQt6.QtGui import QColor, QIcon, QPainter, QPalette, QPen
from PyQt6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLayout,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QScroller,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ...catalogue.component_policy import can_create_document, can_open_document, component_kind
from ...catalogue.component_catalog import profile_for_id
from .dashboard_model import filter_and_sort_editors
from .organisation_model import ALPHABETICAL, COMPONENT_TYPE, normalize_organisation_mode, organise_applications
from ...perf_trace import trace_counter, trace_span
from ...registry import EditorEntry


class FlowLayout(QLayout):
    """Small wrapping layout derived from the mature Python Lair dashboard."""

    def __init__(self, parent=None, margin: int = 0, spacing: int = 12) -> None:
        super().__init__(parent)
        if parent is not None:
            self.setContentsMargins(margin, margin, margin, margin)
        self.setSpacing(spacing)
        self._items = []

    def addItem(self, item) -> None:
        self._items.append(item)

    def count(self) -> int:
        return len(self._items)

    def itemAt(self, index: int):
        return self._items[index] if 0 <= index < len(self._items) else None

    def takeAt(self, index: int):
        return self._items.pop(index) if 0 <= index < len(self._items) else None

    def expandingDirections(self):
        return Qt.Orientation(0)

    def hasHeightForWidth(self) -> bool:
        return True

    def heightForWidth(self, width: int) -> int:
        return self._do_layout(QRect(0, 0, width, 0), True)

    def setGeometry(self, rect: QRect) -> None:
        super().setGeometry(rect)
        self._do_layout(rect, False)

    def sizeHint(self) -> QSize:
        return self.minimumSize()

    def minimumSize(self) -> QSize:
        size = QSize()
        for item in self._items:
            size = size.expandedTo(item.minimumSize())
        margins = self.contentsMargins()
        size += QSize(margins.left() + margins.right(), margins.top() + margins.bottom())
        return size

    def _do_layout(self, rect: QRect, test_only: bool) -> int:
        x = rect.x()
        y = rect.y()
        line_height = 0
        spacing = self.spacing()
        for item in self._items:
            hint = item.sizeHint()
            next_x = x + hint.width() + spacing
            if next_x - spacing > rect.right() and x > rect.x():
                x = rect.x()
                y += line_height + spacing
                next_x = x + hint.width() + spacing
                line_height = 0
            if not test_only:
                item.setGeometry(QRect(x, y, hint.width(), hint.height()))
            x = next_x
            line_height = max(line_height, hint.height())
        return y + line_height - rect.y()


class FlowContainer(QWidget):
    """Height-for-width wrapper so grouped grid sections resize cleanly."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.flow = FlowLayout(self, spacing=12)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

    def hasHeightForWidth(self) -> bool:
        return True

    def heightForWidth(self, width: int) -> int:
        return max(1, self.flow.heightForWidth(max(1, width)))

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.setMinimumHeight(self.heightForWidth(event.size().width()))


def _mix_colors(first: QColor, second: QColor, factor: float) -> QColor:
    """Blend native palette roles; no hard-coded widget theme or QSS propagation."""
    factor = max(0.0, min(1.0, factor))
    return QColor(
        round(first.red() * (1.0 - factor) + second.red() * factor),
        round(first.green() * (1.0 - factor) + second.green() * factor),
        round(first.blue() * (1.0 - factor) + second.blue() * factor),
    )


class PalettePanel(QFrame):
    """Atlas surface, painted from the live Qt palette without child stylesheets.

    Surfaces are intentionally visual-only: the children remain native widgets,
    and existing buttons, drag/drop and document actions own their behaviour.
    """

    def __init__(self, parent=None, *, variant: str = "card") -> None:
        super().__init__(parent)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.atlas_variant = variant
        self._atlas_hover = False

    def set_atlas_variant(self, variant: str) -> None:
        self.atlas_variant = variant
        self.update()

    def enterEvent(self, event) -> None:
        if self.atlas_variant == "card":
            self._atlas_hover = True
            self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        if self._atlas_hover:
            self._atlas_hover = False
            self.update()
        super().leaveEvent(event)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        palette = self.palette()
        window = palette.color(QPalette.ColorRole.Window)
        base = palette.color(QPalette.ColorRole.Base)
        button = palette.color(QPalette.ColorRole.Button)
        line = palette.color(QPalette.ColorRole.Mid)
        accent = palette.color(QPalette.ColorRole.Highlight)
        variant = self.atlas_variant
        dark = window.lightnessF() < 0.46
        if variant == "hero":
            background = _mix_colors(window, base, 0.66 if dark else 0.81)
            background = _mix_colors(background, accent, 0.065 if dark else 0.035)
            border = _mix_colors(line, accent, 0.30 if dark else 0.19)
        elif variant == "sidebar":
            background = _mix_colors(window, base, 0.12 if dark else 0.18)
            border = _mix_colors(window, line, 0.35)
        elif variant == "metric":
            background = _mix_colors(window, base, 0.48 if dark else 0.76)
            border = _mix_colors(window, line, 0.50)
        elif variant == "drop":
            background = _mix_colors(button, base, 0.49)
            border = _mix_colors(line, accent, 0.29)
        else:
            background = _mix_colors(button, base, 0.50 if dark else 0.67)
            border = _mix_colors(line, accent, 0.40) if self._atlas_hover else _mix_colors(window, line, 0.45)
            if self.hasFocus():
                border = accent
        p.setBrush(background)
        if variant == "sidebar":
            p.setPen(QPen(border, 1.0))
            p.drawRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5))
        else:
            p.setPen(QPen(border, 2.0 if variant == "card" and self.hasFocus() else 1.0))
            p.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5),
                              12.0 if variant in ("hero", "card") else 9.0,
                              12.0 if variant in ("hero", "card") else 9.0)
        if variant in ("hero", "card"):
            # Two-pixel accent detail; icon art and native button painting remain dominant.
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(accent)
            if variant == "hero":
                p.drawRoundedRect(QRectF(18, 0, max(36, self.width() * 0.13), 3), 1.5, 1.5)
            else:
                p.setOpacity(0.72 if self._atlas_hover else 0.43)
                p.drawRoundedRect(QRectF(0, 20, 3, max(4, self.height() - 40)), 1.5, 1.5)
        p.end()


class DropBar(PalettePanel):
    payload_dropped = pyqtSignal(object, int)
    url_choice_selected = pyqtSignal(str, str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent, variant="drop")
        self.setAcceptDrops(True)
        row = QHBoxLayout(self)
        row.setContentsMargins(10, 7, 10, 7)
        self.label = QLabel("Drop a file, URL or application ZIP/AppImage here")
        self.label.setToolTip("Route supported files or install recognised application archives.\n"
                              "Ctrl+Shift+B: Beespector · Ctrl+Shift+Y: Youlina · Ctrl+Shift+C: Qrawlina")
        self.label.setWordWrap(True)
        row.addWidget(self.label, 1)
        self.choice_host = QWidget(self)
        self.choice_layout = QHBoxLayout(self.choice_host)
        self.choice_layout.setContentsMargins(0, 0, 0, 0)
        self.choice_layout.setSpacing(4)
        self.choice_host.hide()
        row.addWidget(self.choice_host)


    def clear_choices(self) -> None:
        while self.choice_layout.count():
            item = self.choice_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        self.choice_host.hide()
        self.label.show()

    def show_url_choices(self, url: str, choices: list[tuple[str, str]]) -> None:
        self.clear_choices()
        self.label.hide()
        prompt = QLabel("Open URL with:")
        self.choice_layout.addWidget(prompt)
        for component_id, name in choices:
            button = QPushButton(name)
            button.clicked.connect(lambda _checked=False, cid=component_id, value=url: self._choose_url(cid, value))
            self.choice_layout.addWidget(button)
        cancel = QPushButton("Cancel")
        cancel.clicked.connect(self.clear_choices)
        self.choice_layout.addWidget(cancel)
        self.choice_host.show()

    def _choose_url(self, component_id: str, url: str) -> None:
        self.clear_choices()
        self.url_choice_selected.emit(component_id, url)

    def dragEnterEvent(self, event) -> None:
        mime = event.mimeData()
        if mime.hasUrls() or mime.hasText():
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
        else:
            event.ignore()

    def dragMoveEvent(self, event) -> None:
        mime = event.mimeData()
        if mime.hasUrls() or mime.hasText():
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
        else:
            event.ignore()

    def dropEvent(self, event) -> None:
        mime = event.mimeData()
        payloads = []
        if mime.hasUrls():
            payloads.extend(mime.urls())
        if not payloads and mime.hasText():
            text = mime.text().strip()
            if text:
                payloads.append(QUrl.fromUserInput(text))
        if not payloads:
            event.ignore(); return
        self.payload_dropped.emit(payloads, int(event.modifiers().value))
        # Shift on KDE commonly proposes Move; the original ZIP must survive.
        event.setDropAction(Qt.DropAction.CopyAction)
        event.accept()


class EditorCard(PalettePanel):
    """Role-aware component card; name retained for source compatibility."""

    launch_requested = pyqtSignal(object)
    new_requested = pyqtSignal(object)
    open_requested = pyqtSignal(object)
    details_requested = pyqtSignal(object)

    def __init__(self, editor: EditorEntry, *, grid: bool, show_icon: bool = True, parent=None) -> None:
        super().__init__(parent, variant="card")
        self.editor = editor
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        if grid:
            self.setFixedSize(310, 214)
        else:
            self.setMinimumHeight(157)

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 15, 16, 14)
        root.setSpacing(8)

        header = QHBoxLayout()
        if show_icon and editor.icon and editor.icon.is_file():
            icon_label = QLabel()
            icon_label.setPixmap(QIcon(str(editor.icon)).pixmap(40, 40))
            header.addWidget(icon_label)
        title = QLabel(editor.name)
        title.setTextFormat(Qt.TextFormat.PlainText)
        font = title.font()
        font.setBold(True)
        font.setPointSize(max(11, font.pointSize() + 2))
        title.setFont(font)
        title.setWordWrap(True)
        header.addWidget(title, 1)
        role_text = {"editor": "Editor", "reader": "Reader", "extension": "Extension"}.get(component_kind(editor), component_kind(editor).title())
        profile = profile_for_id(editor.editor_id)
        if profile is not None and profile.lifecycle == "legacy":
            role_text += " · Legacy"
        role = QLabel(role_text)
        role_font = role.font()
        role_font.setPointSize(max(8, role_font.pointSize() - 1))
        role.setFont(role_font)
        header.addWidget(role)
        root.addLayout(header)

        version_line = f"\n{editor.version_note}" if editor.version_note else ""
        inventory_line = (
            f"\nActive: {editor.active_version or 'Unknown'}"
            f" · {len(editor.versions)} version{'s' if len(editor.versions) != 1 else ''}"
        )
        if editor.desktop_version:
            inventory_line += f" · Desktop: {editor.desktop_version}"
        if can_open_document(editor):
            formats = ", ".join(editor.extensions) if editor.extensions else "Not configured"
            detail_text = f"Formats: {formats}\n{editor.source_kind}{inventory_line}{version_line}"
        else:
            detail_text = f"{editor.source_kind}{inventory_line}{version_line}"
        details = QLabel(detail_text)
        details.setTextFormat(Qt.TextFormat.PlainText)
        details.setWordWrap(True)
        root.addWidget(details)
        root.addStretch(1)

        buttons = QHBoxLayout()
        # Editors enter their native untitled workflow through New…; a separate
        # generic Launch action is intentionally redundant for Editors. Readers
        # and Extensions retain Launch because they do not own document creation.
        actions = []
        if can_create_document(editor):
            actions.append(("New…", self.new_requested))
        else:
            actions.append(("Launch", self.launch_requested))
        if can_open_document(editor):
            actions.append(("Open…", self.open_requested))
        actions.append(("Details", self.details_requested))
        for text, signal in actions:
            button = QPushButton(text)
            # Recovery-only applications still expose Details/Restore, but they
            # cannot be used as a runnable Editor/Reader/Extension until restored.
            button.setEnabled(text == "Details" or editor.available)
            button.clicked.connect(lambda _checked=False, sig=signal: sig.emit(self.editor))
            buttons.addWidget(button)
        root.addLayout(buttons)

    def focusInEvent(self, event) -> None:
        super().focusInEvent(event)
        self.update()

    def focusOutEvent(self, event) -> None:
        super().focusOutEvent(event)
        self.update()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.setFocus(Qt.FocusReason.MouseFocusReason)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.setFocus(Qt.FocusReason.MouseFocusReason)
            event.accept()
            self.details_requested.emit(self.editor)
            return
        super().mouseDoubleClickEvent(event)

    def keyPressEvent(self, event) -> None:
        if (self.hasFocus() and event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
                and event.modifiers() in (Qt.KeyboardModifier.NoModifier,
                                          Qt.KeyboardModifier.KeypadModifier)):
            event.accept()
            if not event.isAutoRepeat():
                self.details_requested.emit(self.editor)
            return
        super().keyPressEvent(event)


class EditorDashboard(QWidget):
    """Dashboard for installed Editors, Readers and Extensions.

    The historical class/signal names are retained to keep the 0.3.1 call sites
    stable while the visible model becomes component-oriented.
    """

    launch_requested = pyqtSignal(object)
    new_requested = pyqtSignal(object)
    open_requested = pyqtSignal(object)
    details_requested = pyqtSignal(object)
    refresh_requested = pyqtSignal()
    launch_prompt_requested = pyqtSignal()
    open_file_requested = pyqtSignal()
    install_editor_requested = pyqtSignal()
    installed_applications_requested = pyqtSignal()
    suite_details_requested = pyqtSignal()
    sort_changed = pyqtSignal(str)
    view_toggle_requested = pyqtSignal()
    search_changed = pyqtSignal(str)
    drop_payload_requested = pyqtSignal(object, int)
    url_choice_requested = pyqtSignal(str, str)

    def __init__(self, app_name: str, editors_root: Path, app_icon: Path | None = None, parent=None) -> None:
        super().__init__(parent)
        self.app_name = app_name
        self.editors_root = editors_root
        self.app_icon = app_icon
        self._components: list[EditorEntry] = []
        self._view_mode = "list"
        self._sort_mode = "title_az"
        self._organisation_mode = COMPONENT_TYPE
        self._custom_organisation = None
        self._show_icons = True

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 22)
        root.setSpacing(16)

        hero = PalettePanel(self, variant="hero")
        hero_row = QHBoxLayout(hero)
        hero_row.setContentsMargins(24, 22, 24, 21)
        hero_row.setSpacing(17)
        if app_icon and app_icon.is_file():
            emblem = QLabel(hero)
            emblem.setPixmap(QIcon(str(app_icon)).pixmap(62, 62))
            hero_row.addWidget(emblem, 0, Qt.AlignmentFlag.AlignTop)
        hero_copy = QVBoxLayout()
        hero_copy.setSpacing(4)
        eyebrow = QLabel("APPLICATION DASHBOARD", hero)
        eyebrow_font = eyebrow.font()
        eyebrow_font.setBold(True)
        eyebrow_font.setPointSize(max(8, eyebrow_font.pointSize() - 2))
        eyebrow.setFont(eyebrow_font)
        hero_copy.addWidget(eyebrow)
        title = QLabel(app_name, hero)
        title_font = title.font()
        title_font.setPointSize(max(20, title_font.pointSize() + 10))
        title_font.setBold(True)
        title.setFont(title_font)
        hero_copy.addWidget(title)
        subtitle = QLabel(
            "Discover, launch and manage your applications from one place."
            " Each installed tool stays independent and ready to use.", hero)
        subtitle.setWordWrap(True)
        hero_copy.addWidget(subtitle)
        hero_row.addLayout(hero_copy, 1)
        root.addWidget(hero)
        self.atlas_hero = hero

        self.summary = QLabel()
        self.summary.setWordWrap(True)
        root.addWidget(self.summary)

        self.drop_bar = DropBar(self)
        self.drop_bar.payload_dropped.connect(self.drop_payload_requested)
        self.drop_bar.url_choice_selected.connect(self.url_choice_requested)
        root.addWidget(self.drop_bar)

        controls = QHBoxLayout()
        controls.setSpacing(9)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search applications or formats…")
        self.search.setClearButtonEnabled(True)
        self.search.setMinimumHeight(35)
        controls.addWidget(self.search, 1)

        self.sort = QComboBox()
        self.sort.setPlaceholderText("Manual order")
        self.sort.addItem("Title (A–Z)", "title_az")
        self.sort.addItem("Title (Z–A)", "title_za")
        self.sort.addItem("Recently Changed", "modified")
        self.sort.setMinimumHeight(35)
        controls.addWidget(self.sort)

        self.view_toggle = QPushButton("Grid View")
        self.view_toggle.setToolTip("Switch Dashboard to Grid View")
        self.view_toggle.clicked.connect(self.view_toggle_requested.emit)
        controls.addWidget(self.view_toggle)

        refresh = QPushButton("Refresh")
        refresh.clicked.connect(self.refresh_requested)
        controls.addWidget(refresh)
        root.addLayout(controls)

        self.pages = QStackedWidget()
        root.addWidget(self.pages, 1)

        actions = QHBoxLayout()
        actions.addStretch(1)
        self.launch_button = QPushButton("Launch…")
        self.launch_button.setToolTip("Choose an installed application to launch")
        self.launch_button.clicked.connect(self.launch_prompt_requested.emit)
        actions.addWidget(self.launch_button)
        open_file = QPushButton("Open File…")
        open_file.clicked.connect(self.open_file_requested.emit)
        actions.addWidget(open_file)
        install_editor = QPushButton("Install Application…")
        install_editor.clicked.connect(self.install_editor_requested.emit)
        actions.addWidget(install_editor)
        details = QPushButton("Hub Details")
        details.clicked.connect(self.suite_details_requested.emit)
        actions.addWidget(details)
        root.addLayout(actions)

        self.list_scroll = QScrollArea()
        self.list_scroll.setWidgetResizable(True)
        self.pages.addWidget(self.list_scroll)

        self.grid_scroll = QScrollArea()
        self.grid_scroll.setWidgetResizable(True)
        self.pages.addWidget(self.grid_scroll)
        for scroll in (self.list_scroll, self.grid_scroll):
            QScroller.grabGesture(scroll.viewport(), QScroller.ScrollerGestureType.TouchGesture)

        self.search.textChanged.connect(self._search_now)
        self.sort.currentIndexChanged.connect(self._sort_now)
        self._replace_card_bodies([])

    def refresh_theme(self) -> None:
        """Repaint the palette-based panel borders without rebuilding inventory.

        QApplication.setPalette propagates native widget colours to the labels
        and buttons. Panels must never re-polish descendants via stylesheets.
        """
        for widget in (self.atlas_hero, self.drop_bar, *self.findChildren(AtlasMetric), *self.findChildren(EditorCard)):
            widget.update()

    def set_components(self, components: list[EditorEntry]) -> None:
        self._components = list(components)
        self._apply()

    def set_editors(self, editors: list[EditorEntry]) -> None:
        # Compatibility alias for older call sites/tests.
        self.set_components(editors)

    def set_search_text(self, text: str) -> None:
        if self.search.text() != text:
            self.search.blockSignals(True)
            self.search.setText(text)
            self.search.blockSignals(False)
        self._apply()

    def set_sort_mode(self, mode: str) -> None:
        self._sort_mode = mode if self.sort.findData(mode) >= 0 else "title_az"
        self._sync_sort_control()
        self._apply()

    def sort_mode(self) -> str:
        """Saved technical-mode sort, not the temporarily enforced order."""
        return self._sort_mode

    def _sync_sort_control(self) -> None:
        alphabetical = self._organisation_mode != COMPONENT_TYPE
        previous = self.sort.blockSignals(True)
        try:
            self.sort.setCurrentIndex(-1 if self._organisation_mode == "custom" else self.sort.findData("title_az" if alphabetical else self._sort_mode))
            self.sort.setEnabled(not alphabetical)
        finally:
            self.sort.blockSignals(previous)

    def set_organisation_mode(self, mode: str) -> None:
        mode = normalize_organisation_mode(mode)
        if mode == self._organisation_mode:
            return
        self._organisation_mode = mode
        self._sync_sort_control()
        self._apply()

    def set_custom_organisation(self, layout, *, render=True) -> None:
        self._custom_organisation = layout
        if render and self._organisation_mode == "custom":
            self._apply()

    def set_view_mode(self, mode: str) -> None:
        self._view_mode = "grid" if mode == "grid" else "list"
        self.pages.setCurrentIndex(1 if self._view_mode == "grid" else 0)
        next_label = "Grid View" if self._view_mode == "list" else "List View"
        self.view_toggle.setText(next_label)
        self.view_toggle.setIcon(QIcon.fromTheme("view-grid" if self._view_mode == "list" else "view-list"))
        self.view_toggle.setToolTip(f"Switch Dashboard to {next_label}")

    def view_mode(self) -> str:
        return self._view_mode

    def set_show_icons(self, visible: bool) -> None:
        visible = bool(visible)
        if self._show_icons != visible:
            self._show_icons = visible
            self._apply()

    def set_drop_bar_visible(self, visible: bool) -> None:
        self.drop_bar.setVisible(bool(visible))

    def show_url_choices(self, url: str, choices: list[tuple[str, str]]) -> None:
        self.drop_bar.show_url_choices(url, choices)

    def _search_now(self, text: str) -> None:
        self._apply()
        self.search_changed.emit(text)

    def _sort_now(self, _index: int) -> None:
        if self._organisation_mode != COMPONENT_TYPE:
            self._sync_sort_control()
            return
        self._sort_mode = str(self.sort.currentData())
        self._apply()
        self.sort_changed.emit(self._sort_mode)

    def _wire_card(self, card: EditorCard) -> None:
        card.launch_requested.connect(self.launch_requested)
        card.new_requested.connect(self.new_requested)
        card.open_requested.connect(self.open_requested)
        card.details_requested.connect(self.details_requested)

    @staticmethod
    def _heading(text: str, parent: QWidget) -> QLabel:
        heading = QLabel(text, parent)
        heading.setTextFormat(Qt.TextFormat.PlainText)
        font = heading.font()
        font.setBold(True)
        font.setPointSize(max(font.pointSize() + 2, 11))
        heading.setFont(font)
        return heading

    def _groups(self, components: list[EditorEntry]):
        return organise_applications(components, self._organisation_mode, self._custom_organisation,
                                     inventory=self._components)

    def _new_list_body(self, components: list[EditorEntry]) -> QWidget:
        body = QWidget()
        layout = QVBoxLayout(body)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        for group in self._groups(components):
            members = group.members
            layout.addWidget(self._heading(group.label, body))
            for component in members:
                card = EditorCard(component, grid=False, show_icon=self._show_icons, parent=body)
                self._wire_card(card)
                layout.addWidget(card)
            layout.addSpacing(6)
        layout.addStretch(1)
        return body

    def _new_grid_body(self, components: list[EditorEntry]) -> QWidget:
        body = QWidget()
        layout = QVBoxLayout(body)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        for group in self._groups(components):
            members = group.members
            layout.addWidget(self._heading(group.label, body))
            flow_host = FlowContainer(body)
            for component in members:
                card = EditorCard(component, grid=True, show_icon=self._show_icons, parent=flow_host)
                self._wire_card(card)
                flow_host.flow.addWidget(card)
            flow_host.setMinimumHeight(214)
            layout.addWidget(flow_host)
            layout.addSpacing(6)
        layout.addStretch(1)
        return body

    @staticmethod
    def _swap_scroll_widget(scroll: QScrollArea, body: QWidget) -> None:
        old = scroll.takeWidget()
        scroll.setWidget(body)
        if old is not None:
            old.hide()
            old.deleteLater()

    def _replace_card_bodies(self, components: list[EditorEntry]) -> None:
        with trace_span("dashboard_list_cards"):
            list_body = self._new_list_body(components)
        trace_counter("dashboard_list_cards", len(components))
        with trace_span("dashboard_grid_cards"):
            grid_body = self._new_grid_body(components)
        trace_counter("dashboard_grid_cards", len(components))
        self._swap_scroll_widget(self.list_scroll, list_body)
        self._swap_scroll_widget(self.grid_scroll, grid_body)

    def _apply(self) -> None:
        effective_sort = "title_az" if self._organisation_mode == ALPHABETICAL else self._sort_mode
        matched = filter_and_sort_editors(self._components, self.search.text(), effective_sort)
        self._replace_card_bodies(matched)
        total = len(self._components)
        editor_count = sum(1 for item in self._components if component_kind(item) == "editor")
        reader_count = sum(1 for item in self._components if component_kind(item) == "reader")
        extension_count = sum(1 for item in self._components if component_kind(item) == "extension")
        self.summary.setText(
            f"Showing {len(matched)} of {total} application{'s' if total != 1 else ''} "
            f"({editor_count} editor{'s' if editor_count != 1 else ''}, {reader_count} reader{'s' if reader_count != 1 else ''}, "
            f"{extension_count} extension{'s' if extension_count != 1 else ''})"
        )
        if total == 0:
            self.summary.setText(
                "No applications are loaded yet. Drop a recognized application ZIP/AppImage here or copy one into the Applications folder:\n"
                f"{self.editors_root}"
            )
        elif not matched:
            self.summary.setText("No applications match the current search.")

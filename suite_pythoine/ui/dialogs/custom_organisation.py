"""Native transactional editor for the presentation-only organisation layout."""
from __future__ import annotations

import logging

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon, QDrag
from PyQt6.QtWidgets import (QAbstractItemView, QDialog, QDialogButtonBox, QHBoxLayout,
    QInputDialog, QLabel, QMenu, QMessageBox, QPushButton, QTreeWidget, QTreeWidgetItem, QVBoxLayout)

from ..shell.custom_organisation_model import CustomLayout, UNASSIGNED

ROLE = Qt.ItemDataRole.UserRole


class OrganisationTree(QTreeWidget):
    def __init__(self, owner):
        super().__init__(owner)
        self.owner = owner
        self._drag_source = None
        self.setHeaderHidden(True)
        self.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setDropIndicatorShown(True)

    def startDrag(self, _supported_actions):
        # The working model performs the move; avoid Qt's post-drop row removal.
        items = self.selectedItems()
        if not items or not (items[0].flags() & Qt.ItemFlag.ItemIsDragEnabled):
            return
        drag = QDrag(self)
        drag.setMimeData(self.mimeData(items))
        item = items[0]
        self._drag_source = (item.parent() is None, item.data(0, ROLE))
        try:
            drag.exec(Qt.DropAction.MoveAction)
        finally:
            self._drag_source = None

    def _drag_item(self):
        # Resolve by the original captured identity, not the current selection.
        # Also safe if rows were rebuilt during the nested drag event loop.
        if self._drag_source is None:
            return None
        is_group, key = self._drag_source
        for i in range(self.topLevelItemCount()):
            group = self.topLevelItem(i)
            if is_group:
                if group.data(0, ROLE) == key:
                    return group
            else:
                for j in range(group.childCount()):
                    item = group.child(j)
                    if item.data(0, ROLE) == key:
                        return item
        return None

    def dropEvent(self, event):
        # Never let Qt mutate the tree independently of the working model.
        item = self._drag_item()
        target = self.itemAt(event.position().toPoint())
        if event.source() is not self or item is None or target is None or target is item:
            event.ignore()
            return
        position = self.dropIndicatorPosition()
        if position == QAbstractItemView.DropIndicatorPosition.OnViewport:
            event.ignore()
            return
        above = position == QAbstractItemView.DropIndicatorPosition.AboveItem
        below = position == QAbstractItemView.DropIndicatorPosition.BelowItem
        try:
            if item.parent() is None:
                if target.parent() is not None or not (above or below):
                    raise ValueError('Groups cannot be nested.')
                old, dest = self.indexOfTopLevelItem(item), self.indexOfTopLevelItem(target) + int(below)
                self.owner.layout_model.move_group(item.data(0, ROLE), dest - int(old < dest))
            else:
                aid = item.data(0, ROLE)
                if target.parent() is None:
                    if above or below:
                        raise ValueError('Drop applications inside a group.')
                    self.owner.layout_model.move_app(aid, target.data(0, ROLE))
                else:
                    if not (above or below):
                        raise ValueError('Drop above or below another application.')
                    parent = target.parent()
                    dest = parent.indexOfChild(target) + int(below)
                    if item.parent() is parent and parent.indexOfChild(item) < dest:
                        dest -= 1
                    self.owner.layout_model.move_app(aid, parent.data(0, ROLE), dest)
        except (ValueError, StopIteration):
            event.ignore()
            return
        key = (item.parent() is None, item.data(0, ROLE))
        event.acceptProposedAction()
        self.owner.populate(key)


class CustomOrganisationDialog(QDialog):
    def __init__(self, value, entries, commit, parent=None):
        super().__init__(parent)
        self.setWindowTitle('Custom Application Organisation')
        self.resize(650, 580)
        self.layout_model = CustomLayout(value, entries)
        self.commit = commit
        self.entries = {e.editor_id: e for e in entries}
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel('Drag groups or applications to change their organisation.'))
        tools = QHBoxLayout()
        self.buttons = {}
        for text, slot in [('New Group', self.new_group), ('Rename', self.rename_group),
                           ('Remove', self.remove_group), ('Move Up', lambda: self.move(-1)),
                           ('Move Down', lambda: self.move(1)), ('Move to Group…', self.move_to_group)]:
            button = QPushButton(text)
            button.clicked.connect(slot)
            tools.addWidget(button)
            self.buttons[text] = button
        layout.addLayout(tools)
        self.tree = OrganisationTree(self)
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self.context_menu)
        self.tree.currentItemChanged.connect(self.sync_buttons)
        layout.addWidget(self.tree, 1)
        row = QHBoxLayout()
        restore = QPushButton('Restore Defaults')
        restore.clicked.connect(self.restore)
        row.addWidget(restore)
        row.addStretch(1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        row.addWidget(buttons)
        layout.addLayout(row)
        self.populate()

    def populate(self, selection=None):
        expanded = {self.tree.topLevelItem(i).data(0, ROLE): self.tree.topLevelItem(i).isExpanded()
                    for i in range(self.tree.topLevelItemCount())}
        self.tree.clear()
        selected = None
        for group in self.layout_model.groups:
            gid = group['id']
            heading = QTreeWidgetItem([group['name']])
            heading.setData(0, ROLE, gid)
            heading.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsDropEnabled |
                             (Qt.ItemFlag.ItemIsDragEnabled if gid != UNASSIGNED else Qt.ItemFlag.NoItemFlags))
            self.tree.addTopLevelItem(heading)
            if selection == (True, gid):
                selected = heading
            for aid in group['applications']:
                entry = self.entries.get(aid)
                item = QTreeWidgetItem([entry.name if entry else f'{aid} — Not installed'])
                item.setData(0, ROLE, aid)
                item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsDragEnabled)
                if entry and entry.icon and entry.icon.is_file():
                    item.setIcon(0, QIcon(str(entry.icon)))
                if entry is None:
                    from PyQt6.QtGui import QPalette
                    item.setForeground(0, self.palette().brush(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text))
                heading.addChild(item)
                if selection == (False, aid):
                    selected = item
                    expanded[gid] = True
            heading.setExpanded(expanded.get(gid, True))
        if selected is not None:
            self.tree.setCurrentItem(selected)
        self.sync_buttons()

    def sync_buttons(self, *_):
        item = self.tree.currentItem()
        group = item is not None and item.parent() is None
        movable = item is not None and not (group and item.data(0, ROLE) == UNASSIGNED)
        for name in ('Rename', 'Remove'):
            self.buttons[name].setEnabled(group and movable)
        self.buttons['Move to Group…'].setEnabled(item is not None and not group)
        if item is None:
            up = down = False
        elif group:
            i = self.tree.indexOfTopLevelItem(item)
            up, down = movable and i > 0, movable and i < self.tree.topLevelItemCount()-2
        else:
            i = item.parent().indexOfChild(item)
            up, down = i > 0, i < item.parent().childCount()-1
        self.buttons['Move Up'].setEnabled(up)
        self.buttons['Move Down'].setEnabled(down)

    def new_group(self):
        name, ok = QInputDialog.getText(self, 'New Group', 'Group name:')
        if ok:
            try:
                self.populate((True, self.layout_model.add(name)))
            except ValueError as exc:
                QMessageBox.warning(self, 'Custom Organisation', str(exc))

    def rename_group(self):
        item = self.tree.currentItem()
        if item is None or item.parent() is not None:
            return
        gid = item.data(0, ROLE)
        name, ok = QInputDialog.getText(self, 'Rename Group', 'Group name:', text=item.text(0))
        if ok:
            try:
                self.layout_model.rename(gid, name)
                self.populate((True, gid))
            except ValueError as exc:
                QMessageBox.warning(self, 'Custom Organisation', str(exc))

    def remove_group(self):
        item = self.tree.currentItem()
        if item is None or item.parent() is not None or item.data(0, ROLE) == UNASSIGNED:
            return
        if QMessageBox.question(self, 'Remove Group', 'Remove this group and move its applications to Unassigned?') == QMessageBox.StandardButton.Yes:
            self.layout_model.remove(item.data(0, ROLE))
            self.populate((True, UNASSIGNED))

    def move(self, step):
        item = self.tree.currentItem()
        if item is None:
            return
        aid = item.data(0, ROLE)
        parent = item.parent()
        try:
            if parent is None:
                self.layout_model.move_group(aid, self.tree.indexOfTopLevelItem(item)+step)
            else:
                self.layout_model.move_app(aid, parent.data(0, ROLE), parent.indexOfChild(item)+step)
        except ValueError:
            return
        self.populate((parent is None, aid))

    def move_to_group(self):
        item = self.tree.currentItem()
        if item is None or item.parent() is None:
            return
        groups = self.layout_model.groups
        name, ok = QInputDialog.getItem(self, 'Move to Group', 'Destination:', [g['name'] for g in groups], editable=False)
        if ok:
            aid = item.data(0, ROLE)
            self.layout_model.move_app(aid, next(g['id'] for g in groups if g['name'] == name))
            self.populate((False, aid))

    def context_menu(self, pos):
        item = self.tree.itemAt(pos)
        if item is None:
            return
        self.tree.setCurrentItem(item)
        menu = QMenu(self)
        for name in ('Rename', 'Remove', 'Move Up', 'Move Down', 'Move to Group…'):
            button = self.buttons[name]
            if button.isEnabled():
                menu.addAction(name, button.click)
        if not menu.isEmpty():
            menu.exec(self.tree.viewport().mapToGlobal(pos))

    def restore(self):
        if QMessageBox.question(self, 'Restore Defaults', 'Replace the custom layout with technical groups?') == QMessageBox.StandardButton.Yes:
            self.layout_model.restore()
            self.populate()

    def accept(self):
        try:
            saved = self.commit(self.layout_model.value)
        except Exception:
            logging.getLogger(__name__).exception('Could not commit custom organisation')
            saved = False
        if saved:
            super().accept()
        else:
            QMessageBox.warning(self, 'Custom Organisation', 'Could not save organisation preferences. Your changes have not been committed.')

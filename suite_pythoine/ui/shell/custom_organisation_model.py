"""Preference-only custom ordering. No Qt, discovery or registry writes."""
from __future__ import annotations

from uuid import uuid4
from ...catalogue.component_policy import component_kind, is_removed_component

UNASSIGNED = 'unassigned'
TECHNICAL_GROUPS = (('editor', 'Editors'), ('reader', 'Readers'), ('extension', 'Extensions'))


def unsupported_schema(value):
    return isinstance(value, dict) and 'schema_version' in value and (
        type(value['schema_version']) is not int or value['schema_version'] != 1)


def _text(value):
    return value.strip() if isinstance(value, str) else ''


def entry_order(entry):
    return (entry.name.casefold(), entry.editor_id.casefold(), str(entry.root).casefold(), entry.editor_id, str(entry.root))


def _ids(entries):
    return list(dict.fromkeys(e.editor_id for e in sorted(entries, key=entry_order) if e.editor_id and not is_removed_component(e.editor_id)))


def defaults(entries, retained=()):
    entries = tuple(entries)
    seen = set()
    groups = []
    for kind, name in TECHNICAL_GROUPS:
        ids = [i for i in _ids(e for e in entries if component_kind(e) == kind) if i not in seen]
        seen.update(ids)
        groups.append(dict(id=kind, name=name, applications=ids))
    groups.append(dict(id=UNASSIGNED, name='Unassigned', applications=list(dict.fromkeys(
        i for i in [*_ids(entries), *retained] if i not in seen and not is_removed_component(i)))))
    return dict(schema_version=1, groups=groups)


def reconcile(value, entries):
    """Return a fresh usable layout, preserving absent non-retired IDs and first membership."""
    entries = tuple(entries)
    if unsupported_schema(value) or not isinstance(value, dict) or not isinstance(value.get('groups'), list):
        return defaults(entries)
    groups, seen, used_ids, used_names, pending = [], set(), {UNASSIGNED}, {'unassigned'}, []
    for n, raw in enumerate(value['groups']):
        if not isinstance(raw, dict):
            continue
        gid, name = _text(raw.get('id')), _text(raw.get('name'))
        ids = []
        for item in raw.get('applications', []) if isinstance(raw.get('applications'), list) else []:
            item = _text(item)
            if item and item not in seen and not is_removed_component(item):
                seen.add(item)
                ids.append(item)
        if gid == UNASSIGNED or name.casefold() == 'unassigned':
            pending.extend(ids)
            continue
        if not gid or gid in used_ids:
            gid = f'repaired-{n}'
            while gid in used_ids:
                gid += '-'
        used_ids.add(gid)
        base = name or 'Group'
        name = base
        i = 2
        while name.casefold() in used_names:
            name = f'{base} ({i})'
            i += 1
        used_names.add(name.casefold())
        groups.append(dict(id=gid, name=name, applications=ids))
    pending.extend(i for i in _ids(entries) if i not in seen)
    groups.append(dict(id=UNASSIGNED, name='Unassigned', applications=pending))
    return dict(schema_version=1, groups=groups)


class CustomLayout:
    """Mutable dialog working copy; each operation preserves tree invariants."""
    def __init__(self, value, entries):
        self.entries = tuple(entries)
        self.value = reconcile(value, self.entries)

    @property
    def groups(self):
        return self.value['groups']

    def group(self, gid):
        return next(g for g in self.groups if g['id'] == gid)

    def _name(self, name, gid=None):
        name = _text(name)
        if not name or any(g['id'] != gid and g['name'].casefold() == name.casefold() for g in self.groups):
            raise ValueError('Enter a unique, non-empty group name.')
        return name

    def add(self, name):
        gid = str(uuid4())
        self.groups.insert(-1, dict(id=gid, name=self._name(name), applications=[]))
        return gid

    def rename(self, gid, name):
        if gid == UNASSIGNED:
            raise ValueError('Unassigned cannot be renamed.')
        self.group(gid)['name'] = self._name(name, gid)

    def remove(self, gid):
        if gid == UNASSIGNED:
            raise ValueError('Unassigned cannot be removed.')
        group = self.group(gid)
        self.group(UNASSIGNED)['applications'].extend(group['applications'])
        self.groups.remove(group)

    def move_group(self, gid, index):
        if gid == UNASSIGNED or not 0 <= index < len(self.groups)-1:
            raise ValueError('Unassigned must remain last.')
        group = self.group(gid)
        self.groups.remove(group)
        self.groups.insert(index, group)

    def move_app(self, aid, target, index=None):
        dest = self.group(target)['applications']
        source = next(g['applications'] for g in self.groups if aid in g['applications'])
        size = len(dest) - (source is dest)
        if index is None:
            index = size
        if not 0 <= index <= size:
            raise ValueError('Invalid application position.')
        source.remove(aid)
        dest.insert(index, aid)

    def restore(self):
        self.value = defaults(self.entries, (i for g in self.groups for i in g['applications']))

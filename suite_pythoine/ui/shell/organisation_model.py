"""Qt-free organisation of existing application records; never owns inventory."""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Iterable

from ...catalogue.component_policy import component_kind
from .custom_organisation_model import TECHNICAL_GROUPS, reconcile, entry_order

if TYPE_CHECKING:
    from ...registry import EditorEntry

COMPONENT_TYPE = "component_type"
ALPHABETICAL = "alphabetical"
CUSTOM = "custom"


def normalize_organisation_mode(value: object) -> str:
    return value if isinstance(value, str) and value in (ALPHABETICAL, CUSTOM) else COMPONENT_TYPE


@dataclass(frozen=True)
class OrganisationGroup:
    group_id: str
    label: str
    members: tuple[EditorEntry, ...]


def organise_applications(applications: Iterable[EditorEntry],
                          mode: str = COMPONENT_TYPE, custom=None, *, inventory=None) -> tuple[OrganisationGroup, ...]:
    """Preserve caller order in technical mode; alphabetise only in A–Z mode.

    Eligibility is owned by each presentation surface, not by this model.
    No records are copied, deduplicated, or modified. Supply the full inventory
    when rendering a filtered subset, so fallback grouping never depends on search.
    """
    entries = tuple(applications)
    if normalize_organisation_mode(mode) == ALPHABETICAL:
        ordered = tuple(sorted(entries, key=lambda entry: (
            entry.name.casefold(), entry.editor_id.casefold(), str(entry.root).casefold(),
            entry.editor_id, str(entry.root))))
        return (OrganisationGroup("applications", "Applications", ordered),) if ordered else ()
    if mode == CUSTOM:
        by_id = {}
        for entry in sorted(entries, key=entry_order):
            by_id.setdefault(entry.editor_id, []).append(entry)
        groups = []
        for group in reconcile(custom, entries if inventory is None else inventory)["groups"]:
            members = tuple(e for aid in group["applications"] for e in by_id.get(aid, ()))
            if members:
                groups.append(OrganisationGroup("custom:" + group["id"], group["name"], members))
        return tuple(groups)
    groups = []
    for kind, label in TECHNICAL_GROUPS:
        members = tuple(entry for entry in entries if component_kind(entry) == kind)
        if members:
            groups.append(OrganisationGroup(kind, label, members))
    return tuple(groups)

from __future__ import annotations

import re
from typing import Iterable, TypeVar

T = TypeVar("T")


_BACKEND_ONLY_COMPONENT_IDS = frozenset({"store-pythoine"})
_REMOVED_COMPONENT_KEYS = frozenset({"markopad", "markoplus", "ricopad", "ricoplus", "texypad", "beespectorlite", "crawlindo", "youlindo", "sbookypad", "kapitulindo", "qapytupad", "qapypad", "kapipad", "qrawlina", "youlina", "sbooqydoo"})



def canonical_display_name(component_id: str, name: str) -> str:
    """The two explicit branding corrections also apply to installed metadata."""
    if component_id == "nuxpad" and name.casefold() in {"nuxpad", "nuxpad 2"}:
        return "Nuxpad"
    if component_id == "portapad" and name.casefold() == "portapad":
        return "PortaPad"
    return name

def is_removed_component(value: object) -> bool:
    """Exclusion only: removed identities cannot become trusted aliases."""
    text = str(value or "").strip()
    # The former Texdillo technical ID is excluded exactly, not by a
    # punctuation-stripping comparison that would also exclude the new ID.
    if text == "texdillopad":
        return True
    key = re.sub(r"[^a-z0-9]+", "", text.casefold())
    return key in _REMOVED_COMPONENT_KEYS


def is_removed_artifact_name(value: object) -> bool:
    """Recognise an excluded product's conventional versioned artifact name."""
    key = re.sub(r"[^a-z0-9]+", "", str(value or "").casefold())
    return any(key == old or (key.startswith(old) and key[len(old):len(old)+1].isdigit())
               for old in _REMOVED_COMPONENT_KEYS)


def component_id(component: object) -> str:
    for attribute in ("editor_id", "component_id", "id"):
        value = getattr(component, attribute, None)
        if value:
            return str(value).strip().casefold()
    if isinstance(component, str):
        return component.strip().casefold()
    return ""


def is_backend_only_component(component: object) -> bool:
    """Return True for managed modules that intentionally have no standalone UI."""
    return component_id(component) in _BACKEND_ONLY_COMPONENT_IDS


def supports_desktop_integration(component: object) -> bool:
    return not is_backend_only_component(component)

_CAPABILITY_DEFAULTS = {
    "hub": frozenset(),
    "editor": frozenset({"routing", "open", "create"}),
    "reader": frozenset({"routing", "open"}),
    "extension": frozenset(),
}


def component_kind(component: object) -> str:
    value = getattr(component, "component_kind", None)
    if value is None:
        value = getattr(component, "kind", None)
    return str(value or "editor").strip().casefold()


def component_capabilities(component: object) -> frozenset[str]:
    raw = getattr(component, "capabilities", None)
    if isinstance(raw, dict):
        return frozenset(str(name).strip().casefold() for name, enabled in raw.items() if enabled and str(name).strip())
    if isinstance(raw, (tuple, list, set, frozenset)) and raw:
        return frozenset(str(name).strip().casefold() for name in raw if str(name).strip())
    return _CAPABILITY_DEFAULTS.get(component_kind(component), frozenset())


def has_capability(component: object, capability: str) -> bool:
    return str(capability or "").strip().casefold() in component_capabilities(component)


def is_document_editor(component: object) -> bool:
    return component_kind(component) == "editor"


def is_reader(component: object) -> bool:
    return component_kind(component) == "reader"


def is_hub(component: object) -> bool:
    return component_kind(component) == "hub"


def is_extension(component: object) -> bool:
    return component_kind(component) == "extension"


def can_route_document(component: object) -> bool:
    return has_capability(component, "routing")


def can_open_document(component: object) -> bool:
    return has_capability(component, "open")


def can_create_document(component: object) -> bool:
    return has_capability(component, "create")


def document_editors(components: Iterable[T]) -> list[T]:
    return [component for component in components if is_document_editor(component)]


def document_readers(components: Iterable[T]) -> list[T]:
    return [component for component in components if is_reader(component)]


def routable_components(components: Iterable[T]) -> list[T]:
    return [component for component in components if can_route_document(component) and can_open_document(component)]


def document_candidates(components: Iterable[T], extension: str) -> list[T]:
    wanted = str(extension or "").strip().casefold()
    if wanted and not wanted.startswith("."):
        wanted = f".{wanted}"
    return [
        component
        for component in components
        if can_route_document(component)
        and can_open_document(component)
        and bool(getattr(component, "available", False))
        and wanted in tuple(getattr(component, "extensions", ()))
    ]

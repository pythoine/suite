"""Reverse only the 1.0.8 installed-only catalogue visibility edits for frozen historical source tests.

The active application code is NOT changed by this adapter. Failure to match the
exact strings is a hard assertion, not permission to skip historic tests.
"""
from __future__ import annotations

APP_108_VISIBILITY_EDITS = (
    ('if profile.kind != "hub" and profile.component_id != "store-pythoine"',
     'if profile.kind != "hub" and profile.component_id != "store-pythoine" and profile.component_id != "brunonlinespace"'),
    ('if profile.kind != "hub" and profile.component_id not in installed_ids',
     'if profile.kind != "hub" and profile.component_id != "brunonlinespace" and profile.component_id not in installed_ids'),
)
STORE_108_VISIBILITY_EDIT = (
    '    for profile in sorted(COMPONENT_PROFILES.values(), key=lambda item: item.name.casefold()):\n'
    '        components.append({',
    '    for profile in sorted(COMPONENT_PROFILES.values(), key=lambda item: item.name.casefold()):\n'
    '        if profile.component_id == "brunonlinespace":\n'
    '            continue  # Trusted installed-only tool; not an advertised Store application.\n'
    '        components.append({',
)


def app_107_source(source: str) -> str:
    for before, after in APP_108_VISIBILITY_EDITS:
        assert source.count(after) == 1, '1.0.8 App Page visibility edit drifted'
        source = source.replace(after, before, 1)
    return source


def store_107_source(source: str) -> str:
    before, after = STORE_108_VISIBILITY_EDIT
    assert source.count(after) == 1, '1.0.8 Store projection edit drifted'
    return source.replace(after, before, 1)

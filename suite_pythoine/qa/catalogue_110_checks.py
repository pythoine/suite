"""Headless checks for the 1.1.0 and 1.1.1 component-only changes."""
from __future__ import annotations

import json
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory
import zipfile

from suite_pythoine.appimage_inspection import inspect_appimage
from suite_pythoine.catalogue.component_catalog import (
    BUNDLED_CATALOG_PATH, COMPONENT_PROFILES, bundled_catalog_icon_path,
    load_catalog, reload_catalog, extension_union, mime_type_union,
)
from suite_pythoine.config import ConfigService, apply_routing_compatibility_migrations
from suite_pythoine.install_inspection import inspect_editor_zip
from suite_pythoine.installer import InstallError
from suite_pythoine.registry import discover_editors, inspect_editor_root, UnknownComponentError
from suite_pythoine.store.store_bridge import trusted_catalogue_projection
from suite_pythoine.store.store_content import _parse
from suite_pythoine.versioning import appimage_metadata_path

REMOVED = {"markopad": "Markopad", "marko-plus": "Marko Plus", "ricopad": "Ricopad",
           "rico-plus": "Rico Plus", "texypad": "Texypad", "beespector-lite": "Beespector Lite",
           "crawlindo": "Crawlindo", "youlindo": "Youlindo",
           "sbookypad": "Sbookypad", "kapitulindo": "Kapitulindo"}
CURRENT = "texdillopad"


def rejected(call, error):
    try:
        call()
    except error:
        return
    raise AssertionError("Excluded package was accepted")


def run():
    baseline = load_catalog(BUNDLED_CATALOG_PATH)
    assert not set(REMOVED) & baseline.keys()
    profile = baseline[CURRENT]
    assert (profile.name, profile.repository, profile.kind, profile.lifecycle) == (
        "Texdillo Pad", "pythoine/texdillo-pad", "editor", "current")
    assert profile.extensions == (".tex", ".bib")
    assert profile.mime_types == ("text/x-tex", "text/x-bibtex")
    assert profile.capabilities == ("routing", "open", "create")
    assert profile.config_subdir == CURRENT
    assert bundled_catalog_icon_path(CURRENT).is_file()
    assert all(bundled_catalog_icon_path(old) is None for old in REMOVED)
    assert {".md", ".markdown", ".mdown", ".mkd", ".rtf", ".tex", ".bib"} <= set(extension_union())
    assert {"text/markdown", "text/rtf", "application/rtf", "text/x-tex", "text/x-bibtex"} <= set(mime_type_union())
    with TemporaryDirectory() as temp:
        temp = Path(temp)
        # Simulate a newer stale external catalogue: other entries survive,
        # excluded profiles do not, and the bundled replacement remains usable.
        payload = json.loads(BUNDLED_CATALOG_PATH.read_text())
        assert payload["catalog_revision"] == 18
        payload["catalog_revision"] = 999
        payload["components"] = [x for x in payload["components"] if x["id"] != CURRENT]
        for old, name in REMOVED.items():
            payload["components"].append({"id": old, "name": name, "kind": "editor", "publisher_id": "brunonlinespace", "lifecycle": "legacy"})
        extra = {"id": "test-future-component", "name": "Test Future Component", "kind": "extension", "publisher_id": "brunonlinespace"}
        payload["components"].append(extra)
        cache = temp / "components.json"
        cache.write_text(json.dumps(payload))
        try:
            reload_catalog(cache)
            assert not set(REMOVED) & COMPONENT_PROFILES.keys()
            assert COMPONENT_PROFILES[CURRENT] == profile
            assert extra["id"] in COMPONENT_PROFILES
            assert not set(REMOVED) & {x["component_id"] for x in trusted_catalogue_projection()["components"]}
            store = _parse({"schema": 1, "publisher_id": "brunonlinespace", "components": [{"id": x} for x in (*REMOVED, CURRENT)]})
            assert set(store) == {CURRENT}
        finally:
            reload_catalog(BUNDLED_CATALOG_PATH)
        assert COMPONENT_PROFILES == baseline
        print("PASS: bundled and higher-revision cached catalogue; Store exclusions; Texdillo identity and routing")

        data = {"editor_overrides": {**{x: {"launch_mode": "portable"} for x in REMOVED}, "nuxpad": {"launch_mode": "installed"}},
                "extension_preferences": {**{f".{i}": x for i, x in enumerate(REMOVED)}, ".txt": "nuxpad"},
                "last_selected_editor": "Marko Plus", "inspector_fallback_preference": "beespector-lite", "routing_index": {"components": [{"id": "texypad"}]}}
        assert apply_routing_compatibility_migrations(data)
        assert data["editor_overrides"] == {"nuxpad": {"launch_mode": "installed"}}
        assert data["extension_preferences"] == {".txt": "nuxpad"}
        assert data["last_selected_editor"] is None and data["routing_index"] == {}
        assert data["inspector_fallback_preference"] == "__ask_every_time__"
        assert not apply_routing_compatibility_migrations(data)
        prefs = temp / "preferences.json"
        prefs.write_text(json.dumps({"editor_overrides": {"texypad": {}, "ricopad": {}}, "extension_preferences": {".tex": "texypad", ".rtf": "ricopad"}, "last_selected_editor": "markopad"}))
        service = ConfigService(prefs, registry_path=temp / "obsolete-registry.json")
        assert service.get("editor_overrides") == {} and service.get("extension_preferences") == {}
        assert service.get("last_selected_editor") is None
        print("PASS: GUI and pre-GUI preference cleanup; no successor alias; unrelated preferences preserved")

        components = temp / "installed"
        components.mkdir()
        header = bytearray(64)
        header[:6] = b"\x7fELF\x02\x01"
        struct.pack_into("<H", header, 18, 62)
        for old, name in REMOVED.items():
            manifest = {"id": old, "name": name, "version": "0.0.5", "publisher_id": "brunonlinespace"}
            version = components / name / "0.0.5"
            portable = version / "Portable"
            portable.mkdir(parents=True)
            (portable / "main.py").write_text("raise AssertionError('must not execute')\n")
            (portable / "suite-pythoine-component.json").write_text(json.dumps(manifest))
            rejected(lambda: inspect_editor_root(portable), UnknownComponentError)
            # A current-looking archive folder cannot re-label an excluded claim.
            archive = temp / (old + ".zip")
            with zipfile.ZipFile(archive, "w") as z:
                z.writestr("Texdillo-Pad-0.0.5/main.py", "pass\n")
                z.writestr("Texdillo-Pad-0.0.5/suite-pythoine-component.json", json.dumps(manifest))
            rejected(lambda: inspect_editor_zip(archive), InstallError)
            appimage = version / "AppImage" / (name.replace(" ", "-") + "-0.0.5-x86_64.AppImage")
            appimage.parent.mkdir()
            appimage.write_bytes(header)
            rejected(lambda: inspect_appimage(appimage), InstallError)
            appimage_metadata_path(appimage).write_text(json.dumps({"editor_id": old, "name": name, "version": "0.0.5"}))
            rejected(lambda: inspect_appimage(appimage), InstallError)
            recovery = version / "Recovery"
            recovery.mkdir()
            (recovery / "original-source.zip").write_bytes(archive.read_bytes())
            (recovery / "recovery.json").write_text(json.dumps({"schema": 1, "editor_id": old, "name": name, "version": "0.0.5"}))
        assert not discover_editors(components, components, {}, python_executable=sys.executable)
        assert len(list(components.rglob("original-source.zip"))) == len(REMOVED)
        assert len(list(components.rglob("*.AppImage"))) == len(REMOVED)
        assert len(list(components.rglob("main.py"))) == len(REMOVED)
        # Identity-less Lite packages must not fall through to full Beespector.
        lite = components / "Beespector Lite" / "0.0.5" / "Portable"
        (lite / "suite-pythoine-component.json").unlink()
        (lite / "beespector_lite").mkdir()
        rejected(lambda: inspect_editor_root(lite), UnknownComponentError)
        archive = temp / "generic.zip"
        with zipfile.ZipFile(archive, "w") as z:
            z.writestr("generic/main.py", "pass\n")
            z.writestr("generic/beespector_lite/__init__.py", "pass\n")
        rejected(lambda: inspect_editor_zip(archive), InstallError)
        # Full Beespector remains a non-routing Reader and sole fallback.
        from suite_pythoine.routing.silent_dispatch import inspector_fallback_targets, INSPECTOR_FALLBACK_IDS, _dispatch_inspector_fallback
        from suite_pythoine.routing.routing_index import RoutingTarget
        from unittest.mock import patch
        assert INSPECTOR_FALLBACK_IDS == ("beespector",)
        full = baseline["beespector"]
        assert full.kind == "reader" and full.capabilities == ("open",)
        assert bundled_catalog_icon_path("beespector").is_file()
        def target(cid):
            return RoutingTarget(cid, cid, "reader", (), "portable", (sys.executable,), None, None, "0.0.5", ("open",))
        full_target, lite_target = target("beespector"), target("beespector-lite")
        assert inspector_fallback_targets([lite_target, full_target]) == [full_target]
        assert not inspector_fallback_targets([lite_target])
        with patch("suite_pythoine.routing.silent_dispatch._launch", return_value=(True, None)) as launch:
            assert _dispatch_inspector_fallback(temp / "unknown.bin", [lite_target], {}) == (False, None, None)
            launch.assert_not_called()
            assert _dispatch_inspector_fallback(temp / "unknown.bin", [lite_target, full_target], {}) == (True, None, None)
            assert launch.call_args.args[0] == full_target
        preferences = (BUNDLED_CATALOG_PATH.parent / "ui/dialogs/preferences.py").read_text()
        app = (BUNDLED_CATALOG_PATH.parent / "app.py").read_text()
        assert "Beespector Lite" not in preferences and "beespector-lite" not in preferences
        assert "Beespector Lite" not in app and "Beespector/Lite" not in app
        print("PASS: Lite cannot be adopted as full Beespector; full inspection fallback preserved")
        # Replacement can be inspected using its actual declared identity and
        # conventional AppImage filename, with no dependency on the old product.
        manifest = {"id": CURRENT, "name": profile.name, "version": "0.0.5", "publisher_id": "brunonlinespace", "portable_command": ["main.py"]}
        archive = temp / "Texdillo-Pad-0.0.5-source.zip"
        with zipfile.ZipFile(archive, "w") as z:
            z.writestr("Texdillo-Pad-0.0.5-source/main.py", "pass\n")
            z.writestr("Texdillo-Pad-0.0.5-source/suite-pythoine-component.json", json.dumps(manifest))
        info = inspect_editor_zip(archive)
        assert (info.editor_id, info.name, info.version, info.extensions) == (CURRENT, profile.name, "0.0.5", profile.extensions)
        appimage = temp / "Texdillo-Pad-0.0.5-x86_64.AppImage"
        appimage.write_bytes(header)
        info = inspect_appimage(appimage)
        assert (info.editor_id, info.name, info.version, info.extensions) == (CURRENT, profile.name, "0.0.5", profile.extensions)
        print("PASS: excluded Portable, ZIP, AppImage and Recovery discovery/import; existing files untouched; replacement ZIP/AppImage identification")


if __name__ == "__main__":
    run()

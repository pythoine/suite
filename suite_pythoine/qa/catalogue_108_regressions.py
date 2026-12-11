"""1.0.8: brunonlinespace is a trusted, installed-only extension.

All existing catalogue records and unrelated production methods must be preserved.
This test runs without Qt or touching existing installed application storage.
"""
from __future__ import annotations

import ast
from copy import deepcopy
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import zipfile

from suite_pythoine.catalogue.component_catalog import (
    BUNDLED_CATALOG_PATH, ComponentProfile, COMPONENT_PROFILES, load_catalog,
)
from suite_pythoine.install_inspection import inspect_editor_zip
from suite_pythoine.registry import discover_editors
from suite_pythoine.store.store_bridge import trusted_catalogue_projection
from .catalogue_108_compat import app_107_source, store_107_source

ROOT = Path(__file__).resolve().parents[2]
PKG = ROOT / "suite_pythoine"
ID = "brunonlinespace"
ORIGINAL_COMPONENTS_SHA = "adfa7a838fd3e5749169fc5da5401f1f2b987b14eff4da69a2665b0eeb2b711a"
OLD_APP_SHA = "4083218012bafcbc111ce16bd83f3dcc479bfd0baca72de6040af64b78382023"
OLD_STORE_SHA = "ebda2a34fa34be937684c04cf0181059bf6b1cac1f3ce662fb7a90450b79d1a2"


def run_regressions(errors: list[str]) -> None:
    prefix = "1.0.8 installed-only brunonlinespace: "

    def check(ok: bool, reason: str) -> None:
        if not ok:
            errors.append(prefix + reason)

    payload = json.loads(BUNDLED_CATALOG_PATH.read_text(encoding="utf-8"))
    rows = payload["components"]
    check(payload.get("catalog_revision") == 15, "catalogue revision must be exactly 15")
    check(len(rows) == 26 and len({r["id"] for r in rows}) == 26,
          "trusted component IDs must contain original 25 plus one new entry")
    original = [r for r in rows if r["id"] != ID]
    check(hashlib.sha256(json.dumps(original, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
          == ORIGINAL_COMPONENTS_SHA, "one of the original 25 trusted records changed")
    tool = next((r for r in rows if r["id"] == ID), {})
    check(tool.get("name") == ID and tool.get("kind") == "extension"
          and tool.get("publisher_id") == "brunonlinespace" and tool.get("config_subdir") == ID,
          "identity/taxonomy/storage metadata differs from supplied 0.2.2 manifest")
    check(tool.get("repository") == "brunonlinespace/brunonlinespace"
          and tool.get("identity_hints") == [ID]
          and tool.get("appimage_prefixes") == [ID],
          "repository or recognition hints differ from supplied manifest")
    check(tool.get("extensions") == [] and tool.get("capabilities") ==
          {"routing": False, "open": False, "create": False},
          "developer utility unexpectedly gained file-routing or editor capabilities")

    profiles = load_catalog(BUNDLED_CATALOG_PATH)
    check(set(profiles) == set(COMPONENT_PROFILES), "live catalogue differs from bundled catalogue")
    profile = profiles[ID]
    check(profile.kind == "extension" and not profile.is_routable and not profile.can_create
          and not profile.capabilities, "loaded profile changes the utility's capabilities")

    advertised = {r["component_id"] for r in trusted_catalogue_projection()["components"]}
    check(advertised == set(profiles) - {ID},
          "Store publicly advertises the private entry or loses another trusted component")

    # Exercise actual live SuiteWindow catalogue-selection methods without importing Qt.
    live_app = (PKG / "app.py").read_text(encoding="utf-8")
    app_tree = ast.parse(live_app)
    window = next(n for n in app_tree.body if isinstance(n, ast.ClassDef) and n.name == "SuiteWindow")
    names = ("_store_catalog_profiles", "_uninstalled_catalog_profiles")
    methods = []
    for name in names:
        fn = deepcopy(next(n for n in window.body if isinstance(n, ast.FunctionDef) and n.name == name))
        fn.decorator_list = []
        methods.append(fn)
    namespace = {"COMPONENT_PROFILES": COMPONENT_PROFILES, "ComponentProfile": ComponentProfile}
    exec(compile(ast.fix_missing_locations(ast.Module(body=methods, type_ignores=[])),
                 "<catalogue-methods>", "exec"), namespace)
    for installed in ((), (SimpleNamespace(editor_id=ID),)):
        host = SimpleNamespace(components=installed)
        public_store = {p.component_id for p in namespace["_store_catalog_profiles"](host)}
        get_more = {p.component_id for p in namespace["_uninstalled_catalog_profiles"](host)}
        check(ID not in public_store and ID not in get_more, "tool appears in a public catalogue")
        check(public_store == set(profiles) - {ID, "store-pythoine", "suite-pythoine"},
              "Store listing hides another application")
        expected_uninstalled = set(profiles) - {ID, "suite-pythoine"} - {
            entry.editor_id for entry in installed
        }
        check(get_more == expected_uninstalled, "Get More listing unexpectedly changed")

    # Synthetic archive with the same declared ID/capabilities exercises the real
    # inspector/registry and version-page discovery, without bundling the user's tool.
    with TemporaryDirectory(prefix="suite-108-installed-") as tmp:
        temp = Path(tmp)
        archive = temp / "brunonlinespace-0.2.2-source.zip"
        source = {
            "id": ID, "name": ID, "version": "0.2.2", "component_kind": "extension",
            "publisher_id": "brunonlinespace", "publisher": "brunonlinespace",
            "portable_command": ["main.py"],
            "icon": "brunonlinespace/assets/brunonlinespace.png",
            "capabilities": {"routing": False, "open": False, "create": False},
        }
        files = {
            "main.py": b"print('test-only')\n",
            "suite-pythoine-component.json": json.dumps(source).encode(),
            "brunonlinespace/assets/brunonlinespace.png": b"test-icon",
        }
        with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as z:
            for name, data in files.items():
                z.writestr("brunonlinespace-0.2.2/" + name, data)
        inspection = inspect_editor_zip(archive)
        check(inspection.editor_id == ID and inspection.version == "0.2.2"
              and inspection.component_kind == "extension",
              "supported source ZIP is not recognized under the trusted ID")
        root = temp / "managed"
        portable = root / ID / "0.2.2" / "Portable"
        for name, data in files.items():
            dest = portable / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
        installed = discover_editors(root, root, {}, python_executable="python3")
        found = next((entry for entry in installed if entry.editor_id == ID), None)
        check(found is not None and found.component_kind == "extension"
              and len(found.versions) == 1 and found.versions[0].has_portable
              and found.versions[0].version == "0.2.2",
              "installed extension does not retain its own version record/App Page identity")
        check(found is not None and found.icon is not None and found.icon.name == "brunonlinespace.png",
              "installed app does not retain its declared source icon")

    # Exact reverse transforms prove only two public-listing predicates and
    # the Store advertisement projection were changed in production Python.
    try:
        check(hashlib.sha256(app_107_source(live_app).encode()).hexdigest() == OLD_APP_SHA,
              "app.py changed outside the two permitted catalogue list predicates")
        bridge = (PKG / "store/store_bridge.py").read_text(encoding="utf-8")
        check(hashlib.sha256(store_107_source(bridge).encode()).hexdigest() == OLD_STORE_SHA,
              "Store bridge changed outside the installed-only advertisement exclusion")
    except AssertionError as exc:
        check(False, "visibility change is not exactly reversible: " + str(exc))
    old_readme = (ROOT / "README.md").read_text(encoding="utf-8").replace(
        "**Current release:** `1.0.8`", "**Current release:** `1.0.7`", 1)
    check(hashlib.sha256(old_readme.encode()).hexdigest() ==
          "957534a9e9631603f877ac193161711c91bf9d0810cde47ca1a90495d33e86cd",
          "root README changed outside Current release")
    if not any(error.startswith(prefix) for error in errors):
        print("PASS: 1.0.8 trusted installed-only extension; real inspector/registry;"
              " hidden public lists; exact application/Store preservation")

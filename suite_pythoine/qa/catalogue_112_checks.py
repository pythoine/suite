"""Narrow branding, PNG and catalogue transition regression gate."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import zipfile
import zlib

from suite_pythoine.catalogue.component_catalog import (
    BUNDLED_CATALOG_PATH, BUNDLED_CATALOG_ICON_DIR, bundled_catalog_icon_path,
    load_catalog, reload_catalog, COMPONENT_PROFILES,
)
from suite_pythoine.appimage_inspection import inspect_appimage
from suite_pythoine.install_inspection import inspect_editor_zip
from suite_pythoine.registry import inspect_editor_root
from suite_pythoine.versioning import appimage_metadata_path
from suite_pythoine.store.store_content import publish_trusted_repository_snapshot

RENAMES = {"crawlindo": ("qrawlina", "Qrawlina"), "youlindo": ("youlina", "Youlina"),
           "sbookypad": ("sbooqydoo", "Sbooqydoo"), "kapitulindo": ("qapytupad", "QapytuPad")}
EXPECTED_REPOS = {
    "suite-pythoine": "pythoine/suite", "store-pythoine": "pythoine/store",
    "texdillopad": "pythoine/texdillo-pad", "linspectacles": "linspectacles/linspectacles-hub",
    **{cid: "pythoine/" + cid for cid in (
        "maqaronypad", "nuxpad", "riqatonypad", "sheepy-pad", "timblee-pad", "jsts-pad", "beespector",
        "qapytupad", "portapad", "maqaronydesk", "riqatonydesk", "python-lair", "qrawlina", "youlina",
        "sbooqydoo", "gitten", "brunonlinespace")},
}


def check_png(path: Path) -> None:
    # Check actual PNG container integrity without introducing a runtime dependency.
    assert path.suffix == ".png" and not path.is_symlink()
    data = path.read_bytes()
    assert data.startswith(b"\x89PNG\r\n\x1a\n")
    pos, chunks, compressed = 8, [], []
    while pos < len(data):
        size, kind = struct.unpack_from(">I4s", data, pos)
        end = pos + 12 + size
        assert end <= len(data)
        body = data[pos + 8:end - 4]
        assert zlib.crc32(kind + body) == struct.unpack_from(">I", data, end - 4)[0]
        chunks.append(kind)
        if kind == b"IHDR":
            width, height = struct.unpack_from(">II", body)
            assert width > 0 and height > 0
        if kind == b"IDAT":
            compressed.append(body)
        pos = end
    assert chunks[0] == b"IHDR" and chunks[-1] == b"IEND" and compressed
    assert zlib.decompress(b"".join(compressed))


def run() -> None:
    baseline = load_catalog(BUNDLED_CATALOG_PATH)
    assert set(baseline) == set(EXPECTED_REPOS)
    assert {cid: x.repository for cid, x in baseline.items()} == EXPECTED_REPOS
    assert all(x.publisher_id == "brunonlinespace" for x in baseline.values())
    assert baseline["nuxpad"].name == "Nuxpad" and baseline["portapad"].name == "PortaPad"
    assert len(list(BUNDLED_CATALOG_ICON_DIR.iterdir())) == 20
    for cid in baseline:
        path = bundled_catalog_icon_path(cid)
        assert path is not None, cid
        check_png(path)
    assert all(p.suffix == ".png" for p in BUNDLED_CATALOG_ICON_DIR.iterdir())
    assert not any(bundled_catalog_icon_path(old) for old in RENAMES)
    # Check the exact approved README and the otherwise unchanged AppImage inspector.
    root = BUNDLED_CATALOG_PATH.parent.parent
    assert hashlib.sha256((root / "README.md").read_bytes().replace(b"**Current release:** `1.1.3`", b"**Current release:** `1.1.2`", 1)).hexdigest() == "bdcde19c250fe5be14e24155b28fd9417cdd971c6d47bd0fa2f6162db1301b47"
    old_inspector = (BUNDLED_CATALOG_PATH.parent / "appimage_inspection.py").read_text().replace(
        "import canonical_display_name, is_removed_component", "import is_removed_component").replace(
        "name=canonical_display_name(editor_id, name),", "name=name,")
    assert hashlib.sha256(old_inspector.encode()).hexdigest() == "0868ffa47b702aadc6ae4c3744a44d5ce4cce3968952b353ed95bac22bf86bf0"
    with TemporaryDirectory() as tmp:
        temp = Path(tmp)
        payload = json.loads(BUNDLED_CATALOG_PATH.read_text())
        payload["catalog_revision"] = 999
        for row in payload["components"]:
            cid = row["id"]
            for old, (new, name) in RENAMES.items():
                if cid == new:
                    row.update(id=old, name=old.title(), repository="brunonlinespace/" + old)
            if cid == "nuxpad": row.update(name="Nuxpad 2", repository="brunonlinespace/nuxpad")
            if cid == "portapad": row.update(name="Portapad", repository="brunonlinespace/portapad")
            if cid == "suite-pythoine": row["repository"] = "suite-pythoine/suite-pythoine"
            if cid == "store-pythoine": row["repository"] = "brunonlinespace/store-pythoine"
        cache = temp / "components.json"
        cache.write_text(json.dumps(payload))
        try:
            reload_catalog(cache)
            assert COMPONENT_PROFILES == baseline
        finally:
            reload_catalog(BUNDLED_CATALOG_PATH)
        snapshot = json.loads(publish_trusted_repository_snapshot(suite_version="1.1.3").read_text())
        assert {x["id"]: x["repository"] for x in snapshot["components"]} == EXPECTED_REPOS
        header = bytearray(64)
        header[:6] = b"\x7fELF\x02\x01"
        struct.pack_into("<H", header, 18, 62)
        for cid, declared_name in [*RENAMES.values(), ("nuxpad", "Nuxpad 2"), ("portapad", "Portapad")]:
            profile = baseline[cid]
            manifest = {"id": cid, "name": declared_name, "version": "0.0.5", "publisher_id": "brunonlinespace", "portable_command": ["main.py"]}
            folder = temp / cid
            folder.mkdir()
            (folder / "main.py").write_text("pass\n")
            (folder / "suite-pythoine-component.json").write_text(json.dumps(manifest))
            assert inspect_editor_root(folder).name == profile.name
            archive = temp / (cid + ".zip")
            with zipfile.ZipFile(archive, "w") as z:
                z.writestr(cid + "-0.0.5/main.py", "pass\n")
                z.writestr(cid + "-0.0.5/suite-pythoine-component.json", json.dumps(manifest))
            info = inspect_editor_zip(archive)
            assert (info.editor_id, info.name, info.extensions) == (cid, profile.name, profile.extensions)
            appimage = temp / (declared_name.replace(" ", "-") + "-0.0.5-x86_64.AppImage")
            appimage.write_bytes(header)
            appimage_metadata_path(appimage).write_text(json.dumps({"editor_id": cid, "name": declared_name, "version": "0.0.5"}))
            info = inspect_appimage(appimage)
            assert (info.editor_id, info.name, info.extensions) == (cid, profile.name, profile.extensions)
    app = (BUNDLED_CATALOG_PATH.parent / "app.py").read_text()
    assert '("Ctrl+Shift+Y", "youlina"), ("Ctrl+Shift+C", "qrawlina")' in app
    assert 'https://github.com/pythoine/suite' in app
    print("PASS: 21 identities and valid PNGs, exact README, repository snapshot, cache, ZIP/Portable/AppImage branding and retained shortcuts")

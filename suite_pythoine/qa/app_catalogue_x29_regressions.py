"""x2.9: narrowly approved App Page control and repository corrections."""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path
from .app_page_x29_compat import x28_application_source, X28_LABEL, X29_LABEL, X29_PORTABLE, X29_APPIMAGE

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "suite_pythoine"
APP_X28_SHA256 = "72a7ed7a366a2b0cbb08682b15fbdd19e0ed4874c1874adaa3b54931eee343c5"
README_SHA256 = "4b82d6cb027b622ec34c2e0778a83eafbbf86300fb403efdab759fe9ff162377"
EXPECTED_REPOSITORIES = {
    "nuxpad": "brunonlinespace/nuxpad",
    "linspectacles": "linspectacles/linspectacles-hub",
}
PRIOR_REPOSITORIES = {"nuxpad": "brunonlinespace/nuxpad.py", "linspectacles": "linspectacles"}
NON_REPO_SHA256 = "20ec8ae0cd3ee5fe38b0fbf2b0cc452de90e3bf78b18881989f8f005c1fa21f5"


def run_regressions(errors: list[str]) -> None:
    def check(condition: bool, issue: str) -> None:
        if not condition:
            errors.append("x2.9 focused App Page/catalogue correction: " + issue)

    page = (PACKAGE / "ui/pages/application.py").read_text(encoding="utf8")
    try:
        prior = x28_application_source(page)
        check(hashlib.sha256(prior.encode()).hexdigest() == APP_X28_SHA256,
              "App Page has an unauthorized change outside the three controls")
    except AssertionError as exc:
        check(False, "requested App Page change missing or duplicated: " + str(exc))
    check(page.count(X29_LABEL) == 1 and X28_LABEL not in page,
          "editor action label/callback differs from approved launch-only relabel")
    check('("Open File…", lambda: self.open_with_editor_prompt(editor), editor.available, "")' in page,
          "existing editor Open File action was changed")
    check(page.count(X29_PORTABLE) == 1 and page.count(X29_APPIMAGE) == 1,
          "Portable/AppImage Current Version rows are no longer Launch-only")
    check(page.count('add_runtime_row("Recovery", "Available" if has_recovery else "Unavailable", (restore,))') == 1,
          "Recovery Restore Portable action modified")
    check('"Open Folder"' not in page, "redundant current-version folder action remains")
    hist = (PACKAGE / "ui/pages/version_history_page.py").read_text(encoding="utf8")
    check('QPushButton("Open Portable Folder")' in hist and
          'QPushButton("Open AppImage Folder")' in hist,
          "Version History's Portable/AppImage folder actions were removed")

    data = json.loads((PACKAGE / "components.json").read_text(encoding="utf8"))
    check(data.get("catalog_revision", -1) >= 14, "catalogue revision regressed below the approved Suite repository move")
    entries = [row for row in data.get("components", []) if row.get("id") != "brunonlinespace"]  # Original x2.9 identities.
    check(len(entries) == 25 and len({r.get('id') for r in entries}) == 25,
          "catalogue identity set has changed")
    current = {row["id"]: row for row in entries}
    for ident, expected in EXPECTED_REPOSITORIES.items():
        check(current.get(ident, {}).get("repository") == expected,
              f"incorrect authorized GitHub repository for {ident}")
    old = []
    for row in entries:
        copy = dict(row)
        if row.get('id') in PRIOR_REPOSITORIES:
            copy['repository'] = PRIOR_REPOSITORIES[row['id']]
        old.append(copy)
    # Identical component records except the two approved repository strings.
    check(hashlib.sha256(json.dumps([{
        k:v for k,v in r.items() if k != 'repository'
    } for r in entries], sort_keys=True, separators=(',', ':')).encode()).hexdigest() == NON_REPO_SHA256,
          "non-repository component metadata changed")
    check(len(old) == len(entries), "catalogue reconstruction failed")
    from suite_pythoine.catalogue.component_catalog import load_catalog, BUNDLED_CATALOG_PATH
    from suite_pythoine.store.store_bridge import trusted_catalogue_projection
    loaded = load_catalog(BUNDLED_CATALOG_PATH)
    projected = {row['component_id']: row.get('repository')
                 for row in trusted_catalogue_projection()['components']}
    for ident, repo in EXPECTED_REPOSITORIES.items():
        check(loaded[ident].repository == repo, "catalogue loader disagrees for " + ident)
        check(projected.get(ident) == repo, "Store authorization projection disagrees for " + ident)
    check(hashlib.sha256((ROOT / "README.md").read_bytes()).hexdigest() == README_SHA256,
          "locked GitHub README changed")
    if not any(e.startswith('x2.9 focused App Page/catalogue correction:') for e in errors):
        print("PASS: x2.9 exact UI action changes, revised catalogue, preserved README")

"""Suite Pythoine 1.1.8 — exact-scope sidebar and theme-name QA."""
from __future__ import annotations
import ast
import hashlib
import json
from pathlib import Path
from suite_pythoine import __version__
from suite_pythoine.qa.atlas_115_release import (
    verify_manifest, verify_ui, digest, FROZEN, IMAGE_COUNT, IMAGE_SHA256,
    README_BASE_SHA256,
)
from suite_pythoine.qa.atlas_116_release import verify_view_menu
ROOT=Path(__file__).resolve().parents[2]
PKG=ROOT/'suite_pythoine'
PARENT_APP_SHA='2a8a38798350ae31d0517ec7756e30673a6b34ccd71ea6688f984b71121df905'
PARENT_117_QA_SHA='71d4424c1dcd6e70f4c702e2460c31b60c4aff50890f4c42d081e5efb1243872'
HEADER='        library_heading = QLabel("APPLICATION LIBRARY")\n        library_font = library_heading.font()\n        library_font.setBold(True)\n        library_font.setPointSize(max(8, library_font.pointSize() - 2))\n        library_heading.setFont(library_font)\n        layout.addWidget(library_heading)\n'
REPLACEMENTS={
    'for value, label in (("light", "Light"), ("dark", "Dark"), ("system", "System")):' :
    'for value, label in (("light", "Pythoine Light"), ("dark", "Pythoine Dark"), ("system", "System")):',
    'label = "System" if theme == "system" else theme.title()':
    'label = "System" if theme == "system" else f"Pythoine {theme.title()}"',
    '("App Theme — Light", self.theme_actions["light"])':
    '("App Theme — Pythoine Light", self.theme_actions["light"])',
    '("App Theme — Dark", self.theme_actions["dark"])':
    '("App Theme — Pythoine Dark", self.theme_actions["dark"])',
}

def run():
    assert __version__=='1.1.8'
    assert json.loads((ROOT/'suite-pythoine.json').read_text(encoding='utf-8'))['version']=='1.1.8'
    readme=(ROOT/'README.md').read_bytes()
    assert readme.count(b'**Current release:** `1.1.8`')==1
    original_readme=readme.replace(b'**Current release:** `1.1.8`',b'**Current release:** `1.1.3`',1)
    assert hashlib.sha256(original_readme).hexdigest()==README_BASE_SHA256
    verify_manifest()
    for path,sha in FROZEN.items():
        assert digest(ROOT/path)==sha,path
    images={p.relative_to(ROOT).as_posix():digest(p) for p in ROOT.rglob('*')
        if p.is_file() and p.suffix.lower() in ('.png','.jpg','.jpeg','.webp','.svg','.ico')}
    assert len(images)==IMAGE_COUNT
    fingerprint=''.join(f'{key}={value}\n' for key,value in sorted(images.items())).encode()
    assert hashlib.sha256(fingerprint).hexdigest()==IMAGE_SHA256
    verify_ui()
    verify_view_menu()
    text=(PKG/'app.py').read_text(encoding='utf-8')
    assert 'APPLICATION LIBRARY' not in text
    assert 'layout.addWidget(self.editor_list, 1)' in text
    assert 'self.editor_list.itemClicked.connect(self._sidebar_clicked)' in text
    for before,after in REPLACEMENTS.items():
        assert before not in text and text.count(after)==1,after
        text=text.replace(after,before,1)
    text=text.replace('        layout.addWidget(self.editor_list, 1)',
                      HEADER+'        layout.addWidget(self.editor_list, 1)',1)
    assert hashlib.sha256(text.encode()).hexdigest()==PARENT_APP_SHA
    historical=PKG/'qa/atlas_117_release.py'
    assert digest(historical)==PARENT_117_QA_SHA
    ast.parse((PKG/'app.py').read_text(encoding='utf-8'))
    print('PASS Suite 1.1.8: exact UI label modifications, version identity, menu order')
    print('PASS Suite 1.1.8: unchanged sidebar tree, theme IDs, preserved engines and 29 artworks')
    print('PASS Suite 1.1.8: full source-manifest equality')
    print('NOTE: live Qt / KDE visual acceptance not performed')

if __name__=='__main__':
    run()

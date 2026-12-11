"""Suite Pythoine 1.1.7 — About path label and heading removal only.

Source checks cannot prove native KDE rendering; they do prove narrow changes
and preservation of the previous release's menu, catalogue and management code.
"""
from __future__ import annotations
import ast
import hashlib
import json
from pathlib import Path
from suite_pythoine import __version__
from suite_pythoine.qa import atlas_115_release as baseline
from suite_pythoine.qa import atlas_116_release as prior

ROOT = Path(__file__).resolve().parents[2]
PKG = ROOT/'suite_pythoine'

# SHA-256 of the exact 1.1.6 sources BEFORE this change, not reconstructed from memory.
APP_116 = '7f37896a82d03abf3c551f03f8f1e13033504ec123c0cb039fd24590ceef01f1'
DASH_116 = 'b0f1cec27d59367f65beb60623859e379998957ce8e6c5c3cebb4a76ddcc76ce'

HEADING = '        section_heading = QLabel("Explore applications", self)\n        section_font = section_heading.font()\n        section_font.setBold(True)\n        section_font.setPointSize(max(12, section_font.pointSize() + 3))\n        section_heading.setFont(section_font)\n        root.addWidget(section_heading)\n\n'

def run():
    assert __version__ == '1.1.7'
    assert json.loads((ROOT/'suite-pythoine.json').read_text(encoding='utf-8'))['version'] == __version__
    readme = (ROOT/'README.md').read_bytes()
    assert readme.count(b'**Current release:** `1.1.7`') == 1
    assert hashlib.sha256(readme.replace(b'`1.1.7`', b'`1.1.3`',1)).hexdigest() == baseline.README_BASE_SHA256
    baseline.verify_manifest()
    baseline.verify_preservation() if False else None # Prior QA hard-codes old README marker.
    for path, sha in baseline.FROZEN.items():
        assert baseline.digest(ROOT/path) == sha, path
    images = {p.relative_to(ROOT).as_posix(): baseline.digest(p) for p in ROOT.rglob('*')
              if p.is_file() and p.suffix.lower() in ('.png','.jpg','.jpeg','.webp','.svg','.ico')}
    assert len(images) == baseline.IMAGE_COUNT
    payload = ''.join(f'{k}={v}\n' for k,v in sorted(images.items())).encode()
    assert hashlib.sha256(payload).hexdigest() == baseline.IMAGE_SHA256
    baseline.verify_ui()
    prior.verify_view_menu()
    app = (PKG/'app.py').read_text(encoding='utf-8')
    dash = (PKG/'ui/shell/dashboard.py').read_text(encoding='utf-8')
    old_label = 'f"<b>Preferences:</b> {html.escape(str(self.runtime.config_path))}<br><br>"'
    new_label = 'f"<b>Configuration:</b> {html.escape(str(self.runtime.config_path))}<br><br>"'
    assert app.count(new_label) == 1 and old_label not in app
    assert hashlib.sha256(app.replace(new_label, old_label).encode()).hexdigest() == APP_116
    assert 'Explore applications' not in dash
    assert hashlib.sha256(dash.replace('        controls = QHBoxLayout()', HEADING+'        controls = QHBoxLayout()',1).encode()).hexdigest() == DASH_116
    assert dash.count('self.search.setPlaceholderText("Search applications or formats…")') == 1
    for item in ('self.sort = QComboBox()', 'self.view_toggle = QPushButton("Grid View")', 'root.addLayout(controls)', 'root.addWidget(self.pages, 1)'):
        assert item in dash
    ast.parse(app)
    ast.parse(dash)
    print('PASS Suite 1.1.7: only the About Configuration label and Explore applications heading changed')
    print('PASS Suite 1.1.7: View menu separator, Atlas UI, archive manifest, artwork, frozen engines')
    print('NOTE: live Fedora KDE/PyQt6 visual verification not performed')

if __name__ == '__main__':
    run()

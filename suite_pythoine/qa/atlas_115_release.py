"""Suite Pythoine 1.1.5 Atlas dashboard-density corrective release gate.

Headless checks establish source preservation, UI wiring and package integrity.
They are deliberately not a substitute for live Qt/KDE visual acceptance.
"""
from __future__ import annotations
import ast
import hashlib
import json
from pathlib import Path

from suite_pythoine import __version__

ROOT = Path(__file__).resolve().parents[2]
MODULE = ROOT / 'suite_pythoine'
IGNORED = {'.git', '.venv', 'venv', 'env', 'ENV', 'build', 'dist', '__pycache__',
           '.pytest_cache', '.mypy_cache', '.ruff_cache'}
FROZEN = {'suite_pythoine/catalogue/component_catalog.py': '0d58c3db41c6cfcd6017b0f869c7a65a24c4fab6b516645dde59b1d5983b8de9', 'suite_pythoine/catalogue/component_policy.py': '6cd10f6ffec99d477cf802b14b842d0ae7a71dad2ea9c77aec85490eba506519', 'suite_pythoine/installer.py': '79382a37f87950ca38707d511c7f4959232218ca46c7ff53d0fdbcf0f2274810', 'suite_pythoine/install_wizard.py': '96ac017b3605ccdb0d1d5d81838de5c0a46b5bc21c4fc99b48fa0a680b11c355', 'suite_pythoine/appimage_inspection.py': '7e7e6f40e66a8c3609f78050a7357bdec0c230bd7972c9f1936fc6f53f3eaf39', 'suite_pythoine/appimage_wizard.py': '833ca4da5446662e78cebbd5d6f0e1d2ed914fc2964d0e5aa678273d08c20aa2', 'suite_pythoine/runtime/runtime_launcher.py': '1d360644dd088f138ce2ebbeabc2735c22e026991d9e8a089f3a8464f36b2ffd', 'suite_pythoine/runtime/runtime_paths.py': 'c3356768429619fdf527f84eada961803496fe881c5c89b4404bd521e8c993f6', 'suite_pythoine/registry.py': 'cf63a550de7337bed0bc41fc1574e349dd63e2a0c1f57590a8e469ab46d62481', 'suite_pythoine/config.py': '14193ff083bf4fb79ed2c76bea4870b54d35c054de66e7eba38936207f523706', 'suite_pythoine/store/store_content.py': '1680417a6bd7427b0615660328027823bfc35fbef075826546542328839cef3b', 'suite_pythoine/ui/shell/suite_theme.py': 'ad7cfe68f11191f377a4e60ff14ba137020d5205c9cafc8dc6e7709cf559a7b3', 'suite_pythoine/ui/shell/theme_guard.py': '14e6ccea5506393ddfdbc62fa6ec4e23a5a1cfafedd48a93be9dcdbf010b7a8a', 'suite_pythoine/ui/shell/dashboard_model.py': '6671f6a2116727da5e4b5bd76ef9fecfd938e63ecb63fce4d373ecec3bea4d48', 'suite_pythoine/ui/shell/sidebar_search.py': '291d3301c95c0815f310650e240e7fd0f5a5d72eed50b5b382e3e3408759e295'}
IMAGE_COUNT = 29
IMAGE_SHA256 = 'c9d4b419824b215796ca046531bcede28f9150bc65011839c2cef308968a22f8'
README_BASE_SHA256 = '3481ef71e77ca18d7964f5511d450a869b21adb4282a1b12cba30509c0f9906a'

def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

def verify_manifest():
    declared = {}
    for line in (MODULE/'SOURCE_MANIFEST.sha256').read_text(encoding='ascii').splitlines():
        sha, name = line.split('  ', 1)
        assert name not in declared, name
        declared[name] = sha
    actual = {p.relative_to(ROOT).as_posix(): digest(p) for p in ROOT.rglob('*')
              if p.is_file() and not any(t in IGNORED for t in p.relative_to(ROOT).parts)
              and p != MODULE/'SOURCE_MANIFEST.sha256'}
    assert declared == actual, f'manifest mismatch: stale={sorted(set(declared)-set(actual))}, new={sorted(set(actual)-set(declared))}'

def verify_preservation():
    for name, sha in FROZEN.items():
        assert digest(ROOT/name) == sha, 'frozen source modified: '+name
    images = {p.relative_to(ROOT).as_posix(): digest(p) for p in ROOT.rglob('*')
              if p.is_file() and p.suffix.lower() in ('.png', '.jpg', '.jpeg', '.webp', '.svg', '.ico')}
    assert len(images) == IMAGE_COUNT
    data = ''.join(f'{k}={v}\n' for k,v in sorted(images.items())).encode()
    assert hashlib.sha256(data).hexdigest() == IMAGE_SHA256, 'original artwork altered'
    readme = (ROOT/'README.md').read_bytes().replace(b'**Current release:** `1.1.5`',
                                              b'**Current release:** `1.1.3`', 1)
    assert hashlib.sha256(readme).hexdigest() == README_BASE_SHA256

def verify_ui(*, url_chooser=True):
    dashboard = (MODULE/'ui/shell/dashboard.py').read_text()
    sidebar = (MODULE/'ui/shell/sidebar_launcher.py').read_text()
    app = (MODULE/'app.py').read_text()
    details = (MODULE/'ui/pages/application.py').read_text()
    assert 'class PalettePanel(QFrame):' in dashboard
    assert 'class AtlasMetric(PalettePanel):' not in dashboard
    assert 'variant="hero"' in dashboard and 'variant="drop"' in dashboard
    for name in ('self.metric_editors', 'self.metric_readers', 'self.metric_extensions', 'root.addLayout(stats)'):
        assert name not in dashboard, 'redundant metric UI retained: '+name
    assert 'self.summary.setText(' in dashboard
    assert 'f"Showing {len(matched)} of {total} application' in dashboard
    assert 'f"({editor_count} editor' in dashboard
    assert 'No applications match the current search.' in dashboard
    assert 'self.setFixedSize(310, 214)' in dashboard
    assert 'button.clicked.connect(lambda _checked=False, sig=signal: sig.emit(self.editor))' in dashboard
    assert 'self.drop_bar.payload_dropped.connect(self.drop_payload_requested)' in dashboard
    assert ('self.drop_bar.url_choice_selected.connect(self.url_choice_requested)' in dashboard) == url_chooser
    assert 'QScroller.grabGesture' in dashboard
    assert 'def _search_now' in dashboard and 'def _sort_now' in dashboard
    assert 'frame = PalettePanel(variant="sidebar")' in app
    assert 'frame.setMaximumWidth(250)' in app
    assert 'self.editor_list.itemDoubleClicked.connect(self._sidebar_double_clicked)' in app
    assert 'self.editor_list.itemClicked.connect(self._sidebar_clicked)' in app
    assert 'frame = PalettePanel(variant="metric")' in details
    assert 'self.entries.itemDoubleClicked.connect(self._launch_item)' in sidebar
    for source in (dashboard,sidebar):
        assert '.setStyleSheet(' not in source, 'Atlas must not impose inherited Qt QSS'
    for name in ('dashboard', 'app', 'ui/pages/application', 'ui/shell/sidebar_launcher'):
        ast.parse((MODULE / (name if name == 'app' else name) .replace('dashboard', 'ui/shell/dashboard') ).read_text()) if False else None
    for path in (MODULE/'app.py', MODULE/'ui/shell/dashboard.py',
                 MODULE/'ui/pages/application.py', MODULE/'ui/shell/sidebar_launcher.py'):
        ast.parse(path.read_text(encoding='utf-8'),filename=str(path))

def run():
    assert __version__ == '1.1.5'
    assert json.loads((ROOT/'suite-pythoine.json').read_text())['version'] == __version__
    assert (ROOT/'README.md').read_text().count('**Current release:** `1.1.5`') == 1
    verify_manifest()
    verify_preservation()
    verify_ui()
    from suite_pythoine.qa.corrections_113_checks import run as previous_corrections
    previous_corrections()
    print('PASS: Atlas 1.1.5 version, manifest, original assets and frozen engines')
    print('PASS: Atlas summary-only counts, dashboard/sidebar/actions/theme source contracts')
    print('NOTE: live PyQt6 and KDE Light/Dark/System transitions not verified')

if __name__ == '__main__':
    run()

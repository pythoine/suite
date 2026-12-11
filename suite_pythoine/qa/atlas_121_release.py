"""Suite Pythoine 1.2.1 — native-colour status correction.

Executes the actual status-rendering code without Qt. This is a source gate,
not a claim of live Fedora visual acceptance.
"""
from __future__ import annotations
import ast
import hashlib
import html
import json
from pathlib import Path
from suite_pythoine import __version__
from suite_pythoine.qa import atlas_115_release as atlas
from suite_pythoine.qa.atlas_116_release import verify_view_menu
from suite_pythoine.qa.atlas_119_release import _dynamic_launch_test

ROOT=Path(__file__).resolve().parents[2]
PKG=ROOT/'suite_pythoine'
PARENT_APP_SHA='3ae9d6ec4d2b4731466f9e59290f800bc20b2efd26209833e7b285bc1d3f8aca'
ORIGINAL_METHOD='    def _refresh_sidebar_status(self) -> None:\n        """Contrast-aware orange status text; only this sidebar label is styled."""\n        app = QApplication.instance()\n        palette = app.palette() if app is not None else self.status.palette()\n        dark_background = palette.color(QPalette.ColorRole.Window).lightness() < 128\n        label_colour, message_colour = (\n            ("#D7954E", "#FFC180") if dark_background\n            else ("#914309", "#783400")\n        )\n        message = str(self._sidebar_status_message)\n        self.status.setText(\n            f\'<span style="color:{label_colour};font-weight:600">Status:</span> \'\n            f\'<span style="color:{message_colour}">{html.escape(message)}</span>\'\n        )\n        self.status.setAccessibleName(f"Status: {message}")\n'
REPLACEMENT_METHOD='    def _refresh_sidebar_status(self) -> None:\n        """Use the theme\'s normal text colour, retaining the smaller status font."""\n        message = str(self._sidebar_status_message)\n        self.status.setText(f"<b>Status:</b> {html.escape(message)}")\n        self.status.setAccessibleName(f"Status: {message}")\n'

def check_actual_status(tree):
    cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='SuiteWindow')
    methods=[n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name in {'_refresh_sidebar_status','_status'}]
    assert len(methods)==2
    ns={'html':html}
    exec(compile(ast.fix_missing_locations(ast.Module(body=methods,type_ignores=[])), '<real-status-methods>','exec'),ns)
    class Label:
        def __init__(self): self.text='';self.accessible=''
        def setText(self,t): self.text=t
        def setAccessibleName(self,n): self.accessible=n
    class Bar:
        def __init__(self): self.events=[]
        def showMessage(self,*a):self.events.append(a)
    class Instance:
        _refresh_sidebar_status=ns['_refresh_sidebar_status']
        _status=ns['_status']
        def __init__(self):self.status=Label();self._sidebar_status_message='Ready.';self.bar=Bar()
        def statusBar(self):return self.bar
    w=Instance()
    message='Found 7 editors, 3 readers & 7 extensions <ok>. 🍊'
    w._status(message)
    assert w.status.text == '<b>Status:</b> '+html.escape(message)
    assert w.status.accessible == 'Status: '+message
    assert w.bar.events == [(message,8000)]
    assert 'style=' not in w.status.text and 'color:' not in w.status.text
    w._refresh_sidebar_status()
    assert w.status.text == '<b>Status:</b> '+html.escape(message)
    assert w.bar.events == [(message,8000)]

def run():
    assert __version__=='1.2.1'
    assert json.loads((ROOT/'suite-pythoine.json').read_text(encoding='utf-8'))['version']=='1.2.1'
    readme=(ROOT/'README.md').read_bytes()
    assert readme.count(b'**Current release:** `1.2.1`')==1
    assert hashlib.sha256(readme.replace(b'`1.2.1`',b'`1.1.3`',1)).hexdigest()==atlas.README_BASE_SHA256
    atlas.verify_manifest()
    atlas.verify_ui()
    verify_view_menu()
    for name,sha in atlas.FROZEN.items():
        if name != 'suite_pythoine/ui/shell/theme_guard.py':
            assert atlas.digest(ROOT/name)==sha,name
    assert atlas.digest(PKG/'ui/shell/theme_guard.py')=='95e544df5a817b340a960800fafb809c75bd19b55edf0168ae96508df64456d0'
    images={p.relative_to(ROOT).as_posix():atlas.digest(p) for p in ROOT.rglob('*') if p.is_file() and p.suffix.lower() in ('.png','.jpg','.jpeg','.webp','.svg','.ico')}
    assert len(images)==atlas.IMAGE_COUNT
    fingerprint=''.join(f'{k}={v}\n' for k,v in sorted(images.items())).encode()
    assert hashlib.sha256(fingerprint).hexdigest()==atlas.IMAGE_SHA256
    source=(PKG/'app.py').read_text(encoding='utf-8')
    assert source.count(REPLACEMENT_METHOD)==1
    assert hashlib.sha256(source.replace(REPLACEMENT_METHOD,ORIGINAL_METHOD,1).encode()).hexdigest()==PARENT_APP_SHA
    assert 'self.status.setTextFormat(Qt.TextFormat.RichText)' in source
    assert 'status_font.setPointSizeF(max(8.0, status_font.pointSizeF() - 1.0))' in source
    assert (PKG/'ui/shell/theme_guard.py').read_text().count('window._refresh_sidebar_status()')==1
    tree=ast.parse(source)
    _dynamic_launch_test(tree)
    check_actual_status(tree)
    print('PASS Suite 1.2.1: inherited status text colour; 1.2.0 typography and original message maintained')
    print('PASS Suite 1.2.1: source manifest, 29 original images, protected engines, contextual launch and View menu')
    print('NOTE: native Qt/KDE visual acceptance not executed')

if __name__=='__main__':run()

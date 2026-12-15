"""Cumulative active ZIP contract regression tests; not a provenance guarantee."""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import zipfile
from unittest.mock import patch

from suite_pythoine import __version__
from suite_pythoine.installer import InstallError, import_zip
from suite_pythoine.install_inspection import inspect_editor_zip
from suite_pythoine.recovery import install_portable_with_recovery, restore_portable_from_recovery
from suite_pythoine.zip_acceptance import validate_application_zip, DEFERRED
from suite_pythoine.catalogue.zip_package_directories import EXPECTED_PACKAGE_DIRECTORIES
from suite_pythoine.registry import builtin_profiles
from suite_pythoine.qa.atlas_115_release import ROOT, verify_manifest, verify_ui
from suite_pythoine.qa.atlas_122_release import check_card_events
from suite_pythoine.qa.catalogue_112_checks import check_png
from suite_pythoine.catalogue.component_catalog import bundled_catalog_icon_path
from suite_pythoine.store.store_bridge import inspect_package


def fixture():
    return {'main.py': b'raise AssertionError("Must not execute during validation")\n',
        'README.md': b'# Nuxpad\n\nCurrent release: **2.4.0**\n',
        'suite-pythoine-component.json': json.dumps({'id':'nuxpad','publisher_id':'brunonlinespace','component_kind':'editor','version':'2.4.0','portable_command':['main.py']}).encode(),
        'nuxpad2/__init__.py': b'APP_VERSION = "2.4.0"\n',
        'nuxpad2/LICENSE': (ROOT/'LICENSE').read_bytes(),
        'nuxpad2/requirements.txt': b'PyQt6\n'}


def archive(path, files, wrapper='', compression=zipfile.ZIP_DEFLATED):
    with zipfile.ZipFile(path, 'w', compression=compression) as z:
        for name, data in files.items():
            z.writestr(wrapper+name,data)
    return path


def run():
    assert __version__=='1.2.4'
    assert json.loads((ROOT/'suite-pythoine.json').read_text())['version']==__version__
    verify_manifest()
    verify_ui()
    check_card_events((ROOT/'suite_pythoine/ui/shell/dashboard.py').read_text())
    for cid in builtin_profiles(): check_png(bundled_catalog_icon_path(cid))
    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {'XDG_DATA_HOME':str(Path(tmp)/'xdg-data')}):
        base=Path(tmp); logs=base/'xdg-data/suite-pythoine/logs/zip-validation'; apps=base/'apps'
        good=fixture(); key='suite-pythoine-component.json'
        count=0
        def attempt(label, files=None, rule=None, *, mutate=None, wrapper='', compression=zipfile.ZIP_DEFLATED, raw=None, suffix='.zip'):
            nonlocal count
            path=base/(label+suffix)
            if raw is not None: path.write_bytes(raw)
            else: archive(path, files if files is not None else good,wrapper,compression)
            if mutate: mutate(path)
            before=set(logs.glob('*.json'))
            try: info=inspect_editor_zip(path, ingestion=label)
            except InstallError as exc:
                if rule is None: raise
                assert rule in str(exc), (label, rule, str(exc))
                info=None
            else: assert rule is None, (label,'unexpected acceptance')
            new=set(logs.glob('*.json'))-before
            assert len(new)==1, (label,new)
            record=json.loads(new.pop().read_text()); assert record['decision']==('REJECTED' if rule else 'ACCEPTED')
            assert all(record['checks'][f'{r:02d}']['status']=='SKIP' for r in DEFERRED)
            if rule is None:
                assert all(record['checks'][f'{r:02d}']['status']=='PASS' for r in range(1,47) if r not in DEFERRED)
                assert info.editor_id=='nuxpad' and info.publisher_id=='brunonlinespace' and info.version=='2.4.0'
            count+=1
            return path,info
        def edited(**updates):
            files=good.copy(); data=json.loads(files[key]); data.update(updates); files[key]=json.dumps(data).encode(); return files
        def missing(name): return {k:v for k,v in good.items() if k!=name}
        def renamed(old,new): return {new if k==old else k:v for k,v in good.items()}
        attempt('flat')
        valid,info=attempt('Sheepy-Pad-99.0',wrapper='arbitrary-outer-name/')
        attempt('manifest-absent')
        attempt('manifest-invalid',good|{'nuxpad2/SOURCE_MANIFEST.sha256':b'nonsense'})
        attempt('bzip2-deferred',compression=zipfile.ZIP_BZIP2)
        attempt('lzma-deferred',compression=zipfile.ZIP_LZMA)
        attempt('root-license',renamed('nuxpad2/LICENSE','LICENSE'))
        attempt('toml',renamed('nuxpad2/requirements.txt','pyproject.toml'))
        attempt('root-deps',renamed('nuxpad2/requirements.txt','requirements.txt'))
        attempt('no-json',missing(key),'01')
        attempt('wrong-json',renamed(key,'editor.json'),'02')
        attempt('case-json',renamed(key,'Suite-pythoine-component.json'),'02')
        attempt('extra-json',good|{'other.JSON':b'{}'},'01')
        attempt('malformed-json',good|{key:b'{'},'02')
        attempt('duplicate-json-key',good|{key:b'{"id":"nuxpad","id":"sheepy-pad"}'},'02')
        attempt('json-list',good|{key:b'[]'},'02')
        attempt('no-main',missing('main.py'),'05')
        attempt('wrong-main',renamed('main.py','Main.py'),'06')
        attempt('extra-python',good|{'other.py':b''},'05')
        attempt('no-dir',{k:v for k,v in good.items() if '/' not in k},'03')
        attempt('second-dir',good|{'extra/file':b''},'03')
        attempt('empty-extra-dir',good|{'extra/':b''},'03')
        attempt('wrong-dir',{k.replace('nuxpad2/','timblee_pad/'):v for k,v in good.items()},'04')
        for field,rule in [('publisher_id','08'),('component_kind','10'),('id','13'),('version','15')]:
            f=good.copy(); data=json.loads(f[key]);del data[field];f[key]=json.dumps(data).encode();attempt('missing-'+field,f,rule)
        attempt('wrong-publisher',edited(publisher_id='someone'),'09')
        attempt('publisher-case',edited(publisher_id='Brunonlinespace'),'09')
        attempt('publisher-alias',edited(publisher_id=None,publisher='brunonlinespace'),'08')
        attempt('wrong-kind',edited(component_kind='hub'),'11')
        attempt('contradict-kind',edited(component_kind='reader'),'12')
        attempt('unknown-id',edited(id='unknown'),'14')
        attempt('alias-id',edited(id='nuxpad2'),'14')
        attempt('case-id',edited(id='Nuxpad'),'14')
        attempt('wrong-version',edited(version='some version'),'15')
        attempt('numeric-version',edited(version=24),'15')
        attempt('unverified-map',edited(id='maqaronypad'),'04')
        attempt('no-readme',missing('README.md'),'22')
        attempt('wrong-readme',renamed('README.md','readme.md'),'23')
        attempt('incidental-version',good|{'README.md':b'Previously 2.4.0\n'},'24')
        attempt('wrong-readme-release',good|{'README.md':b'Current release: **2.4.1**\n'},'25')
        attempt('duplicate-release',good|{'README.md':b'Current release: 2.4.0\nCurrent release: 2.4.0\n'},'24')
        attempt('no-license',missing('nuxpad2/LICENSE'),'26')
        attempt('wrong-license-name',renamed('nuxpad2/LICENSE','nuxpad2/LICENSE.txt'),'26')
        attempt('wrong-license-text',good|{'nuxpad2/LICENSE':b'GPLv3'},'28')
        attempt('misplaced-license',renamed('nuxpad2/LICENSE','nuxpad2/docs/LICENSE'),'26')
        attempt('extra-misplaced-license',good|{'nuxpad2/docs/LICENSE':good['nuxpad2/LICENSE']},'29')
        attempt('no-deps',missing('nuxpad2/requirements.txt'),'30')
        attempt('both-deps',good|{'pyproject.toml':b''},'33')
        attempt('duplicate-deps',good|{'requirements.txt':b''},'34')
        attempt('misplaced-deps',renamed('nuxpad2/requirements.txt','nuxpad2/docs/requirements.txt'),'31')
        attempt('case-deps',renamed('nuxpad2/requirements.txt','Requirements.txt'),'32')
        attempt('wrong-format',raw=b'not a ZIP',rule='F03')
        attempt('wrong-suffix',suffix='.rar',rule='F01')
        attempt('oversize',raw=b'\0'*10_000_001,rule='45')
        attempt('traversal',good|{'../outside':b''},'Unsafe archive path')
        attempt('sheepy-renamed',{'main.py':b'from sheepy_pad import app','nuxpad2/__init__.py':b'APP_VERSION="0.5.1"'},'01')
        attempt('timblee-empty',{'main.py':b'','timblee-pad/__init__.py':b'APP_VERSION="0.5.1000"','timblee-pad/assets/icons/qrawlina.png':b''},'01')
        # Direct import and Store bridge cannot evade the contract.
        invalid=base/'no-json.zip'
        for fn in (lambda: import_zip(invalid,apps),lambda: inspect_package(invalid)):
            try: fn()
            except InstallError: pass
            else: raise AssertionError('Bypass accepted')
        assert not apps.exists()
        assert inspect_package(valid)['component_id']=='nuxpad'
        target=apps/'Nuxpad'/'2.4.0'/'Portable'
        installed,entry,retained,_=install_portable_with_recovery(valid,target,editors_root=apps,editor_id='nuxpad',name='Nuxpad',version='2.4.0',expected_sha256=info.archive_sha256,python_executable=sys.executable)
        assert installed==target and entry.editor_id=='nuxpad' and entry.source_version=='2.4.0'
        assert retained.read_bytes()==valid.read_bytes()
        before={str(p.relative_to(apps)):p.read_bytes() for p in apps.rglob('*') if p.is_file()}
        for incoming,digest in [(invalid,hashlib.sha256(invalid.read_bytes()).hexdigest()),(valid,'0'*64)]:
            try: install_portable_with_recovery(incoming,target,editors_root=apps,editor_id='nuxpad',name='Nuxpad',version='2.4.0',expected_sha256=digest,python_executable=sys.executable)
            except InstallError: pass
            else: raise AssertionError('Invalid or changed ZIP accepted')
            assert before=={str(p.relative_to(apps)):p.read_bytes() for p in apps.rglob('*') if p.is_file()}
        restore_portable_from_recovery(retained.parent,target,editors_root=apps,expected_editor_id='nuxpad',expected_version='2.4.0',python_executable=sys.executable)
        assert (target/'main.py').read_bytes()==good['main.py']
        print(f'PASS: {count} ZIP inspection cases, including deferred-rule acceptance and logged rejections; direct import/Store bridge, transaction rejection and Recovery restoration')
    missing=set(builtin_profiles())-{'suite-pythoine'}-set(EXPECTED_PACKAGE_DIRECTORIES)
    print('RELEASE BLOCKER: unverified package mappings: '+', '.join(sorted(missing)))
    print('NOTE: host Qt entrypoint testing, complete real application corpus and full AppImage format qualification outstanding')


if __name__=='__main__': run()

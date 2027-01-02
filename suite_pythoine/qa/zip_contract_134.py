"""Cumulative active ZIP contract regression tests; not a provenance guarantee."""
from __future__ import annotations
import ast
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import zipfile
from unittest.mock import patch, Mock
from io import BytesIO
import struct
import zlib
import importlib.util

from suite_pythoine import __version__
from suite_pythoine.installer import InstallError, import_zip
from suite_pythoine.install_inspection import inspect_editor_zip
from suite_pythoine.recovery import install_portable_with_recovery, restore_portable_from_recovery
from suite_pythoine.zip_acceptance import validate_application_zip, DEFERRED, PUBLIC_REFUSAL, ZipAcceptanceError, NEW_RULES, _catalogue_repository
from suite_pythoine.catalogue.zip_package_directories import EXPECTED_PACKAGE_DIRECTORIES
from suite_pythoine.registry import builtin_profiles
from suite_pythoine.qa.atlas_115_release import ROOT, verify_manifest, verify_ui
from suite_pythoine.qa.atlas_122_release import check_card_events
from suite_pythoine.qa.catalogue_112_checks import check_png
from suite_pythoine.catalogue.component_catalog import bundled_catalog_icon_path, load_catalog, BUNDLED_CATALOG_PATH
from suite_pythoine.catalogue.component_policy import is_removed_component
from suite_pythoine.store.store_bridge import inspect_package


def metadata(cid, directory, **overrides):
    profile = builtin_profiles()[cid]
    return dict(id=cid, publisher_id='brunonlinespace', component_kind=profile['component_kind'],
                version='2.4.0', name=profile['name'], repository=_catalogue_repository(profile),
                icon=directory+'/icon.png', portable_command=['main.py']) | overrides


def fixture():
    return {'main.py': b'raise AssertionError("Must not execute during validation")\n',
        'README.md': b'# Nuxpad\n\nCurrent release: **2.4.0**\n',
        'suite-pythoine-component.json': json.dumps(metadata('nuxpad','nuxpad2')).encode(),
        'nuxpad2/icon.png': (ROOT/'suite_pythoine/assets/suite-pythoine-16.png').read_bytes(),
        'nuxpad2/__init__.py': b'APP_VERSION = "2.4.0"\n',
        'nuxpad2/LICENSE': (ROOT/'LICENSE').read_bytes(),
        'nuxpad2/requirements.txt': b'PyQt6\n'}


def archive(path, files, wrapper='', compression=zipfile.ZIP_DEFLATED):
    with zipfile.ZipFile(path, 'w', compression=compression) as z:
        for name, data in files.items():
            z.writestr(wrapper+name,data)
    return path


def run(expected_version='1.3.4'):
    assert __version__==expected_version
    assert json.loads((ROOT/'suite-pythoine-component.json').read_text())['version']==__version__
    verify_manifest()
    verify_ui(url_chooser=False)
    # Exercise the actual pre-wizard rejection handler without importing Qt.
    tree=ast.parse((ROOT/'suite_pythoine/app.py').read_text())
    method=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='_install_editor_zip_attempt')
    method.decorator_list=[]
    def deny(*args,**kwargs): raise ZipAcceptanceError('ZIP rule 04: private validation detail')
    messages=Mock()
    scope={'Path':Path,'inspect_editor_zip':deny,'InstallError':InstallError,'QMessageBox':messages,
           'app_dialog_title':lambda x:x,'PUBLIC_REFUSAL':PUBLIC_REFUSAL}
    exec(compile(ast.Module(body=[method],type_ignores=[]),'<headless refusal handler>','exec'),scope)
    owner=Mock()
    assert scope['_install_editor_zip_attempt'](owner,Path('invalid.zip')) is False
    messages.critical.assert_called_once_with(owner,'Installation Refused',PUBLIC_REFUSAL)
    assert 'rule' not in PUBLIC_REFUSAL.lower() and 'log' not in PUBLIC_REFUSAL.lower()
    owner._begin_managed_mutation.assert_not_called()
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
            assert all(record['checks'][f'{r:02d}']['status']=='DEFERRED' for r in DEFERRED)
            assert len(record['checks']) == 50+len(NEW_RULES)
            assert record['archive_sha256']==hashlib.sha256(path.read_bytes()).hexdigest(), label
            assert record['checksum_status']=='PASS'
            assert all(v['status'] in ('PASS','FAIL','ERROR','DEFERRED') and v['reason'] for v in record['checks'].values())
            if rule is None:
                assert all(record['checks'][f'{r:02d}']['status']=='PASS' for r in range(1,47) if r not in DEFERRED)
                assert all(record['checks'][r]['status']=='PASS' for r in NEW_RULES)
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
        attempt('toml',missing('nuxpad2/requirements.txt')|{'pyproject.toml':b'[project]\nversion="2.4.0"\n'})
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
        attempt('mismatched-map',edited(id='maqaronypad'),'04')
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
        attempt('oversize-invalid-format',raw=b'\0'*10_000_001,rule='45')
        attempt('traversal',good|{'../outside':b''},'Unsafe archive path')
        attempt('sheepy-renamed',{'main.py':b'from sheepy_pad import app','nuxpad2/__init__.py':b'APP_VERSION="0.5.1"'},'01')
        attempt('timblee-empty',{'main.py':b'','timblee-pad/__init__.py':b'APP_VERSION="0.5.1000"','timblee-pad/assets/icons/qrawlina.png':b''},'01')
        # New contract: each approved check has a targeted case.
        attempt('duplicate-json-rule',good|{key:b'{"id":"nuxpad","id":"nuxpad"}'},'1.1')
        attempt('publisher-contradiction',edited(publisher='other'),'1.4')
        attempt('publisher-consistent',edited(publisher='brunonlinespace'))
        for field,rule in [('name','1.5'),('repository','1.6'),('icon','3.1')]:
            f=good.copy(); obj=json.loads(f[key]); del obj[field]; f[key]=json.dumps(obj).encode()
            attempt('missing-new-'+field,f,rule)
        attempt('wrong-name',edited(name='Nuxpad 2'),'1.5')
        attempt('wrong-repo',edited(repository='https://github.com/brunonlinespace/nuxpad'),'1.6')
        attempt('empty-launcher',good|{'main.py':b''},'2.1')
        attempt('bad-syntax',good|{'main.py':b'def broken('},'2.2')
        attempt('comment-only-not-prohibited',good|{'main.py':b'# comment only\n'})
        attempt('bad-command',edited(portable_command=['else.py']),'2.4')
        f=good.copy(); obj=json.loads(f[key]); del obj['portable_command']; f[key]=json.dumps(obj).encode()
        attempt('optional-portable-command',f)
        attempt('missing-init',missing('nuxpad2/__init__.py'),'2.5')
        attempt('missing-icon-file',missing('nuxpad2/icon.png'),'3.2')
        attempt('no-icon-suffix-guess',edited(icon='icon.png'),'3.2')
        attempt('absolute-icon',edited(icon='/nuxpad2/icon.png'),'3.3')
        attempt('traversing-icon',edited(icon='nuxpad2/../icon.png'),'3.3')
        attempt('corrupt-icon',good|{'nuxpad2/icon.png':b'not PNG'},'3.4')
        def chunk(kind,body):
            return struct.pack('>I',len(body))+kind+body+struct.pack('>I',zlib.crc32(kind+body)&0xffffffff)
        bad_png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',1,1,8,2,0,0,0))+chunk(b'IDAT',b'invalid compressed stream')+chunk(b'IEND',b'')
        attempt('undecodable-png',good|{'nuxpad2/icon.png':bad_png},'3.5')
        attempt('invalid-toml',missing('nuxpad2/requirements.txt')|{'pyproject.toml':b'[invalid'},'4.2')
        attempt('wrong-toml-version',missing('nuxpad2/requirements.txt')|{'pyproject.toml':b'[project]\nversion="2.4.1"\n'},'4.3')
        attempt('toml-no-version',missing('nuxpad2/requirements.txt')|{'pyproject.toml':b'[project]\nname="nuxpad"\n'})
        attempt('cache-dir',good|{'nuxpad2/__pycache__/':b''},'6.1')
        attempt('implicit-cache-dir',good|{'nuxpad2/__pycache__/x.txt':b''},'6.1')
        attempt('compiled-pyc',good|{'nuxpad2/x.pyc':b'compiled'},'6.2')
        attempt('compiled-pyo',good|{'nuxpad2/x.pyo':b'compiled'},'6.2')
        # Exact size boundary, stored padding avoids compression variability.
        def sized(label, files, size):
            path=base/(label+'.zip'); payload=files|{'padding.bin':b''}
            archive(path,payload,compression=zipfile.ZIP_STORED)
            payload['padding.bin']=b'X'*(size-path.stat().st_size)
            archive(path,payload,compression=zipfile.ZIP_STORED)
            assert path.stat().st_size==size
            return payload
        attempt('exact-ten',sized('scratch',good,10_000_000),compression=zipfile.ZIP_STORED)
        attempt('over-ten',sized('scratch',good,10_000_001),'45',compression=zipfile.ZIP_STORED)
        attempt('over-twenty',raw=b'X'*20_000_001,rule='45')
        # Suite uses the universal filename with exact hub kind and ID.
        hub={k.replace('nuxpad2/','suite_pythoine/'):v for k,v in good.items() if k != key}
        hub_key=key
        legacy_key='suite-pythoine.json'
        assert not (ROOT/legacy_key).exists()
        hub[hub_key]=json.dumps(metadata('suite-pythoine','suite_pythoine')).encode()
        from suite_pythoine.zip_attempt import ZipValidationAttempt
        path=archive(base/'hub-boundary.zip',sized('scratch',hub,10_000_000),compression=zipfile.ZIP_STORED)
        before=set(logs.glob('*.json'))
        result=validate_application_zip(path)
        assert result.manifest['id']=='suite-pythoine'
        rec=json.loads((set(logs.glob('*.json'))-before).pop().read_text())
        assert rec['checks']['45']['status']=='PASS' and rec['size_limit_bytes']==10_000_000
        assert all(rec['checks'][rule]['status']=='PASS' for rule in ('02','04','10','11','12','14'))
        assert rec['archive_sha256']==hashlib.sha256(path.read_bytes()).hexdigest()
        # Oversized input is hashed for the journal but not parsed/decompressed,
        # irrespective of its declared identity or former 20 MB eligibility.
        for label, payload, size in [('hub-over-ceiling',hub,10_000_001),
                                     ('hub-former-ceiling',hub,20_000_000),
                                     ('component-over-ceiling',good,10_000_001)]:
            oversized = sized('scratch',payload,size)
            with patch('suite_pythoine.zip_acceptance.zipfile.is_zipfile', side_effect=AssertionError('Oversized archive must not be parsed')) as parser:
                attempt(label,oversized,'45',compression=zipfile.ZIP_STORED)
                parser.assert_not_called()
        attempt('hub-wrong-manifest',{legacy_key if k==hub_key else k:v for k,v in hub.items()},'02')
        attempt('component-hub-manifest',{legacy_key if k==key else k:v for k,v in good.items()},'02')
        attempt('hub-both-manifests',hub|{legacy_key:hub[hub_key]},'01')
        attempt('hub-wrong-kind',hub|{hub_key:json.dumps(metadata('suite-pythoine','suite_pythoine',component_kind='extension')).encode()},'11')
        attempt('hub-wrong-publisher',hub|{hub_key:json.dumps(metadata('suite-pythoine','suite_pythoine',publisher_id='other')).encode()},'09')
        attempt('hub-wrong-directory',{k.replace('suite_pythoine/','wrong_package/'):v for k,v in hub.items()},'04')
        attempt('hub-missing-kind',hub|{hub_key:json.dumps({k:v for k,v in json.loads(hub[hub_key]).items() if k!='component_kind'}).encode()},'10')
        attempt('hub-wrong-manifest-large',sized('scratch',{legacy_key if k==hub_key else k:v for k,v in hub.items()},10_000_001),'45',compression=zipfile.ZIP_STORED)
        attempt('component-hub-manifest-large',sized('scratch',{legacy_key if k==key else k:v for k,v in good.items()},10_000_001),'45',compression=zipfile.ZIP_STORED)
        # Exercise the complete four-stage validation sequence, real extraction and Recovery.
        hub_zip=archive(base/'hub-transaction.zip',hub)
        journal=ZipValidationAttempt(); before=set(logs.glob('*.json'))
        initial=inspect_editor_zip(hub_zip,ingestion='File routing / drop',attempt=journal)
        validate_application_zip(hub_zip,ingestion='Installation confirmation',expected_sha256=initial.archive_sha256,expected_id=initial.editor_id,expected_version=initial.version,attempt=journal)
        target_hub=base/'hub-apps'/'Suite Pythoine'/'2.4.0'/'Portable'
        _, entry_hub, retained_hub, _=install_portable_with_recovery(hub_zip,target_hub,editors_root=base/'hub-apps',editor_id='suite-pythoine',name='Suite Pythoine',version='2.4.0',expected_sha256=initial.archive_sha256,python_executable=sys.executable,attempt=journal)
        journal.finish('SUCCEEDED')
        assert entry_hub.editor_id=='suite-pythoine' and retained_hub.read_bytes()==hub_zip.read_bytes()
        paths=set(logs.glob('*.json'))-before; assert len(paths)==1
        record=json.loads(paths.pop().read_text())
        assert record['installation_outcome']=='SUCCEEDED' and record['decision']=='ACCEPTED'
        assert [x['ingestion'] for x in record['stages']]==['File routing / drop','Installation confirmation','Installation transaction','Portable extraction']
        assert all(x['archive_sha256']==initial.archive_sha256 for x in record['stages'])
        # Separate attempt, same bytes: a new journal. Cancellation is not success.
        before=set(logs.glob('*.json')); cancelled=ZipValidationAttempt()
        inspect_editor_zip(hub_zip,attempt=cancelled); cancelled.finish('CANCELLED')
        paths=set(logs.glob('*.json'))-before; assert len(paths)==1
        assert json.loads(paths.pop().read_text())['installation_outcome']=='CANCELLED'
        # Changed package at confirmation: retain both checksums, fail closed.
        before=set(logs.glob('*.json')); changed=ZipValidationAttempt()
        initial=inspect_editor_zip(hub_zip,attempt=changed)
        archive(hub_zip,hub|{'padding.bin':b'changed'})
        try:
            validate_application_zip(hub_zip,ingestion='Installation confirmation',expected_sha256=initial.archive_sha256,attempt=changed)
        except InstallError as exc: changed.finish('FAILED',str(exc))
        else: raise AssertionError('Changed ZIP accepted')
        paths=set(logs.glob('*.json'))-before; assert len(paths)==1
        record=json.loads(paths.pop().read_text())
        assert record['decision']=='REJECTED' and record['installation_outcome']=='FAILED'
        assert record['stages'][0]['archive_sha256']!=record['stages'][1]['archive_sha256']
        assert record['stages'][1]['transaction_checks']['archive_sha256']['status']=='FAIL'
        # Refuse when a stage cannot persist. Existing record remains intact.
        before=set(logs.glob('*.json')); failed=ZipValidationAttempt()
        inspect_editor_zip(hub_zip,attempt=failed)
        with patch('suite_pythoine.zip_acceptance._write_record',side_effect=OSError('read-only log directory')):
            try: validate_application_zip(hub_zip,attempt=failed)
            except ZipAcceptanceError: pass
            else: raise AssertionError('Accepted without durable stage record')
        failed.finish('FAILED','Validation stage journal write failed')
        paths=set(logs.glob('*.json'))-before; assert len(paths)==1
        assert json.loads(paths.pop().read_text())['installation_outcome']=='FAILED'
        print('PASS: Suite universal manifest and hub kind, universal 10,000,000-byte size ceiling, four-stage single journal, independent attempts, cancellation and checksum-change refusal')
        # Every mapped application is exercised with a matching structure and
        # catalogue-declared kind. Synthetic fixtures do not prove real package compliance.
        assert set(EXPECTED_PACKAGE_DIRECTORIES) == set(builtin_profiles())
        expected_mappings = {
            'suite-pythoine':'suite_pythoine',
            'nuxpad':'nuxpad2', 'sheepy-pad':'sheepy_pad', 'timblee-pad':'timblee_pad',
            'texdillo-pad':'texdillo_pad', 'portadesk':'portadesk', 'brunonlinespace':'brunonlinespace',
            'beespector':'beespector', 'maqaronypad':'maqarony_pad', 'portapad':'portapad',
            'pystellation':'pystellation', 'riqatonypad':'riqatony_pad', 'felina-fetcher':'felina_fetcher',
            'mosayq-pad':'mosayq_pad',
            'jsts-pad':'jsts_pad', 'qapyturrinco':'qapyturrinco', 'maqaronydesk':'maqarony_desk',
            'riqatonydesk':'riqatony_desk', 'linspectacles':'linspectacles', 'gitten':'gitten',
            'python-lair':'python_lair2', 'store-pythoine':'store_pythoine', 'dodo-pad':'dodo_pad', 'abskwondo':'abskwondo',
        }
        assert EXPECTED_PACKAGE_DIRECTORIES == expected_mappings
        for cid, directory in expected_mappings.items():
            f = {k.replace('nuxpad2/',directory+'/'):v for k,v in good.items()}
            f[key] = json.dumps(metadata(cid,directory)).encode()
            path=archive(base/('mapping-'+cid+'.zip'),f)
            accepted=validate_application_zip(path)
            assert accepted.manifest['id']==cid
            bad={k.replace(directory+'/', 'wrong_package/'):v for k,v in f.items()}
            attempt('bad-mapping-'+cid,bad,'04')
        # Former standalone identities must fail the exact-catalogue boundary.
        for retired in ('qrawlina', 'youlina', 'sbooqydoo', 'crawlindo', 'youlindo', 'sbookypad', 'qapytupad', 'kapitulindo', 'qapypad', 'kapipad'):
            f={k.replace('nuxpad2/',retired+'/'):v for k,v in good.items()}
            f[key]=json.dumps(dict(json.loads(good[key]), id=retired,
                                   name=retired.title(), component_kind='extension',
                                   repository='https://github.com/pythoine/'+retired,
                                   icon=retired+'/icon.png')).encode()
            attempt('removed-standalone-'+retired,f,'14')
        # Both superseded directories and the retired exact ID must be rejected.
        for cid, directory, obsolete in [('jsts-pad','jsts_pad','jsts-pad'), ('texdillo-pad','texdillo_pad','texdillopad')]:
            f={k.replace('nuxpad2/',directory+'/'):v for k,v in good.items()}
            f[key]=json.dumps(metadata(cid,directory)).encode()
            attempt('obsolete-directory-'+cid,{k.replace(directory+'/',obsolete+'/'):v for k,v in f.items()},'04')
            if cid=='texdillo-pad':
                retired=dict(json.loads(f[key]),id='texdillopad')
                attempt('obsolete-texdillo-id',f|{key:json.dumps(retired).encode()},'14')
            valid_corrected=archive(base/('corrected-'+cid+'.zip'),f)
            info_corrected=inspect_editor_zip(valid_corrected)
            assert info_corrected.editor_id==cid
            name=builtin_profiles()[cid]['name']
            target_corrected=base/'corrected-apps'/name/'2.4.0'/'Portable'
            _, entry_corrected, retained_corrected, _=install_portable_with_recovery(valid_corrected,target_corrected,editors_root=base/'corrected-apps',editor_id=cid,name=name,version='2.4.0',expected_sha256=info_corrected.archive_sha256,python_executable=sys.executable)
            assert entry_corrected.editor_id==cid and retained_corrected.read_bytes()==valid_corrected.read_bytes()
        assert is_removed_component('texdillopad') and not is_removed_component('texdillo-pad') and not is_removed_component('Texdillo Pad')
        assert 'texdillopad' not in builtin_profiles()
        # A higher-revision old catalogue cannot resurrect the retired ID.
        stale=json.loads(BUNDLED_CATALOG_PATH.read_text())
        stale['catalog_revision']+=1
        row=next(x for x in stale['components'] if x['id']=='texdillo-pad')
        row['id']='texdillopad'; row['identity_hints'].append('texdillopad')
        cache=base/'stale-catalogue.json'; cache.write_text(json.dumps(stale))
        profiles=load_catalog(cache)
        assert 'texdillopad' not in profiles and profiles['texdillo-pad']==load_catalog()['texdillo-pad']
        print('PASS: corrected JSTS and Texdillo transactions, obsolete ID/directory rejection, stale catalogue exclusion')
        # Explicit repository regression: independent literals, not values inferred from the catalogue.
        from suite_pythoine.catalogue import component_catalog as catalog
        from suite_pythoine.store.store_content import publish_trusted_repository_snapshot
        from suite_pythoine.store.store_bridge import trusted_catalogue_projection
        corrected = 'brunonlinespace/brunonlinespace'
        obsolete_repo = 'pythoine/brunonlinespace'
        assert catalog.catalog_revision(BUNDLED_CATALOG_PATH) == 26
        baseline = load_catalog()
        assert baseline['brunonlinespace'].repository == corrected
        f = {k.replace('nuxpad2/', 'brunonlinespace/'):v for k,v in good.items()}
        f[key] = json.dumps(metadata('brunonlinespace','brunonlinespace',repository='https://github.com/'+corrected)).encode()
        old_f = f | {key:json.dumps(dict(json.loads(f[key]),repository='https://github.com/'+obsolete_repo)).encode()}
        valid_repo = archive(base/'brunonlinespace-correct-repository.zip', f)
        assert inspect_editor_zip(valid_repo).editor_id == 'brunonlinespace'
        attempt('brunonlinespace-old-repository',old_f,'1.6')
        # Exercise older, equal and newer cached revisions and a verified refresh.
        cached = json.loads(BUNDLED_CATALOG_PATH.read_text())
        row = next(x for x in cached['components'] if x['id']=='brunonlinespace')
        row['repository'] = obsolete_repo
        repo_cache = base/'repository-cache.json'
        saved_profiles = dict(catalog.COMPONENT_PROFILES)
        try:
            with patch.object(catalog,'default_user_catalog_path',return_value=repo_cache):
                for revision in (25,26,27):
                    cached['catalog_revision']=revision
                    repo_cache.write_text(json.dumps(cached))
                    assert catalog._initial_catalog() == baseline
                    assert load_catalog(repo_cache) == baseline
                incoming = base/'repository-refresh.json'
                cached['catalog_revision']=28
                incoming.write_text(json.dumps(cached))
                catalog.install_verified_catalog(incoming, repo_cache)
                assert catalog.COMPONENT_PROFILES == baseline
                assert builtin_profiles()['brunonlinespace']['repository'] == corrected
                assert inspect_editor_zip(valid_repo).editor_id == 'brunonlinespace'
                attempt('brunonlinespace-old-repository-after-refresh',old_f,'1.6')
                snapshot = json.loads(publish_trusted_repository_snapshot(suite_version=__version__).read_text())
                assert next(r for r in snapshot['components'] if r['id']=='brunonlinespace')['repository'] == corrected
                assert all(r['component_id']!='brunonlinespace' for r in trusted_catalogue_projection()['components'])
        finally:
            catalog.COMPONENT_PROFILES.clear()
            catalog.COMPONENT_PROFILES.update(saved_profiles)
        print('PASS: corrected brunonlinespace repository, obsolete URL rejection, older/equal/newer cache and verified refresh, Store snapshot; installed-only policy unchanged')
        # Multiple independent violations must be evaluated together.
        f=edited(publisher_id='other',component_kind='reader')
        f['README.md']=b'Current release: 9.9.9\n'
        f['nuxpad2/LICENSE']=b'not GPLv3'
        del f['nuxpad2/requirements.txt']
        f={k.replace('nuxpad2/','wrong_package/'):v for k,v in f.items()}
        path=archive(base/'multi-error.zip',f)
        before=set(logs.glob('*.json'))
        try: validate_application_zip(path)
        except InstallError: pass
        else: raise AssertionError('Multi-error package accepted')
        records=set(logs.glob('*.json'))-before; assert len(records)==1
        record=json.loads(records.pop().read_text())
        for rule in ('04','09','12','25','28','30','34'):
            assert record['checks'][rule]['status']=='FAIL', (rule,record['checks'][rule])
        assert record['checks']['24']['status']=='PASS'
        assert record['checks']['26']['status']=='PASS'
        # Unreadable metadata must not prevent independent checks.
        path=archive(base/'bad-json-independent.zip',good|{key:b'{','README.md':b'No release','nuxpad2/LICENSE':b'wrong'})
        before=set(logs.glob('*.json'))
        try: validate_application_zip(path)
        except InstallError: pass
        else: raise AssertionError('Malformed manifest accepted')
        record=json.loads((set(logs.glob('*.json'))-before).pop().read_text())
        assert record['checks']['02']['status']=='FAIL'
        assert record['checks']['08']['status']=='ERROR'
        assert record['checks']['24']['status']=='FAIL'
        assert record['checks']['28']['status']=='FAIL'
        assert record['checks']['30']['status']=='PASS'
        # Required evidence cannot be silently lost.
        with patch('suite_pythoine.zip_acceptance._write_record',side_effect=OSError('read-only data directory')):
            try: validate_application_zip(valid)
            except ZipAcceptanceError as exc: assert 'could not be persisted' in str(exc)
            else: raise AssertionError('Accepted without persistent record')
        print('PASS: 24 exact mapping acceptances and 24 mismatched-directory rejections; LinSpectacles 1.3.7 mapping retained; exhaustive multi-failure and unreadable-metadata logs')
        # Direct import and Store bridge cannot evade the contract.
        invalid=base/'no-json.zip'
        for fn in (lambda: import_zip(invalid,apps),lambda: inspect_package(invalid)):
            try: fn()
            except InstallError: pass
            else: raise AssertionError('Bypass accepted')
        assert not apps.exists()
        assert inspect_package(valid)['component_id']=='nuxpad'
        target=apps/'Nuxpad'/'2.4.0'/'Portable'
        prior_logs=set(logs.glob('*.json'))
        installed,entry,retained,_=install_portable_with_recovery(valid,target,editors_root=apps,editor_id='nuxpad',name='Nuxpad',version='2.4.0',expected_sha256=info.archive_sha256,python_executable=sys.executable)
        new_logs=set(logs.glob('*.json'))-prior_logs; assert len(new_logs)==1
        direct_record=json.loads(new_logs.pop().read_text()); assert direct_record['installation_outcome']=='SUCCEEDED' and len(direct_record['stages'])==2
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
    assert not missing
    print('PASS: every catalogue product retains an exact ZIP package mapping')
    print('NOTE: host Qt entrypoint testing, complete real application corpus and full AppImage format qualification outstanding')


def run_candidate_checks(expected_version='1.3.4'):
    if importlib.util.find_spec('PyQt6') is not None:
        run(expected_version)
    else:
        # Explicit test-only substitution, not a runtime fallback. Pillow is
        # available in this QA environment; real Qt image decoding remains untested.
        from PIL import Image
        def test_decode(data):
            try:
                with Image.open(BytesIO(data)) as image:
                    image.load()
                    return image.format == 'PNG'
            except (OSError, ValueError):
                return False
        print('QUALIFICATION LIMIT: PyQt6 unavailable; testing PNG decisions with Pillow decoder substitute')
        with patch('suite_pythoine.zip_acceptance._decode_png', side_effect=test_decode):
            run(expected_version)


if __name__=='__main__': run_candidate_checks(__version__)

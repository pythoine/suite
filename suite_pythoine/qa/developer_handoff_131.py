"""Headless boundary tests; no Qt wizard is claimed here."""
import contextlib, hashlib, io, sys, tempfile, types, unittest
from pathlib import Path
from unittest.mock import Mock, patch
from suite_pythoine.store.store_bridge import handle_store_protocol_cli


class DeveloperHandoffTests(unittest.TestCase):
    def test_protocol_and_store_unchanged(self):
        for flag, expected in [('--developer-install-protocol-version','1'),('--store-protocol-version','2')]:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(handle_store_protocol_cli([flag]), 0)
            self.assertEqual(out.getvalue().strip(),expected)

    def test_dispatch_and_strict_args(self):
        run = Mock(return_value=3)
        fake = types.ModuleType('suite_pythoine.app')
        fake.run_store_install_wizard = run
        digest = 'a'*64
        args = ['--install-package','/tmp/source with spaces.zip','--source','brunonlinespace','--wizard','--sha256',digest]
        with patch.dict(sys.modules,{'suite_pythoine.app':fake}):
            self.assertEqual(handle_store_protocol_cli(args),3)
            run.assert_called_once_with(Path(args[1]), launcher_file=None, source='brunonlinespace',expected_sha256=digest)
            run.reset_mock()
            for invalid in (args[:-2],args[:-1]+['x'],args+['--extra'],args[:1]+['/tmp/fake.AppImage']+args[2:],args[:4]+args[5:]):
                self.assertEqual(handle_store_protocol_cli(invalid),2)
            run.assert_not_called()
            self.assertEqual(handle_store_protocol_cli(['--install-package','test.zip','--source','store','--wizard']),3)
            run.assert_called_once_with(Path('test.zip'),launcher_file=None)

if __name__=='__main__': unittest.main()

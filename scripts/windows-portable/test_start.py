import hashlib, importlib.util, json, shutil, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
spec=importlib.util.spec_from_file_location('portable_start',Path(__file__).with_name('start.py'))
start=importlib.util.module_from_spec(spec);spec.loader.exec_module(start)

class PortablePreparation(unittest.TestCase):
    def fixture(self, parent):
        root=Path(parent)/'SceneForge';root.mkdir()
        (root/'payload.bin').write_bytes(b'verified package')
        (root/'portable-manifest.json').write_text(json.dumps({'files':[{'path':'payload.bin','sha256':hashlib.sha256(b'verified package').hexdigest()}]}))
        start.ROOT=root;start.DATA=root/'Data'
        return root
    def test_new_pc_setup_and_relocation_rebase_paths_without_old_install(self):
        with tempfile.TemporaryDirectory() as temp:
            root=self.fixture(temp)
            with patch.object(start.sys,'platform','win32'),patch.object(start.platform,'machine',return_value='AMD64'),patch.object(start.subprocess,'run') as run:
                start.prepare();self.assertEqual(run.call_count,1)
                start.prepare();self.assertEqual(run.call_count,1)
                moved=Path(temp)/'Moved';shutil.move(str(root),moved);start.ROOT=moved;start.DATA=moved/'Data'
                start.prepare();self.assertEqual(run.call_count,2)
                settings=json.loads((moved/'install-settings.json').read_text())
                self.assertEqual(settings['data_directory'],str(moved/'Data'))
                self.assertEqual(start.environment()['CHROME_BINARY'],str(moved/'browser/Chrome-bin/chrome.exe'))
    def test_corrupt_archive_is_stopped_before_engine_setup(self):
        with tempfile.TemporaryDirectory() as temp:
            root=self.fixture(temp);(root/'payload.bin').write_bytes(b'broken')
            with patch.object(start.sys,'platform','win32'),patch.object(start.platform,'machine',return_value='AMD64'),patch.object(start.subprocess,'run') as run:
                with self.assertRaisesRegex(RuntimeError,'damaged'):start.prepare()
                run.assert_not_called();self.assertFalse((root/'install-settings.json').exists())
    def test_foreign_installation_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as temp:
            root=self.fixture(temp);settings=root/'install-settings.json';settings.write_text('existing')
            with patch.object(start.sys,'platform','win32'),patch.object(start.platform,'machine',return_value='AMD64'):
                with self.assertRaisesRegex(RuntimeError,'Existing installation'):start.prepare()
                self.assertEqual(settings.read_text(),'existing')

class PortableLaunch(unittest.TestCase):
    def test_native_desktop_uses_bundled_chrome(self):
        with patch.object(start.subprocess,'run') as check, patch.object(start.subprocess,'Popen') as spawn:
            check.return_value.returncode=0
            start.run()
            self.assertEqual(spawn.call_count,1)
            self.assertTrue(spawn.call_args.kwargs['env']['CHROME_BINARY'].endswith('chrome.exe'))
    def test_missing_webview_reuses_owned_service_in_chrome_app(self):
        with patch.object(start.subprocess,'run') as check, patch.object(start.subprocess,'Popen') as spawn, patch.object(start,'ready_url',return_value='http://127.0.0.1:8840/'):
            check.return_value.returncode=1
            start.run()
            self.assertEqual(spawn.call_count,1)
            self.assertIn('--app=http://127.0.0.1:8840/',spawn.call_args.args[0])

if __name__=='__main__':unittest.main()

"""Pinned edit SDK is isolated; sample-video SDK and profiles stay intact."""
import importlib.util,sys,tempfile,types,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
PACKAGE='_motion_runtime_test'
package=types.ModuleType(PACKAGE);package.__path__=[str(ROOT/'local_engine')];sys.modules[PACKAGE]=package
spec=importlib.util.spec_from_file_location(PACKAGE+'.motion_edit_runtime',ROOT/'local_engine/motion_edit_runtime.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
class RuntimeTests(unittest.TestCase):
 def test_edit_sdk_isolated_and_cached(self):
  with tempfile.TemporaryDirectory()as folder:
   root=Path(folder);base=root/'base';site=base/'Lib/site-packages';site.mkdir(parents=True)
   (base/'python.exe').write_bytes(b'fixture-python')
   (site/'playwright-1.61.0.dist-info').mkdir();(site/'mcp-2.3.0.dist-info').mkdir()
   (site/'gflow_cli').mkdir();(site/'gflow_cli/__init__.py').write_text('SAMPLE_SDK_UNCHANGED')
   (site/'gflow_cli-0.98.0.dist-info').mkdir()
   stub=types.ModuleType(PACKAGE+'.flow_gflow_runtime');stub.ensure_runtime=lambda *a,**k:base/'python.exe'
   with patch.dict(sys.modules,{stub.__name__:stub}):
    target=module.runtime(root)
    self.assertNotEqual(target,base)
    self.assertEqual((site/'gflow_cli/__init__.py').read_text(),'SAMPLE_SDK_UNCHANGED')
    self.assertTrue((target/'Lib/site-packages/gflow_cli/cli_video_edit.py').is_file())
    self.assertFalse((target/'Lib/site-packages/gflow_cli-0.98.0.dist-info').exists())
    for name in ['_sceneforge_motion_agent.py','api/transports/migrated_video_edit.py','api/transports/_mc_submit_observe.py']:
     path=target/'Lib/site-packages/gflow_cli'/name
     compile(path.read_text(encoding='utf8'),str(path),'exec')
    edit=(target/'Lib/site-packages/gflow_cli/api/transports/migrated_video_edit.py').read_text()
    self.assertIn("SCENEFORGE_MOTION_AGENT",edit)
    self.assertEqual(module.runtime(root),target)
    self.assertTrue((target/'Lib/site-packages/mcp-2.3.0.dist-info').is_dir())
 def test_incompatible_dependencies_refuse_before_copy_publish(self):
  with tempfile.TemporaryDirectory()as folder:
   root=Path(folder);base=root/'base';(base/'Lib/site-packages').mkdir(parents=True);(base/'python.exe').touch()
   stub=types.ModuleType(PACKAGE+'.flow_gflow_runtime');stub.ensure_runtime=lambda *a,**k:base/'python.exe'
   with patch.dict(sys.modules,{stub.__name__:stub}),self.assertRaises(RuntimeError):module.runtime(root)
if __name__=='__main__':unittest.main()

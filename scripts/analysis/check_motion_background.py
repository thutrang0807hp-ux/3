"""SDK launch settings + no-focus contract for Motion headless mode; no Google."""
import asyncio,importlib.util,sys,tempfile
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,'/tmp/motion-cli-host')
from gflow_cli.api.client import FlowApiClient
from gflow_cli.api.submit_policy import BrowserVisibility
spec=importlib.util.spec_from_file_location('wait',ROOT/'veo-node-v46/local_engine/motion_upload_wait.py');helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
class NoWindow:
 def __getattr__(self,key):raise AssertionError('Headless mode must not focus/restore windows: '+key)
async def main():
 with tempfile.TemporaryDirectory()as folder:
  for value,want in [('headless',True),('headed',False)]:
   with patch.dict('os.environ',{'GFLOW_CLI_BROWSER_VISIBILITY':value}):
    client=FlowApiClient(profile_dir=Path(folder));assert client.headless is want
    assert client.visibility==(BrowserVisibility.HEADLESS if want else BrowserVisibility.HEADED)
    if want:await helper.foreground(NoWindow())
 print('PASS SDK resolves headless/headed setting; background upload never restores/focuses a browser window. No live Flow/Windows test.')
asyncio.run(main())

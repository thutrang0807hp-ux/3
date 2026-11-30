import asyncio,contextlib,importlib.util,os,sys,tempfile,time
from pathlib import Path
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('gflow_cli._sceneforge_upload_wait',ROOT/'veo-node-v46/local_engine/motion_upload_wait.py');h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h);sys.modules[spec.name]=h
class Drift(Exception):
 def __init__(self,**kw):super().__init__(kw['detail'])
async def no_credits(page):pass
ns=dict(time=time,asyncio=asyncio,SUBMIT_ENABLE_BUDGET_S=8,SUBMIT_ENABLE_POLL_S=.05,nothing_submitted=contextlib.nullcontext,_raise_if_out_of_credits=no_credits,UiSelectorDriftError=Drift)
exec('class Gate:\n'+h.SUBMIT_WAIT_METHOD,ns)
async def main():
 with tempfile.TemporaryDirectory()as folder:
  os.environ['SCENEFORGE_MOTION_UPLOAD_DIAGNOSTICS']=folder
  async with async_playwright()as pw:
   b=await pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);p=await b.new_page()
   await p.set_content('<button disabled>Create</button><script>window.clicks=0;document.querySelector("button").onclick=()=>clicks++;setTimeout(()=>document.querySelector("button").disabled=false,6000)</script>')
   await ns['Gate']()._await_submit_enabled(p,p.locator('button'),disabled='disabled')
   assert await p.evaluate('clicks')==0 and await p.locator('button').is_enabled()
   ns['SUBMIT_ENABLE_BUDGET_S']=.15
   await p.set_content('<button disabled>Create</button><p role="alert">Video duration is not supported</p>')
   try:await ns['Gate']()._await_submit_enabled(p,p.locator('button'),disabled='disabled')
   except Drift as e:assert 'duration is not supported'in str(e)
   else:raise AssertionError('disabled button bypassed')
   assert await p.locator('button').is_disabled()and(Path(folder)/'submit-disabled.png').is_file()
   await b.close()
 print('PASS readiness after >5 seconds, no click/force-enable; persistent disabled captures visible validation and screenshot; no live Flow/Windows test')
asyncio.run(main())

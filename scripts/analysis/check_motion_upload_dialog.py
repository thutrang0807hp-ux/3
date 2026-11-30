"""Actual pinned toolbar function + real browser file input; simulated human confirmation.
No real Flow or billed request. Tests response continuation without a second chooser.
"""
import ast,asyncio,importlib.util,os,sys,tempfile,types,zipfile
from pathlib import Path
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('gflow_cli._sceneforge_upload_wait',ROOT/'veo-node-v46/local_engine/motion_upload_wait.py');helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
sys.modules['gflow_cli._sceneforge_upload_wait']=helper
z=zipfile.ZipFile(ROOT/'veo-node-v46/vendor/motion-edit/gflow_cli-0.108.0-py3-none-any.whl');tree=ast.parse(z.read('gflow_cli/api/transports/_mc_common.py').decode());fn=next(n for n in tree.body if isinstance(n,ast.AsyncFunctionDef)and n.name=='toolbar_upload');code=ast.unparse(fn).replace('answer = await asyncio.wait_for(reply, timeout=timeout_s)','from gflow_cli._sceneforge_upload_wait import wait_for_upload\n            answer = await wait_for_upload(page, reply, timeout_s, dialogs_before, lambda: sent, noun)')
class Rejected(Exception):
 def __init__(self,**kw):super().__init__(kw.get('detail'));self.fields=kw
async def main():
 with tempfile.TemporaryDirectory()as folder:
  os.environ['SCENEFORGE_MOTION_UPLOAD_DIAGNOSTICS']=folder;file=Path(folder)/'clip.mp4';file.write_bytes(b'fixture')
  async with async_playwright()as pw:
   browser=await pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=await browser.new_page();requests=[];choices=[];events=[];helper.event=lambda name,**kw:events.append(name)
   await page.route('**/*',lambda r:r.fulfill(body='{"uploaded":true}',content_type='application/json'))
   await page.goto('http://127.0.0.1/fixture');await page.set_content('''<input type=file id=file><script>window.choices=0;document.querySelector('input').onchange=()=>{choices++;const d=document.createElement('div');d.setAttribute('role','dialog');d.innerHTML='<p>Confirm upload rights</p><button>I confirm</button>';d.querySelector('button').onclick=()=>{d.remove();fetch('/uploadvideo',{method:'POST',body:'fixture'})};document.body.append(d)};</script>''')
   page.on('request',lambda r:requests.append(r.url)if '/uploadvideo'in r.url else None)
   class Chooser:
    async def set_files(self,files):choices.append(files);await page.locator('#file').set_input_files(files)
   async def chooser(p):return Chooser()
   async def read(r):return r.status,await r.text()
   ns={'asyncio':asyncio,'DIALOG':"[role='dialog']",'_open_upload_chooser':chooser,'MediaUploadRejectedError':Rejected,'upload_terms_remediation':lambda n:'manual confirmation'}
   exec('from __future__ import annotations\n'+code,ns)
   kwargs=dict(is_upload_url=lambda u:'/uploadvideo'in u,read_reply=read,timeout_s=.1,noun='video',request_name='video upload',reply_from='Flow',route='test',timeout_hint='timeout')
   # Use short polling for deterministic fixture; original timeout shorter than human wait.
   original=helper.wait_for_upload
   async def wait(*a,**kw):return await original(*a,**kw,human_timeout_s=2,poll_s=.02)
   helper.wait_for_upload=wait
   task=asyncio.create_task(ns['toolbar_upload'](page,str(file),**kwargs))
   for _ in range(100):
    if 'motion.upload_dialog_wait'in events:break
    await asyncio.sleep(.02)
   assert 'motion.upload_dialog_wait'in events and not task.done()and not requests
   assert (Path(folder)/'upload-dialog.png').is_file()and(Path(folder)/'upload-dialog.json').is_file()
   # Only the test's explicit human action presses the button, never the overlay.
   await page.get_by_role('button',name='I confirm').click();assert 'uploaded'in await task
   assert len(choices)==1 and len(requests)==1 and await page.evaluate('choices')==1
   # An unresolved modal times out without accepting, reselecting a file or uploading.
   async def quick(*a,**kw):return await original(*a,**kw,human_timeout_s=.15,poll_s=.02)
   helper.wait_for_upload=quick
   await page.locator('#file').evaluate("el=>el.value=''")
   try:await ns['toolbar_upload'](page,str(file),**kwargs)
   except Rejected as e:assert 'a dialog opened'in str(e)
   else:raise AssertionError('unconfirmed modal accepted')
   assert len(requests)==1 and len(choices)==2 and await page.get_by_role('button',name='I confirm').count()==1
   await page.locator("[role='dialog']").evaluate_all('els=>els.forEach(el=>el.remove())')
   await page.locator('#file').evaluate("el=>el.value=''")
   os.environ['SCENEFORGE_MOTION_CONFIRM_UPLOAD_TERMS']='1'
   helper.wait_for_upload=wait;kwargs['timeout_s']=1
   await page.evaluate("()=>{document.querySelector('input').onchange=()=>{const d=document.createElement('div');d.setAttribute('role','dialog');d.innerHTML='<p>Confirm you have the rights to use this video upload</p><button>I agree</button>';d.querySelector('button').onclick=()=>{d.remove();fetch('/uploadvideo',{method:'POST',body:'fixture'})};document.body.append(d)}}")
   assert 'uploaded'in await ns['toolbar_upload'](page,str(file),**kwargs)
   assert 'motion.upload_terms_confirmed'in events and len(requests)==2 and len(choices)==3
   # Actual screenshot: three buttons, an unrelated outer dialog, and no role on the rights modal.
   await page.set_content('<div role="dialog">Unrelated panel</div><input type="file" id="file">')
   await page.evaluate("()=>{window.clicked=[];document.querySelector('input').onchange=()=>{const d=document.createElement('section');d.innerHTML='<h2>Rights to use this video</h2><p>Make sure you have the necessary rights to any content or files that you upload.</p><button>Cancel</button><button>I agree, do not show again</button><button>I agree</button>';d.querySelectorAll('button').forEach(b=>b.onclick=()=>{clicked.push(b.textContent);d.remove();fetch('/uploadvideo',{method:'POST',body:'fixture'})});document.body.append(d)}}")
   assert 'uploaded'in await ns['toolbar_upload'](page,str(file),**kwargs)
   assert await page.evaluate('clicked')==['I agree, do not show again']
   assert len(requests)==3 and len(choices)==4
   await page.set_content('<div role="dialog"><p>Login required</p><button>Confirm</button></div>')
   assert not await helper.confirm_known_upload_terms(page)
   assert await page.get_by_role('button',name='Confirm').count()==1
   await browser.close()
 print('PASS pinned toolbar + real browser: detect/snapshot/foreground dialog before timeout, manual mode never accepts, authorized known-terms confirmation succeeds, unknown dialog untouched, same upload response resumes after human click, single chooser/request, unresolved dialog fails without replay; no live Flow/Windows focus test')
asyncio.run(main())

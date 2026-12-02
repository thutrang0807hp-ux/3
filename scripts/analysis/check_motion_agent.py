"""Real Chromium + pinned SDK Agent settings/gate/baseline/download and scoped adapter.
Only upload/preparation and HTTP provider are local fixtures; no Google/no credits.
"""
import asyncio,importlib.util,json,os,sys,tempfile,threading,subprocess
from pathlib import Path
from contextlib import ExitStack
from types import SimpleNamespace
from unittest.mock import patch,AsyncMock
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,os.environ.get('MOTION_TEST_SDK_SITE','/tmp/motion-cli-host'))
from playwright.async_api import async_playwright
from gflow_cli.api.transports import migrated_video_edit as edit,agent_only_composer as agent,ui_automation
from gflow_cli.api.video import Aspect,VideoModel
spec=importlib.util.spec_from_file_location('gflow_cli._sceneforge_upload_wait',ROOT/'veo-node-v46/local_engine/motion_upload_wait.py');helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper);sys.modules[spec.name]=helper
spec=importlib.util.spec_from_file_location('scoped_agent',ROOT/'veo-node-v46/local_engine/motion_agent.py');adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter)
async def main():
 with tempfile.TemporaryDirectory()as folder,ExitStack()as stack:
  root=Path(folder);os.environ['SCENEFORGE_MOTION_UPLOAD_DIAGNOSTICS']=folder
  video=root/'result.mp4';subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=blue:s=180x320:d=4','-c:v','libx264','-pix_fmt','yuv420p',str(video)],check=True)
  raw=video.read_bytes()
  class Handler(BaseHTTPRequestHandler):
   def log_message(self,*a):pass
   def do_GET(self):self.send_response(200);self.send_header('Content-Type','video/mp4');self.end_headers();self.wfile.write(raw)
  server=ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start()
  base='http://127.0.0.1:'+str(server.server_port)
  fixture=(ROOT/'scripts/analysis/fixtures/motion_agent.html').read_text();prompt='[TASK]\nReproduce source action using assigned references.\n[REFERENCE_BINDINGS]\nSOURCE VIDEO: motion authority.\nR1 / Image 1: person identity.\nR2 / Image 2: product replacement.\n[PRODUCT]\nGiữ đúng sản phẩm.'
  request=SimpleNamespace(source_video=root/'short-source.mp4',source_media_id=None,reference_images=[root/'person.png',root/'product.png'],prompt=prompt,model=VideoModel.OMNI_1_2_FLASH,aspect=Aspect.PORTRAIT,resolution='720p',max_credits=None)
  request.source_video.write_bytes(b'unchanged-short-source')
  (root/'reference-map.json').write_text(json.dumps([{'name':'person.png','role':'person'},{'name':'product.png','role':'product'}]))
  preparations=[]
  async with async_playwright()as pw:
   browser=await pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=await browser.new_page()
   async def route(r):await r.fulfill(body=b'',content_type='image/png')
   await page.route('**/*',route)
   scenario={'kind':'video','gates':1}
   async def prepare(classic,p,req,project_id):
    preparations.append(req.prompt)
    await p.goto('about:blank')
    await p.set_content('<script>window.SCENARIO='+json.dumps(scenario)+';</script>'+fixture)
    # Real SDK Agent defaults UI is retained. Only pre-uploaded chip preparation is scripted.
    await p.evaluate('''({prompt})=>{
     const agent=document.querySelector('flow-creative-agent-prompt-box');agent.style.display='none';
     const classic=document.createElement('flow-prompt-box');classic.innerHTML='<button class="chip-container"><mat-icon>videocam</mat-icon><img src="https://fixture/source.png"></button><span class="mention-chip"><img src="https://fixture/person.png"></span><span class="mention-chip"><img src="https://fixture/product.png"></span><flow-prompt-box><div class="ProseMirror" contenteditable="true"></div></flow-prompt-box><button class="chip-container">Unrelated control</button>';
     classic.querySelector('[contenteditable]').textContent=prompt;document.body.append(classic);
     const toggle=document.createElement('button');toggle.className='agent-mode-chip';toggle.setAttribute('aria-pressed','false');toggle.textContent='Agent';document.body.append(toggle);
     toggle.onclick=()=>{toggle.setAttribute('aria-pressed','true');const target=agent.querySelector('[contenteditable]');target.textContent=classic.querySelector('[contenteditable]').textContent;const chips=document.createElement('div');classic.querySelectorAll('button.chip-container:has(mat-icon),.mention-chip').forEach(n=>chips.append(n));agent.prepend(chips);agent.querySelectorAll('img').forEach(i=>i.src=i.src+'?refreshed=1');classic.remove();agent.style.display='block';};
    }''',{'prompt':req.prompt})
    if os.environ.get('SCENEFORGE_MOTION_ANALYSIS_PROMPT_FILE'):
     await p.evaluate('''()=>{
      const original=submit;log.messages=[];
      submit=()=>{const editor=document.querySelector('.ProseMirror');log.messages.push(editor.innerText);
       if(log.messages.length===1){
        if(S.analysisGate){original();return;}
        log.approvalsAtAnalysis=log.approvals;setSubmit(true);
        setTimeout(()=>{editor.textContent='';document.querySelectorAll('.mention-chip,button.chip-container').forEach(n=>n.remove());document.querySelector('#chat').insertAdjacentHTML('beforeend','<flow-chat-bubble>Ban đầu tay cầm sản phẩm, xoay cổ tay sang phải, cuối cùng đặt xuống; camera đứng yên, nhịp tự nhiên.</flow-chat-bubble>');setSubmit(false);},100);
       }else original();
      };setSubmit(false);
     }''')
    await p.evaluate("document.querySelector('#chat').insertAdjacentHTML('beforeend','<flow-chat-bubble>Something went wrong. Please try again.</flow-chat-bubble>')")
    # The original SDK selectors prove 1 source + 2 references even when the editor is nested.
    assert await p.locator(edit.VIDEO_CHIP_SELECTOR).count()==1
    assert await p.locator(edit.MAIN_MENTION_CHIP_SELECTOR).count()==2
    return 'workflow',(),None
   stack.enter_context(patch.object(edit,'_prepare_local_edit',side_effect=prepare))
   stack.enter_context(patch.object(edit,'validate_edit_inputs',new=AsyncMock()))
   # Compact chat fixture has the same gate DOM, no docked panel toggle.
   stack.enter_context(patch.object(agent.AgentOnlyComposer,'_open_chat',new=AsyncMock()))
   for method in ('apply_defaults','_unified_model','restore_defaults'):
    stack.enter_context(patch.object(agent.AgentOnlyComposer,method,new=AsyncMock(side_effect=AssertionError('Agent defaults must remain untouched'))))
   original_get=page.request.get
   async def get(url,**kwargs):return await original_get(base+'/result.mp4',**kwargs)
   stack.enter_context(patch.object(page.request,'get',side_effect=get))
   allowed=ui_automation._is_allowed_download_host
   stack.enter_context(patch.object(ui_automation,'_is_allowed_download_host',side_effect=lambda u:u.startswith(base)or allowed(u)))
   async def save(uid,data):
    assert data==raw;target=root/(uid+'.mp4');target.write_bytes(data);return target
   result=await adapter.run_agent_motion(page,request,project_id='11111111-1111-4111-8111-111111111111',save=save,poll_timeout_s=20,download=True,on_started=None)
   log=await page.evaluate('log')
   assert ' '.join(log['submitted'].split())==' '.join(prompt.split()) and log['approvals']==1 and log['rejections']==0,log
   assert result.local_path.read_bytes()==raw and result.status.media_id
   assert log['saves']==[], 'existing Flow settings were changed'
   captured=json.loads((root/'agent-state.json').read_text());assert [r['role']for r in captured['attachment_observations']['reference_bindings']]==['person','product']
   scenario['mirrors']=True
   await adapter.run_agent_motion(page,request,project_id='11111111-1111-4111-8111-111111111111',save=save,poll_timeout_s=20,download=True,on_started=None)
   assert (await page.evaluate('log'))['approvals']==1,'hidden/nested duplicate blocked the single real gate'
   scenario.pop('mirrors')
   scenario['gateTitle']='Would you like me to kick off this 1 video generation, costing 15 credits?'
   result=await adapter.run_agent_motion(page,request,project_id='11111111-1111-4111-8111-111111111111',save=save,poll_timeout_s=20,download=True,on_started=None)
   assert result.local_path.read_bytes()==raw and (await page.evaluate('log'))['approvals']==1,'15-credit video not approved exactly once'
   scenario['gateTitle']='Would you like me to kick off this 1 video generation, costing 60 credits?'
   try:await adapter.run_agent_motion(page,request,project_id='11111111-1111-4111-8111-111111111111',save=save,poll_timeout_s=10,download=True,on_started=None)
   except Exception as e:assert '15 credit' in str(e),str(e)
   else:raise AssertionError('60 credits approved')
   assert (await page.evaluate('log'))['approvals']==0
   scenario['gateTitle']='Would you like me to kick off this 1 video generation, costing 16 credits?'
   try:await adapter.run_agent_motion(page,request,project_id='11111111-1111-4111-8111-111111111111',save=save,poll_timeout_s=10,download=True,on_started=None)
   except Exception as e:assert '15 credit' in str(e),str(e)
   else:raise AssertionError('16 credits approved')
   assert (await page.evaluate('log'))['approvals']==0
   scenario.pop('gateTitle')
   scenario['providerFailure']=True
   began=__import__('time').monotonic()
   try:await adapter.run_agent_motion(page,request,project_id='11111111-1111-4111-8111-111111111111',save=save,poll_timeout_s=600,download=True,on_started=None)
   except Exception as e:assert 'Flow báo lỗi sau khi gửi' in str(e),str(e)
   else:raise AssertionError('provider failure waited for timeout')
   assert __import__('time').monotonic()-began<30
   assert (await page.evaluate('log'))['approvals']==1
   scenario.pop('providerFailure')
   # Same actual attachments survive a CDN thumbnail/label refresh.
   original_prepare=prepare
   async def refreshed(*args,**kw):
    result=await original_prepare(*args,**kw)
    await args[1].evaluate("document.querySelector('.agent-mode-chip').addEventListener('click',()=>document.querySelectorAll('flow-creative-agent-prompt-box img').forEach((n,i)=>n.src='https://fixture/new-thumbnail-'+i))")
    return result
   edit._prepare_local_edit=refreshed
   result=await adapter.run_agent_motion(page,request,project_id='11111111-1111-4111-8111-111111111111',save=save,poll_timeout_s=20,download=True,on_started=None)
   assert result.local_path.read_bytes()==raw and (await page.evaluate('log'))['approvals']==1
   edit._prepare_local_edit=prepare
   # A dropped attachment must fail before sending or spending.
   original_prepare=prepare
   async def dropped(*args,**kw):
    result=await original_prepare(*args,**kw)
    await args[1].evaluate("document.querySelector('.agent-mode-chip').addEventListener('click',()=>document.querySelector('.mention-chip').remove())")
    return result
   edit._prepare_local_edit=dropped
   try:await adapter.run_agent_motion(page,request,project_id='11111111-1111-4111-8111-111111111111',save=save,poll_timeout_s=10,download=True,on_started=None)
   except Exception as e:assert 'giữ đủ'in str(e),str(e)
   else:raise AssertionError('missing references silently became prompt-only')
   assert (await page.evaluate('log'))['approvals']==0 and (await page.evaluate('log'))['submitted']is None
   async def reordered(*args,**kw):
    result=await original_prepare(*args,**kw)
    await args[1].evaluate("document.querySelector('.agent-mode-chip').addEventListener('click',()=>{const nodes=document.querySelectorAll('.mention-chip');nodes[1].before(nodes[0]);nodes[0].before(nodes[1]);})")
    return result
   edit._prepare_local_edit=reordered
   try:await adapter.run_agent_motion(page,request,project_id='11111111-1111-4111-8111-111111111111',save=save,poll_timeout_s=10,download=True,on_started=None)
   except Exception as e:assert 'Không xác minh được' in str(e),str(e)
   else:raise AssertionError('reference order mismatch was accepted')
   assert (await page.evaluate('log'))['approvals']==0 and (await page.evaluate('log'))['submitted']is None
   edit._prepare_local_edit=prepare;scenario['gates']=2
   try:await adapter.run_agent_motion(page,request,project_id='11111111-1111-4111-8111-111111111111',save=save,poll_timeout_s=10,download=True,on_started=None)
   except Exception as e:assert 'second credit' in str(e)or 'more than' in str(e),str(e)
   else:raise AssertionError('multiple approvals accepted')
   assert (await page.evaluate('log'))['approvals']==1,'second gate was approved'
   scenario['gates']=1
   plan=root/'analysis-prompt.txt';plan.write_text('Phân tích hành động video và ảnh đã gắn. Chỉ phân tích, chưa tạo video.',encoding='utf8')
   os.environ['SCENEFORGE_MOTION_ANALYSIS_PROMPT_FILE']=str(plan)
   before=len(preparations)
   result=await adapter.run_agent_motion(page,request,project_id='11111111-1111-4111-8111-111111111111',save=save,poll_timeout_s=20,download=True,on_started=None)
   log=await page.evaluate('log')
   assert len(preparations)==before+1,'two prompts re-uploaded source/refs'
   assert len(log['messages'])==2 and ' '.join(log['messages'][0].split())==' '.join(plan.read_text().split())
   assert ' '.join(log['messages'][1].split())==' '.join(prompt.split())
   assert log['approvalsAtAnalysis']==0 and log['approvals']==1
   assert 'xoay cổ tay' in (root/'motion-analysis.txt').read_text(encoding='utf8')
   assert result.local_path.read_bytes()==raw
   scenario['analysisGate']=True
   try:await adapter.run_agent_motion(page,request,project_id='11111111-1111-4111-8111-111111111111',save=save,poll_timeout_s=10,download=True,on_started=None)
   except Exception as e:assert 'lượt phân tích' in str(e),str(e)
   else:raise AssertionError('analysis turn approved generation')
   log=await page.evaluate('log');assert log['approvals']==0 and len(log['messages'])==1
   os.environ.pop('SCENEFORGE_MOTION_ANALYSIS_PROMPT_FILE',None)
   assert request.source_video.read_bytes()==b'unchanged-short-source'
   await browser.close()
  server.shutdown()
 print('PASS scoped Agent: retained source+role chips, exact multiline prompt, existing Agent defaults untouched, one approval, new result/download; nested wrappers/unrelated controls handled; dropped/reordered material blocked; role mapping recorded; source unchanged. two prompts in same chat, no re-upload, analysis persisted, premature gate blocked. No real Flow/Windows run.')
asyncio.run(main())

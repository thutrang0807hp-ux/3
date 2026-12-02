"""Real Motion UI -> clip cutting -> shared Flow ledger -> CLI child -> video import.
Local provider double only. Does not log into Google or spend credits.
"""
import asyncio,base64,io,json,sys,tempfile,shutil,zipfile,hashlib
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock,patch
from contextlib import ExitStack
from PIL import Image
from playwright.async_api import async_playwright,expect
ROOT=Path(__file__).resolve().parents[2]
DEPS=tempfile.TemporaryDirectory()
with zipfile.ZipFile(ROOT/'downloads/v46/SceneForge-Veo-v46-Source.zip')as z:
 for name in z.namelist():
  if name.startswith('local_engine/')and name.endswith('.py'):
   p=Path(DEPS.name)/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(name))
shutil.copytree(ROOT/'veo-node-v46/local_engine',Path(DEPS.name)/'local_engine',dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__'))
sys.path.insert(0,DEPS.name)
from local_engine.simple_flow import SimpleFlow
from local_engine.request_ledger import RequestLedger
from local_engine.motion_studio import MotionStudio
from local_engine.motion_flow import MotionFlow
FIXTURE=r'''
import sys,pathlib,json,shutil,hashlib,os
args=sys.argv[1:];assert args[:3]==['-m','gflow_cli','video'] and args[3]=='edit'
assert '--project' not in args and '--project-name'in args
expected=json.loads(pathlib.Path('expected.json').read_text())
source=pathlib.Path(args[-2]);assert source.name=='source-clip.mp4' and source.stat().st_size>100
refs=[pathlib.Path(args[i+1])for i,x in enumerate(args)if x=='--ref'];assert len(refs)==len(expected['refs'])
for ref,digest in zip(refs,expected['refs']):assert hashlib.sha256(ref.read_bytes()).hexdigest()==digest
assert args[-1]==expected['prompt'] and 'Lời mới cho sản phẩm của tôi.' in args[-1]
assert os.environ['SCENEFORGE_MOTION_AGENT']=='1'
assert os.environ['SCENEFORGE_MOTION_AGENT_ASPECT']==expected['aspect']
assert os.environ['GFLOW_CLI_BROWSER_VISIBILITY']==expected['visibility']
with pathlib.Path('calls').open('a')as f:f.write('edit\n')
if pathlib.Path('mode').read_text()=='wait':
 import time;time.sleep(120)
if pathlib.Path('mode').read_text()=='login':
 print(json.dumps({'status':'fail','error':{'class':'FlowAppError','charged':'no','detail':'Login required','next_action':'reauth'}}));sys.exit(31)
project='11111111-1111-4111-8111-111111111111';media='22222222-2222-4222-8222-222222222222'
for row in [dict(event='migrated_video_edit.dispatch',project_id=project),dict(event='migrated.submit_observed',media_id=media,status=6),dict(event='migrated.status',status=3)]:print(json.dumps(dict(level='info',**row)),file=sys.stderr,flush=True)
output=pathlib.Path(args[args.index('--out-dir')+1])/'edited.mp4';shutil.copyfile('landscape.mp4'if expected['aspect']=='16:9'else'portrait.mp4',output)
print(json.dumps(dict(command='video edit',status='ok',succeeded=True,media_id=media,local_path=str(output))))
'''
async def main():
 with tempfile.TemporaryDirectory()as folder,ExitStack()as stack:
  root=Path(folder);repo=root/'runtime';repo.mkdir();(repo/'python.exe').touch();(repo/'fixture.py').write_text(FIXTURE);(repo/'mode').write_text('success')
  import subprocess
  source=root/'source.mp4';subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=blue:s=180x320:d=20','-c:v','libx264','-pix_fmt','yuv420p',str(source)],check=True)
  for name,size in [('portrait','180x320'),('landscape','320x180')]:subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=green:s='+size+':d=6','-c:v','libx264','-pix_fmt','yuv420p',str(repo/(name+'.mp4'))],check=True)
  vault=SimpleNamespace(secret=lambda key:None,set_secret=lambda *a:None)
  f=SimpleFlow(root,vault,RequestLedger(root));f.cli_driver_enabled=True;f.native_pipeline_enabled=True
  binding={'email':'selected@example.com','account_id':'account','profile_key':None}
  selection={'available':True,'account_id':'account','account_name':'Selected Flow','token':'fixture','mode':'selected'}
  f.account_bridge=SimpleNamespace(background=True,selection=lambda:selection,binding=lambda aid:binding)
  f.restore=AsyncMock(side_effect=AssertionError('Must not use sample-video preflight'))
  sources=MotionStudio(root);engine=MotionFlow(sources,f)
  stack.enter_context(patch('local_engine.motion_edit_runtime.runtime',return_value=repo))
  stack.enter_context(patch('local_engine.flow_cli_bundle.prepare_profile',return_value=(root/'profiles','fixture')))
  original=asyncio.create_subprocess_exec
  async def launch(*args,**kwargs):
   if args[1:3]==('-m','gflow_cli'):return await original(sys.executable,str(repo/'fixture.py'),*args[1:],**kwargs)
   return await original(*args,**kwargs)
  stack.enter_context(patch.object(asyncio,'create_subprocess_exec',launch))
  html=(ROOT/'workflow.html').read_text().replace('<script id="frame-studio-node">','<script>if(!project)project=blankProject();</script><script id="frame-studio-node">')
  png=io.BytesIO();Image.new('RGB',(180,320),'#456a55').save(png,'PNG');uri='data:image/png;base64,'+base64.b64encode(png.getvalue()).decode();posted=[];errors=[]
  async with async_playwright()as pw:
   browser=await pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=await browser.new_page();dialogs=[]
   async def accept_dialog(d):dialogs.append(d.message);await d.accept()
   page.on('dialog',accept_dialog);page.on('pageerror',lambda e:errors.append(str(e)))
   async def route(r):
    url=r.request.url
    if '/local-api/'in url:
     from urllib.parse import urlsplit,parse_qs
     path=urlsplit(url).path;body=r.request.post_data_json if r.request.method=='POST'and 'application/json'in r.request.headers.get('content-type','')else None
     if path.endswith('/motion-studio/sources'):
      async def stream():yield r.request.post_data_buffer
      result=await sources.upload(SimpleNamespace(headers={'x-motion-room':r.request.headers['x-motion-room']},stream=stream));await r.fulfill(json=result);return
     if path.endswith('/motion-studio/clips'):await r.fulfill(json=await sources.cut(body));return
     if path.endswith('/motion-studio/upload-support'):
      await r.fulfill(json={'motion_node_agent':True,'motion_auto_approval_cap':15,'agent_framing':True,'motion_browser_visibility':True});return
     if path.endswith('/motion-studio/stop'):
      engine.owned(body['request_id'],body['room_id'])
      if f.active==body['request_id']:await f.stop('node fixture stop')
      await r.fulfill(json=engine.owned(body['request_id'],body['room_id']));return
     if path.endswith('/allow-new'):
      await r.fulfill(json=await engine.allow_new(path.split('/jobs/')[1].split('/')[0],body));return
     if path.endswith('/motion-studio/jobs'):
      posted.append(body);(repo/'expected.json').write_text(json.dumps({'prompt':body['prompt'],'aspect':body['agent_aspect'],'visibility':body['browser_visibility'],'refs':[hashlib.sha256(base64.b64decode(x['data'])).hexdigest()for x in body['references']]}))
      await r.fulfill(json=await engine.submit(body));return
     if '/motion-studio/jobs/'in path:
      rid=path.split('/jobs/')[1].split('/')[0];record=engine.owned(rid,parse_qs(urlsplit(url).query)['room_id'][0])
      if path.endswith('/file'):await r.fulfill(body=(f.root/record['result']['file']).read_bytes(),content_type='video/mp4')
      else:await r.fulfill(json=record)
      return
     if path.endswith('/flow/simple/status'):await r.fulfill(json=f.status());return
     await r.fulfill(json={'installed':True,'enabled':True,'selection':selection,'accounts':[],'logs':[]});return
    await r.fulfill(body=html,content_type='text/html')
   await page.route('**/*',route);await page.goto('http://127.0.0.1/workflow.html?mode=reference');await page.wait_for_function('SFMotionStudio&&project')
   await page.evaluate('''async ({image,video})=>{
    storeProject=async()=>{};save=()=>{};SFProviderReceipts.persistIntent=async()=>{};
    project=blankProject();project.id='room';project.workflowVariant='motion';project.source={asset:'source',duration:20,name:'source.mp4'};
    assets.set('source',new File([Uint8Array.from(atob(video),c=>c.charCodeAt(0))],'source.mp4',{type:'video/mp4'}));
    project.refs.person={images:[{id:'person',image}],description:'Người'};
    project.script=[{id:'line',start:0,end:4,newText:'Lời mới cho sản phẩm của tôi.',original:'ORIGINAL SAMPLE WORDS'}];
    const s=sceneRecord(0,4,0,[image]);project.scenes=[s];SFMotionStudio.state().approvedInput=null;SFMotionStudio.state().kit=[{approved:true,asset:'must-not-use',input:'stale'}];render();SFMotionStudio.showDetail(s,clipParts(s)[0]);
   }''',{'image':uri,'video':base64.b64encode(source.read_bytes()).decode()})
   await page.locator('[data-ms=flow-create]').click()
   await page.wait_for_function("project.scenes[0].clips.length===1",timeout=30000)
   assert len(posted)==1 and 'ORIGINAL SAMPLE WORDS'not in posted[0]['prompt']
   assert posted[0]['motion_mode']=='agent'and posted[0]['allow_duration_mismatch']is True
   assert posted[0]['agent_aspect']=='9:16'and posted[0]['browser_visibility']=='headless'and posted[0]['confirm_upload_terms']is True
   assert posted[0]['prompt'].startswith('Video generation command (execute in 1 turn):')
   assert 'analyze_artifact'in posted[0]['prompt']and 'REFERENCE IMAGE ROLES:'in posted[0]['prompt']
   assert await page.evaluate('project.scenes[0].clips[0].duration')>5.9,'Agent output longer than cut was rejected'
   # Defaults apply to future jobs; existing imported clip keeps its recorded options.
   await page.evaluate("closeModal();render();SFMotionStudio.focusNode('node-motion-clips')")
   await page.locator('#node-motion-clips [data-ms-setting=aspect]').select_option('16:9')
   assert await page.evaluate("SFMotionStudio.state().videoOptions.aspect")=='16:9'
   assert await page.evaluate("SFMotionStudio.videoOptions(project.scenes[0],clipParts(project.scenes[0])[0]).aspect")=='9:16'

   assert await page.evaluate('readyCount()')==0,'automatic result was auto-approved'
   rid=posted[0]['request_id'];result=engine.owned(rid,'room');assert result['state']=='done'and result['result']['motion_edit']
   assert (repo/'calls').read_text().splitlines()==['edit'];assert (await engine.submit(posted[0]))['state']=='done';assert (repo/'calls').read_text().splitlines()==['edit']
   changed={**posted[0],'scene_id':'other'}
   from fastapi import HTTPException
   try:await engine.submit(changed)
   except HTTPException:pass
   else:raise AssertionError('wrong scene accepted')
   # Real provider no-charge refusal must release the new request; no fake result.
   (repo/'mode').write_text('login');second={**posted[0],'request_id':'flow-nocharge-fixture'}
   await engine.submit(second);await f.task
   assert engine.owned(second['request_id'],'room')['state']=='failed'
   assert engine.owned(second['request_id'],'room')['submitted']is False
   assert len(await page.evaluate('project.scenes[0].clips'))==1
   # Same global gate serializes Motion and sample-video operations; stop kills only owned CLI.
   (repo/'mode').write_text('wait');third={**posted[0],'request_id':'flow-stop-fixture'}
   await engine.submit(third)
   for _ in range(100):
    if (repo/'calls').read_text().splitlines().count('edit')==3:break
    await asyncio.sleep(.03)
   try:await engine.submit({**third,'request_id':'flow-busy-fixture'})
   except HTTPException as error:assert error.status_code==409
   else:raise AssertionError('shared busy gate ignored')
   await f.stop('test stop')
   assert engine.owned(third['request_id'],'room')['state']=='unknown'
   assert not f.busy()
   try:engine.owned(rid,'another-room')
   except HTTPException as error:assert error.status_code==404
   else:raise AssertionError('wrong room read accepted')
   await engine.allow_new(third['request_id'],{'room_id':'room','confirm_new_request':True,'acknowledge_possible_prior_charge':True,'selection_token':'fixture'})
   (repo/'mode').write_text('success')
   await page.evaluate('''()=>{closeModal();for(let i=1;i<=2;i++){project.scenes.push(sceneRecord(i*4,i*4+4,i,[project.scenes[0].thumbs[0]]));project.script.push({id:'line'+i,start:i*4,end:i*4+4,newText:'Lời mới cho sản phẩm của tôi.'});}render();SFMotionStudio.focusNode('node-motion-clips');view.x+=100;applyView();}''')
   await page.evaluate('SFMotionStudio.refreshNodeFlow()')
   await expect(page.locator('[data-ms=create-missing]')).to_be_enabled()
   await page.evaluate('Promise.all([SFMotionStudio.createMissing(),SFMotionStudio.createMissing()])')
   await page.wait_for_function('project.scenes.length===3&&project.scenes.every(s=>s.clips.length===1)&&!SFMotionStudio.batch()',timeout=30000)
   assert (repo/'calls').read_text().splitlines().count('edit')==5
   assert await page.evaluate('SFMotionStudio.state().lastBatch.done')==2
   assert posted[1]['agent_aspect']=='16:9'and posted[2]['agent_aspect']=='16:9'
   assert await page.evaluate('project.scenes[1].clips[0].width>project.scenes[1].clips[0].height')
   assert await page.evaluate('readyCount()')==0
   await page.locator('[data-ms=approve-completed]').click()
   await page.wait_for_function('readyCount()===3')
   (repo/'mode').write_text('wait')
   await page.evaluate('''()=>{for(let i=3;i<=4;i++){project.scenes.push(sceneRecord(i*4,i*4+4,i,[project.scenes[0].thumbs[0]]));project.script.push({id:'line'+i,start:i*4,end:i*4+4,newText:'Lời mới cho sản phẩm của tôi.'});}render();}''')
   await page.evaluate('SFMotionStudio.refreshNodeFlow()')
   await page.locator('[data-ms=create-missing]').click()
   await page.wait_for_function('SFMotionStudio.batch()?.sent===1',timeout=15000)
   await page.locator('[data-ms=batch-cancel]').click()
   await page.wait_for_function('!SFMotionStudio.batch()',timeout=10000)
   for _ in range(100):
    if (repo/'calls').read_text().splitlines().count('edit')==6:break
    await asyncio.sleep(.03)
   assert (repo/'calls').read_text().splitlines().count('edit')==6
   await f.stop('finish queue fixture')
   script_check=await page.evaluate('''()=>{const s=project.scenes[0],p=clipParts(s)[0],before=SFMotionStudio.signature(s,p);project.script[0].newText='Kịch bản mới đã áp dụng.';const prompt=makePrompt(s,p);scriptDialog();return {changed:before!==SFMotionStudio.signature(s,p),full:prompt.includes('Kịch bản mới đã áp dụng.'),original:prompt.includes('ORIGINAL SAMPLE WORDS'),clips:s.clips.length};}''')
   assert script_check=={'changed':True,'full':True,'original':False,'clips':1},script_check
   assert len(dialogs)==3,dialogs
   # Main room release uses owned allow-new, never a fake 'no result' claim.
   last=posted[-1];await engine.allow_new(last['request_id'],{'room_id':'room','confirm_new_request':True,'acknowledge_possible_prior_charge':True,'selection_token':'fixture'})
   await page.evaluate("closeModal();const s=project.scenes[3];SFMotionStudio.showDetail(s,clipParts(s)[0])")
   await page.locator('[data-ms=flow-read]').first.click();await page.wait_for_function("SFMotionStudio.state().rows[project.scenes[3].id+':a'].flowJob.state==='unknown'")
   await page.locator('[data-ms=flow-release]').click();await expect(page.locator('[data-ms=flow-create]')).to_be_enabled()
   await page.locator('[data-ms=flow-create]').click()
   for _ in range(200):
    if (repo/'calls').read_text().splitlines().count('edit')==7:break
    await asyncio.sleep(.03)
   assert (repo/'calls').read_text().splitlines().count('edit')==7
   await page.locator('[data-ms=flow-stop]').click()
   await page.wait_for_function("SFMotionStudio.state().rows[project.scenes[3].id+':a'].flowJob.state==='unknown'",timeout=15000)
   assert not f.busy()and f.active is None
   assert (repo/'calls').read_text().splitlines().count('edit')==7,'stop retried a generation'
   await page.locator('[data-ms=flow-release]').click();(repo/'mode').write_text('success')
   await page.locator('[data-ms=flow-create]').click()
   await page.wait_for_function('project.scenes[3].clips.length===1',timeout=30000)
   assert (repo/'calls').read_text().splitlines().count('edit')==8
   assert await page.evaluate('project.scenes[4].clips.length')==0,'cancelled batch resumed itself'
   # Cancel while cutting/preparing: no backend generation may be posted later.
   await page.evaluate("closeModal();const s=project.scenes[4];SFMotionStudio.showDetail(s,clipParts(s)[0])")
   entered=asyncio.Event();release=asyncio.Event();original_cut=sources.cut
   async def blocked_cut(body):
    entered.set();await release.wait();return await original_cut(body)
   sources.cut=blocked_cut;before_posts=len(posted)
   await page.locator('[data-ms=flow-create]').click();await asyncio.wait_for(entered.wait(),5)
   await expect(page.locator('[data-ms=flow-stop]')).to_be_enabled()
   await page.locator('[data-ms=flow-stop]').click();release.set();sources.cut=original_cut
   await page.wait_for_function("!SFMotionStudio.working()&&SFMotionStudio.state().rows[project.scenes[4].id+':a'].flowJob.state==='cancelled'",timeout=15000)
   assert len(posted)==before_posts and (repo/'calls').read_text().splitlines().count('edit')==8
   f.restore.assert_not_called();assert not errors,errors
   await browser.close()
 print('PASS real Motion Create -> source clip+role images+new script -> shared account/ledger -> video edit CLI -> real MP4/ffprobe -> auto import, not approval; duplicate/wrong scene blocked; no-charge failure releases new request; bulk skip/create/approve and cancel future sends')
asyncio.run(main())

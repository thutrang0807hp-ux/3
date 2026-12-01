"""Real source cut + MotionFlow ledger/child CLI + probe accepts a longer Agent result.
Original strict edit policy must still reject a mismatched duration. No Google.
"""
import asyncio,base64,hashlib,io,json,shutil,sys,tempfile,zipfile,subprocess
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from contextlib import ExitStack
from PIL import Image
ROOT=Path(__file__).resolve().parents[2];deps=tempfile.TemporaryDirectory()
with zipfile.ZipFile(ROOT/'downloads/v46/SceneForge-Veo-v46-Source.zip')as z:
 for name in z.namelist():
  if name.startswith('local_engine/')and name.endswith('.py'):
   p=Path(deps.name)/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(name))
shutil.copytree(ROOT/'veo-node-v46/local_engine',Path(deps.name)/'local_engine',dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__'));sys.path.insert(0,deps.name)
from local_engine.motion_flow import MotionFlow
from local_engine.motion_studio import MotionStudio
from local_engine.simple_flow import SimpleFlow
from local_engine.request_ledger import RequestLedger
CLI=r'''
import json,pathlib,sys,shutil,os
args=sys.argv[1:];assert args[:4]==['-m','gflow_cli','video','edit']
assert os.environ['SCENEFORGE_MOTION_AGENT'] in ('1','0')
if os.environ['SCENEFORGE_MOTION_AGENT']=='1':assert os.environ['GFLOW_CLI_BROWSER_VISIBILITY']=='headless'
if os.environ['SCENEFORGE_MOTION_AGENT']=='1':assert os.environ['SCENEFORGE_MOTION_AGENT_ASPECT']=='9:16'and args[args.index('--aspect')+1]=='9:16'
source=pathlib.Path(args[-2]);expected=json.loads(pathlib.Path('expected.json').read_text());import hashlib
assert hashlib.sha256(source.read_bytes()).hexdigest()==expected['source']
assert args[-1]==expected['prompt']
if os.environ.get('SCENEFORGE_MOTION_ANALYSIS_PROMPT_FILE'):
 plan=pathlib.Path(os.environ['SCENEFORGE_MOTION_ANALYSIS_PROMPT_FILE']);assert plan.read_text(encoding='utf8')==expected['analysis']
 (plan.parent/'motion-analysis.txt').write_text('Cầm rồi xoay sản phẩm.',encoding='utf8')
ref=pathlib.Path(args[args.index('--ref')+1]);assert hashlib.sha256(ref.read_bytes()).hexdigest()==expected['ref']
pid='11111111-1111-4111-8111-111111111111';mid='22222222-2222-4222-8222-222222222222'
for row in [dict(event='migrated_video_edit.dispatch',project_id=pid),dict(event='migrated.submit_observed',media_id=mid,status=6),dict(event='migrated.status',status=3)]:print(json.dumps({'level':'info',**row}),file=sys.stderr,flush=True)
out=pathlib.Path(args[args.index('--out-dir')+1])/'result.mp4';shutil.copyfile('long-result.mp4',out)
print(json.dumps(dict(command='video edit',status='ok',succeeded=True,media_id=mid,local_path=str(out))))
'''
async def main():
 with tempfile.TemporaryDirectory()as folder,ExitStack()as stack:
  root=Path(folder);repo=root/'runtime';repo.mkdir();(repo/'python.exe').touch();(repo/'child.py').write_text(CLI)
  for path,duration in [(root/'source.mp4',.8),(repo/'long-result.mp4',4)]:subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i',f'color=blue:s=180x320:d={duration}','-c:v','libx264','-pix_fmt','yuv420p',str(path)],check=True)
  f=SimpleFlow(root,SimpleNamespace(secret=lambda k:None,set_secret=lambda *a:None),RequestLedger(root));f.cli_driver_enabled=True;f.native_pipeline_enabled=True
  selection=dict(available=True,account_id='account',account_name='Fixture',token='token');binding=dict(email='fixture@example.com',profile_key=None)
  f.account_bridge=SimpleNamespace(background=True,selection=lambda:selection,binding=lambda a:binding)
  sources=MotionStudio(root);engine=MotionFlow(sources,f)
  async def stream():yield (root/'source.mp4').read_bytes()
  source=await sources.upload(SimpleNamespace(headers={'x-motion-room':'motion-test-room'},stream=stream));clip=await sources.cut(dict(source_id=source['id'],room_id='motion-test-room',scene_id='scene',part_id='a',start=0,end=.8))
  png=io.BytesIO();Image.new('RGB',(32,48),'blue').save(png,'PNG');image=png.getvalue();prompt='[TASK]\nReproduce source action. Giữ sản phẩm.'
  (repo/'expected.json').write_text(json.dumps({'analysis':'Phân tích, chưa tạo video.','prompt':prompt,'source':hashlib.sha256((sources.root/(clip['id']+'.mp4')).read_bytes()).hexdigest(),'ref':hashlib.sha256(image).hexdigest()}))
  stack.enter_context(patch('local_engine.motion_edit_runtime.runtime',return_value=repo));stack.enter_context(patch('local_engine.flow_cli_bundle.prepare_profile',return_value=(root/'profiles','fixture')))
  original=asyncio.create_subprocess_exec
  async def launch(*a,**kw):
   if a[1:3]==('-m','gflow_cli'):return await original(sys.executable,str(repo/'child.py'),*a[1:],**kw)
   return await original(*a,**kw)
  stack.enter_context(patch.object(asyncio,'create_subprocess_exec',launch))
  body=dict(request_id='flow-agent-fixture',room_id='motion-test-room',scene_id='scene',part='a',clip_id=clip['id'],prompt=prompt,model='omni-1.2-flash',references=[dict(role='product',mime_type='image/png',data=base64.b64encode(image).decode())],confirm_send=True,selection_token='token',browser_visibility='headless',agent_aspect='9:16',motion_mode='agent',allow_duration_mismatch=True,analysis_prompt='Phân tích, chưa tạo video.')
  await engine.submit(body);await f.task;result=engine.owned(body['request_id'],'motion-test-room');assert result['state']=='done',result
  assert result['motion_analysis']=='Cầm rồi xoay sản phẩm.'
  assert result['result']['duration']>3.9 and result['result']['source_duration']<1
  assert result['result']['motion_mode']=='agent'and(f.root/result['result']['file']).is_file()
  await engine.submit({**body,'request_id':'flow-strict-fixture','motion_mode':'edit','browser_visibility':None,'agent_aspect':None,'allow_duration_mismatch':True,'analysis_prompt':''});await f.task
  assert engine.owned('flow-strict-fixture','motion-test-room')['state']=='unknown','strict edit silently relaxed'
  before=engine.owned('flow-strict-fixture','motion-test-room')
  from fastapi import HTTPException
  try:await engine.allow_new('flow-strict-fixture',{'room_id':'motion-test-room','confirm_new_request':True,'selection_token':'token'})
  except HTTPException:pass
  else:raise AssertionError('release accepted without acknowledging prior possible charge')
  body_review={'room_id':'motion-test-room','confirm_new_request':True,'acknowledge_possible_prior_charge':True,'selection_token':'token'}
  old_task=f.task;f.task=SimpleNamespace(done=lambda:False)
  try:await engine.allow_new('flow-strict-fixture',body_review)
  except HTTPException:pass
  else:raise AssertionError('active run bypassed')
  f.task=old_task;selection['account_id']='other'
  try:await engine.allow_new('flow-strict-fixture',body_review)
  except HTTPException:pass
  else:raise AssertionError('wrong account released')
  selection['account_id']='account'
  record=await engine.allow_new('flow-strict-fixture',body_review)
  assert record['state']=='unknown'and record['result']==before['result']
  assert not f.unresolved()and record['saved_video_review']['prior_charge_status']=='unverified'
  await engine.allow_new('flow-strict-fixture',body_review)
  assert len(f.ledger.metadata('flow-strict-fixture')['review_events'])==1
  assert engine.owned('flow-strict-fixture','motion-test-room')['engine_diagnostics']==before['engine_diagnostics']
  # Reproduce an orphaned active slot after its task ended: only local bookkeeping
  # is retired; the unknown record/result/diagnostics remain unchanged.
  f.active='flow-strict-fixture';f.tasks[f.active]=f.task
  engine.owned('flow-strict-fixture','motion-test-room');assert f.active is None
  # A real live task must never be retired by reconciliation.
  f.active='flow-strict-fixture';real_task=f.task
  live=asyncio.create_task(asyncio.sleep(30));f.tasks[f.active]=live
  engine.owned('flow-strict-fixture','motion-test-room');assert f.active=='flow-strict-fixture'
  live.cancel();await asyncio.gather(live,return_exceptions=True)
  engine.owned('flow-strict-fixture','motion-test-room');assert f.active is None
  # Cancel a real child process while pipe draining raises. Cleanup must still
  # retire the queue slot so an explicitly confirmed new request can run.
  (repo/'child.py').write_text("import pathlib,time;pathlib.Path('running-marker').write_text('1');time.sleep(120)")
  processes=[]
  async def launch_broken_drain(*a,**kw):
   process=await launch(*a,**kw)
   if a[1:3]==('-m','gflow_cli'):
    async def broken():raise RuntimeError('pipe already being read')
    process.communicate=broken;processes.append(process)
   return process
  with patch.object(asyncio,'create_subprocess_exec',launch_broken_drain):
   await engine.submit({**body,'request_id':'flow-stop-fixture','analysis_prompt':''})
   for _ in range(300):
    if(repo/'running-marker').exists():break
    await asyncio.sleep(.02)
   assert(repo/'running-marker').exists()
   await f.stop('fixture stop')
  assert f.active is None and 'flow-stop-fixture'not in f.tasks and not f.busy()
  assert engine.owned('flow-stop-fixture','motion-test-room')['state']=='unknown'
  await asyncio.wait_for(processes[0].wait(),5)
  await engine.allow_new('flow-stop-fixture',body_review)
  (repo/'child.py').write_text(CLI)
  await engine.submit({**body,'request_id':'flow-after-stop-fixture','analysis_prompt':''});await f.task
  assert engine.owned('flow-after-stop-fixture','motion-test-room')['state']=='done'


 print('PASS 0.8s source stays unchanged; 4s Agent result probed/downloaded/accepted; same result rejected for strict edit; exact source/ref/prompt passed to owned CLI fixture; no live Flow')
asyncio.run(main())

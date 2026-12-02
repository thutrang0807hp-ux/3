"""Source-video editing via untouched original CLI; shares Flow account, gate and ledger."""
import asyncio,base64,hashlib,io,json,os,re,shutil,time
from pathlib import Path
from fastapi import HTTPException
from PIL import Image
UUID=re.compile(r'^[a-fA-F0-9]{8}(?:-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}$')
MODELS=('omni-1.2-flash','omni-1.2')

def json_result(text):
 decoder=json.JSONDecoder();found=[]
 for m in re.finditer(r'(?m)^\s*\{',text):
  try:value,_=decoder.raw_decode(text[m.end()-1:])
  except ValueError:continue
  if isinstance(value,dict)and (value.get('command')=='video edit' or value.get('status')=='fail'and isinstance(value.get('error'),dict)):found.append(value)
 if len(found)!=1:raise ValueError('CLI chưa trả đúng một báo cáo video edit; giữ lượt, không gửi lại.')
 return found[0]

class MotionFlow:
 def __init__(self,sources,flow):self.sources,self.flow=sources,flow
 def reconcile_inactive(self,rid):
  f=self.flow
  if f.active!=rid:return
  task=f.tasks.get(rid)or f.task
  if task is not None and not task.done():return
  # Only retire a local slot whose task is absent/done; remote outcome stays intact.
  row=f.lookup(rid)
  if row['state']not in ('done','failed','unknown','missing'):
   f.ledger.finish(rid,'unknown');f.ledger.set_metadata(rid,{'phase':'unknown','message':'Tiến trình trong app đã dừng; kết quả Flow chưa được xác minh.'})
  f.active=None;f.tasks.pop(rid,None);f.pinned_account=None;f.pinned_room=None;f.sent=False
 def owned(self,rid,room):
  self.flow.valid_id(rid);meta=self.flow.ledger.metadata(rid)
  if not meta.get('motion_edit')or meta.get('room_id')!=room:raise HTTPException(404,'Lượt chỉnh clip không thuộc phòng này.')
  self.reconcile_inactive(rid)
  analysis=self.flow.root/(rid+'.motion')/'motion-analysis.txt'
  return {**self.flow.lookup(rid),'upload_dialog':meta.get('upload_dialog'),'motion_analysis':analysis.read_text(encoding='utf8')[:16000]if analysis.is_file()else None}
 async def allow_new(self,rid,body):
  f=self.flow
  if body.get('confirm_new_request')is not True or body.get('acknowledge_possible_prior_charge')is not True:
   raise HTTPException(400,'Cần xác nhận lượt mới có thể tốn thêm credit; lượt cũ chưa được đối soát.')
  async with f.gate:
   self.owned(rid,body.get('room_id'))
   if f.busy():raise HTTPException(409,'Có lượt đang chạy thật; chưa cho phép gửi thêm.')
   record=self.owned(rid,body.get('room_id'));meta=f.ledger.metadata(rid)
   if not str(meta.get('room_id','')).startswith('motion-test-'):raise HTTPException(409,'Chỉ mở lượt mới cho lịch sử của công cụ test.')
   if record['state']!='unknown':raise HTTPException(409,'Lượt cũ không còn trạng thái chưa rõ; đọc lại trước.')
   selection=f.account_bridge.selection()if f.account_bridge else{}
   if not selection.get('available')or selection.get('account_id')!=meta.get('account_id')or body.get('selection_token')!=selection.get('token'):
    raise HTTPException(409,'Tài khoản đã đổi hoặc không khớp lượt cũ; chưa mở lượt mới.')
   # Reuse the shared ledger's explicit allow-new marker, without claiming a video
   # was saved, no result exists, no credit was spent, or the old job finished.
   review={'request_id':rid,'status':'explicit_new_request_authorized','allow_new_generation':True,'old_request_retry_allowed':False,'confirmed_at':time.time(),'account_id':meta['account_id'],'room_id':meta['room_id'],'prior_charge_status':'unverified','note':'Người dùng cho phép một lượt mới dù lượt cũ chưa rõ. Giữ nguyên trạng thái/kết quả/chi phí cũ; không tự gửi lại lượt cũ.'}
   if meta.get('saved_video_review',{}).get('allow_new_generation')is not True:
    f.ledger.set_metadata(rid,{'saved_video_review':review,'review_events':list(meta.get('review_events',[]))[-19:]+[review]})
   return self.owned(rid,body['room_id'])
 async def submit(self,body):
  f=self.flow;rid=body.get('request_id');f.valid_id(rid)
  from .motion_studio import text_id
  room=text_id(body.get('room_id'));scene=text_id(body.get('scene_id'));part=text_id(body.get('part'))
  clip=self.sources.record(body.get('clip_id'),room)
  if not str(clip.get('id','')).startswith('mclip-')or clip.get('scene_id')!=scene or clip.get('part_id')!=part:raise HTTPException(400,'Clip nguồn không khớp phòng/cảnh/phần.')
  prompt=body.get('prompt');model=body.get('model','omni-1.2-flash');refs=body.get('references')
  if body.get('confirm_send')is not True or model not in MODELS or not isinstance(prompt,str)or not prompt.strip()or len(prompt)>16000:raise HTTPException(400,'Cần xác nhận tạo video, model Omni và prompt hợp lệ.')
  if not isinstance(refs,list)or not 1<=len(refs)<=5:raise HTTPException(400,'Flow video edit nhận 1–5 ảnh tham khảo; giảm số ảnh trước khi gửi.')
  images=[];total=0
  for i,row in enumerate(refs):
   try:
    role=row['role'];mime=row['mime_type'];raw=base64.b64decode(row['data'],validate=True);total+=len(raw)
    if role not in ('person','outfit','product','background')or not 0<len(raw)<=6*1024**2 or total>24*1024**2:raise ValueError()
    with Image.open(io.BytesIO(raw))as image:
     if image.width*image.height>40_000_000:raise ValueError()
     actual=Image.MIME[image.format];image.verify()
    suffix={'image/png':'png','image/jpeg':'jpg','image/webp':'webp'}[actual]
    if mime!=actual:raise ValueError()
   except (KeyError,ValueError,TypeError,OSError):raise HTTPException(400,'Ảnh theo vai trò không hợp lệ.')from None
   images.append((f'{i+1:02d}-{role}.{suffix}',raw,role))
  source=self.sources.root/(clip['id']+'.mp4')
  if not source.is_file()or source.stat().st_size>100*1024**2:raise HTTPException(400,'Thiếu clip nguồn hoặc clip vượt 100 MB.')
  source_hash=hashlib.sha256(source.read_bytes()).hexdigest()
  mode=body.get('motion_mode','edit')
  if mode not in ('edit','agent'):raise HTTPException(400,'Sai chế độ Motion.')
  visibility=body.get('browser_visibility')
  if visibility is not None and (mode!='agent'or visibility not in ('headless','headed')):raise HTTPException(400,'Chế độ trình duyệt không hợp lệ.')
  aspect=body.get('agent_aspect')
  if aspect is not None and (mode!='agent'or aspect not in ('9:16','16:9')):raise HTTPException(400,'Tỷ lệ Agent không hợp lệ.')
  analysis_prompt=body.get('analysis_prompt','')
  if not isinstance(analysis_prompt,str)or len(analysis_prompt)>8000 or analysis_prompt and mode!='agent':raise HTTPException(400,'Prompt phân tích chỉ dùng cho Agent, tối đa 8.000 ký tự.')
  relaxed=mode=='agent'and body.get('allow_duration_mismatch')is True
  payload={'browser_visibility':visibility,'agent_aspect':aspect,'analysis_prompt':analysis_prompt,'motion_mode':mode,'allow_duration_mismatch':relaxed,'confirm_upload_terms':body.get('confirm_upload_terms')is True,'kind':'video','model':model,'room_id':room,'scene_id':scene,'part':part,'clip_id':clip['id'],'source_sha256':source_hash,'prompt':prompt.strip(),'references':[{'name':n,'role':r,'sha256':hashlib.sha256(b).hexdigest()}for n,b,r in images]}
  digest=hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()
  async with f.gate:
   existing=f.ledger.metadata(rid)
   if existing:
    if not existing.get('motion_edit')or existing.get('payload_sha256')!=digest:raise HTTPException(409,'Mã lượt đã dùng cho nội dung khác.')
    return self.owned(rid,room)
   selection=f.account_bridge.selection()if f.account_bridge else{}
   if not selection.get('available')or body.get('selection_token')!=selection.get('token'):raise HTTPException(409,'Tài khoản Flow đã chọn chưa sẵn sàng hoặc đã đổi.')
   if f.busy()or f.unresolved():raise HTTPException(409,'Flow đang chạy hoặc còn lượt chưa rõ; kiểm tra lượt đó trước.')
   binding=f.account_bridge.binding(selection['account_id'])
   if not binding:raise HTTPException(409,'Profile Flow đã chọn không còn dùng được.')
   payload['account_id']=selection['account_id']
   f.ledger.claim(rid,payload)
   f.ledger.set_metadata(rid,{'transport':'simple_flow','motion_edit':True,'payload_sha256':digest,'part':part,'engine':'gflow-cli-video-edit','phase':'preparing','message':'Đang chuẩn bị video edit qua tài khoản Flow đã chọn.','generation_not_started':True})
   folder=f.root/(rid+'.motion');folder.mkdir(exist_ok=True)
   try:
    shutil.copyfile(source,folder/'source-clip.mp4')
    for name,raw,_ in images:(folder/name).write_bytes(raw)
    (folder/'reference-map.json').write_text(json.dumps(payload['references']))
   except BaseException:
    f.ledger.finish(rid,'failed');raise
   f.active=rid;f.pinned_account=payload['account_id'];f.pinned_room=room;f.sent=False;f.cancel_reason=None;f.state='running'
   f.task=asyncio.create_task(self.run(rid,payload,clip,folder,binding));f.tasks[rid]=f.task
   return f.lookup(rid)
 async def run(self,rid,payload,clip,folder,binding):
  f=self.flow;process=None;started=False
  from .flow_gflow_cli import safe_log
  from .flow_cli_progress import CliProgress,communicate_live
  class Monitor(CliProgress):
   def observe(self,value):
    if value.get('event') in ('motion.analysis_sending','motion.analysis_wait','motion.analysis_ready'):
     messages={'motion.analysis_sending':'Tin 1/2: đang gửi yêu cầu phân tích hành động; chưa yêu cầu tạo video.','motion.analysis_wait':'Tin 1/2: đang chờ Agent phân tích video nguồn và ảnh.','motion.analysis_ready':'Đã nhận phân tích; chuẩn bị tin 2/2 để tạo đúng một video.'}
     f.phase(rid,'motion_analysis',messages[value['event']]);return
    if value.get('event') in ('motion.agent_ready','motion.agent_sending','migrated.agent_only.gate_approved'):
     messages={'motion.agent_ready':'Đã bật Agent, giữ clip và ảnh; đang chuẩn bị prompt và cấu hình.','motion.agent_sending':'Đang gửi yêu cầu Agent; chỉ phê duyệt một video của lượt này.','migrated.agent_only.gate_approved':'Đã phê duyệt một video trên Agent; đang chờ kết quả.'}
     f.phase(rid,'agent',messages[value['event']]);return
    if value.get('event')=='motion.submit_wait':
     f.phase(rid,'waiting_submit_ready','Flow chưa bật nút tạo; đang chờ tối đa 120 giây. Chưa bấm tạo, không gửi lại nguyên liệu.');return
    if value.get('event')=='motion.upload_terms_confirmed':
     f.phase(rid,'uploading','Đã tự xác nhận hộp quyền upload theo lựa chọn của bạn; tiếp tục cùng lượt tải lên.');return
    if value.get('event')=='motion.upload_dialog_wait':
     f.ledger.set_metadata(rid,{'upload_dialog':{'available':(folder/'upload-dialog.png').is_file(),'waiting':True}})
     f.phase(rid,'waiting_upload_confirmation','Flow đang mở hộp thoại chặn upload. Cửa sổ đã được đưa ra trước; đọc và xác nhận trực tiếp trên Flow. App tiếp tục cùng lượt, không tự bấm đồng ý.');return
    if value.get('event')=='motion.upload_dialog_closed':
     f.ledger.set_metadata(rid,{'upload_dialog':{'available':(folder/'upload-dialog.png').is_file(),'waiting':False}})
     f.phase(rid,'uploading','Hộp thoại đã đóng; đang chờ Flow xác nhận upload clip/ảnh.');return
    if value.get('event')=='migrated_video_edit.dispatch':value={**value,'event':'migrated.dispatch'}
    super().observe(value)
  monitor=Monitor(f,rid,None)
  try:
   from .motion_edit_runtime import runtime
   from .flow_cli_bundle import prepare_profile
   f.phase(rid,'opening','Đang mở CLI gốc video edit · clip nguồn và ảnh tham khảo.')
   repo=await asyncio.to_thread(runtime,f.data)
   await f.disconnect_browser()
   home,profile=await asyncio.to_thread(prepare_profile,f.data,payload['account_id'],binding)
   current=f.account_bridge.selection()
   if not current.get('available')or current.get('account_id')!=payload['account_id']or f.account_bridge.binding(payload['account_id'])!=binding:raise RuntimeError('Tài khoản đã đổi; chưa gọi Flow.')
   if hashlib.sha256((folder/'source-clip.mp4').read_bytes()).hexdigest()!=payload['source_sha256']:raise RuntimeError('Clip nguồn đã đổi; chưa gọi Flow.')
   for row in payload['references']:
    if hashlib.sha256((folder/row['name']).read_bytes()).hexdigest()!=row['sha256']:raise RuntimeError('Ảnh tham khảo đã đổi; chưa gọi Flow.')
   analysis_file=folder/'analysis-prompt.txt'
   if payload.get('analysis_prompt'):analysis_file.write_text(payload['analysis_prompt'],encoding='utf8')
   out=folder/'output';out.mkdir(exist_ok=True)
   ratio=payload.get('agent_aspect')or('9:16'if clip['height']>clip['width']else'16:9')
   args=[str(repo/'python.exe'),'-m','gflow_cli','video','edit','--profile',profile,'--model',payload['model'],'--aspect',ratio,'--resolution','720p','--project-name','SceneForge Motion Studio','--out-dir',str(out),'--json']
   for row in payload['references']:args+=['--ref',str(folder/row['name'])]
   args+=['--',str(folder/'source-clip.mp4'),payload['prompt']]
   env=dict(os.environ,GFLOW_CLI_HOME=str(home),GFLOW_CLI_UPDATE_CHECK='0',NO_COLOR='1',TERM='dumb',PYTHONUTF8='1',PYTHONUNBUFFERED='1',PYTHONNOUSERSITE='1',GFLOW_CLI_LOG_LEVEL='INFO',GFLOW_CLI_LOG_FORMAT='json')
   if payload.get('browser_visibility'):env['GFLOW_CLI_BROWSER_VISIBILITY']=payload['browser_visibility']
   env['SCENEFORGE_MOTION_UPLOAD_DIAGNOSTICS']=str(folder)
   env.pop('SCENEFORGE_MOTION_AGENT_ASPECT',None)
   if payload.get('agent_aspect'):env['SCENEFORGE_MOTION_AGENT_ASPECT']=payload['agent_aspect']
   env['SCENEFORGE_MOTION_AGENT']='1'if payload.get('motion_mode')=='agent'else'0'
   env.pop('SCENEFORGE_MOTION_ANALYSIS_PROMPT_FILE',None)
   if payload.get('analysis_prompt'):env['SCENEFORGE_MOTION_ANALYSIS_PROMPT_FILE']=str(analysis_file)
   env['SCENEFORGE_MOTION_CONFIRM_UPLOAD_TERMS']='1'if payload.get('confirm_upload_terms')else'0'
   env.pop('PYTHONPATH',None);env.pop('PYTHONHOME',None)
   f.ledger.set_metadata(rid,{'generation_not_started':False,'generation_granted':True,'cli':{'entrypoint':'-m gflow_cli video edit','profile':profile},'generation_settings':{'ratio':ratio,'model':payload['model']}})
   f.sent=True;started=True;f.phase(rid,'submitting','CLI đang gửi clip nguồn + ảnh + prompt lên Flow; không tự gửi lại.')
   try:
    process=await asyncio.create_subprocess_exec(*args,cwd=str(repo),env=env,stdin=asyncio.subprocess.DEVNULL,stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.PIPE,**({'creationflags':0x08000000}if os.name=='nt'else{}))
   except OSError:
    started=False;f.sent=False;raise
   stdout,stderr=await asyncio.wait_for(communicate_live(process,monitor),1200)
   text=stdout.decode(errors='replace');logs={'exit_code':process.returncode,'stdout':safe_log(text,payload['prompt']),'stderr':safe_log(stderr.decode(errors='replace'),payload['prompt'])}
   f.ledger.set_metadata(rid,{'engine_diagnostics':logs})
   result=json_result(text)
   if result.get('status')=='fail'and isinstance(result.get('error'),dict):
    error=result['error'];no_spend=error.get('charged')=='no'
    message=safe_log(str(error.get('detail')or error.get('title')or 'Flow video edit từ chối yêu cầu.'),payload['prompt'])
    f.ledger.set_metadata(rid,{'generation_not_started':no_spend,'provider_error':{'class':error.get('class'),'charged':error.get('charged'),'next_action':error.get('next_action')}})
    if no_spend:started=False;f.sent=False;f.ledger.set_metadata(rid,{'generation_granted':False})
    raise RuntimeError(message)
   if process.returncode or result.get('succeeded')is not True:raise RuntimeError('Flow chưa xác nhận chỉnh video thành công; giữ lượt để kiểm tra.')
   media=result.get('media_id')
   if not isinstance(media,str)or not UUID.fullmatch(media)or not monitor.project:raise RuntimeError('Kết quả chưa có định danh dự án/video hợp lệ.')
   if monitor.identity and monitor.identity['media_id']!=media:raise RuntimeError('Mã video trả về không khớp lượt đang theo dõi.')
   path=Path(result.get('local_path')or'').resolve()
   if not path.is_file()or not path.is_relative_to(out.resolve())or not 0<path.stat().st_size<=100*1024**2:raise RuntimeError('Tệp trả về không thuộc thư mục của lượt chỉnh clip.')
   info=await self.sources.probe(path)
   if not payload.get('allow_duration_mismatch')and (abs(info['duration']-clip['duration'])>.35 or abs(info['width']/info['height']-clip['width']/clip['height'])>.03):raise RuntimeError('Video kết quả không khớp thời lượng/tỉ lệ clip nguồn; giữ tệp để rà.')
   target=f.root/(rid+path.suffix);path.replace(target)
   identity={'media_id':media,'project_id':monitor.project,'workflow_id':(monitor.identity or{}).get('workflow_id')}
   saved={'file':target.name,'mime_type':'video/webm'if target.suffix=='.webm'else'video/mp4','sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'bytes':target.stat().st_size,'origin':'flow','kind':'video','model':payload['model'],'settings':{'ratio':ratio},'duration':info['duration'],'width':info['width'],'height':info['height'],'source_duration':clip['duration'],'motion_mode':payload.get('motion_mode','edit'),'motion_edit':True,'provider_identity':identity,**{k:payload[k]for k in ('room_id','scene_id','part','account_id')}}
   f.ledger.set_metadata(rid,{'provider_task':{**identity,'association_confirmed':True,'state':'complete'},'phase':'complete','message':'Đã nhận video chỉnh sửa về đúng cảnh.'});f.ledger.finish(rid,'done',saved);f.state='ready';f.message='Đã nhận video chỉnh sửa về đúng cảnh.'
  except BaseException as error:
   f.ledger.finish(rid,'unknown'if started else'failed')
   message='Đã dừng trong app; kiểm tra lượt Flow trước khi tạo lại.'if isinstance(error,asyncio.CancelledError)else safe_log(str(error),payload['prompt'])
   f.ledger.set_metadata(rid,{'message':message,'generation_not_started':not started,'phase':'unknown'if started else'failed'});f.state='unknown'if started else'failed';f.message=message
   if isinstance(error,asyncio.CancelledError):raise
  finally:
   try:
    if process and process.returncode is None:
     try:process.kill()
     except ProcessLookupError:pass
     try:await asyncio.wait_for(process.communicate(),5)
     except Exception:pass
   finally:
    # A pipe-drain failure must never strand the active queue slot after cancel.
    f.tasks.pop(rid,None)
    if f.active==rid:f.active=None;f.pinned_account=None;f.pinned_room=None;f.sent=False

def install_motion_flow(app,sources,flow):
 service=MotionFlow(sources,flow);sources.flow_edit_available=True
 @app.get('/local-api/motion-studio/upload-support')
 async def upload_support():return {'upload_dialog_wait':True,'confirm_upload_terms':True,'version':229,'motion_auto_approval_cap':15,'motion_browser_visibility':True,'agent_framing':True,'settled_motion_stop':True,'existing_agent_defaults':True,'agent_motion':True,'flexible_result_duration':True,'two_turn_prompt':True,'explicit_new_request':True}
 @app.post('/local-api/motion-studio/jobs')
 async def submit(body:dict):return await service.submit(body)
 @app.get('/local-api/motion-studio/jobs/{rid}')
 async def read(rid:str,room_id:str):return service.owned(rid,room_id)
 @app.post('/local-api/motion-studio/jobs/{rid}/allow-new')
 async def allow_new(rid:str,body:dict):return await service.allow_new(rid,body)
 @app.get('/local-api/motion-studio/jobs/{rid}/file')
 async def file(rid:str,room_id:str):service.owned(rid,room_id);return flow.file(rid)
 @app.get('/local-api/motion-studio/jobs/{rid}/upload-dialog')
 async def upload_dialog(rid:str,room_id:str):
  from fastapi.responses import FileResponse
  service.owned(rid,room_id);path=flow.root/(rid+'.motion')/'upload-dialog.png'
  if not path.is_file():raise HTTPException(404,'Chưa có ảnh hộp thoại upload cho lượt này.')
  return FileResponse(path,media_type='image/png',headers={'Cache-Control':'no-store'})
 @app.post('/local-api/motion-studio/stop')
 async def stop(body:dict):
  service.owned(body.get('request_id'),body.get('room_id'))
  if flow.active==body.get('request_id'):await flow.stop('Dừng Motion Studio')
  return service.owned(body.get('request_id'),body.get('room_id'))
 return service

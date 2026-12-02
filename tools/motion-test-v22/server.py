"""Independent experiment UI; reuse an already-running SceneForge companion only.
No imports of the SceneForge project/analysis pipeline; standard library only.
"""
import concurrent.futures,hashlib,http.cookiejar,json,mimetypes,os,re,secrets,shutil,subprocess,threading,time,webbrowser
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib import request,error,parse

BASE=Path(__file__).resolve().parent
DATA=Path(os.environ.get('MOTION_TEST_DATA',str(Path(os.environ.get('LOCALAPPDATA',Path.home()))/'SceneForge-Motion-Test-V22')))
ID=re.compile(r'^[a-f0-9-]{36}$')
class Bridge:
 def __init__(self):self.url=None;self.client=None;self.lock=threading.RLock()
 def connect(self,url):
  p=parse.urlsplit(url)
  if p.scheme!='http' or p.hostname not in ('127.0.0.1','localhost') or not p.port or p.username or p.password or p.path not in ('','/') or p.query or p.fragment:raise ValueError('Chỉ dùng địa chỉ http://127.0.0.1:PORT của SceneForge đang chạy.')
  with self.lock:
   client=request.build_opener(request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
   with client.open(url.rstrip('/')+'/local-api/health',timeout=3)as r:health=json.load(r)
   if health.get('service')!='sceneforge-local':raise ValueError('Địa chỉ này không phải SceneForge companion.')
   with client.open(url.rstrip('/')+'/',timeout=10)as r:r.read(1024)
   self.url=url.rstrip('/');self.client=client
  return self.call('/local-api/motion-studio/status')
 def call(self,path,body=None,headers=None,binary=False):
  with self.lock:
   if not self.client:raise ValueError('Mở SceneForge và kết nối companion trước.')
   hdr={'X-SceneForge-Local':'1',**(headers or{})}
   if isinstance(body,dict):body=json.dumps(body).encode();hdr['Content-Type']='application/json'
   req=request.Request(self.url+path,data=body,headers=hdr)
   try:
    with self.client.open(req,timeout=180)as r:raw=r.read();return raw if binary else json.loads(raw)
   except error.HTTPError as e:
    try:detail=json.load(e).get('detail',str(e))
    except Exception:detail=str(e)
    raise ValueError(str(detail))from None
 def discover(self):
  candidates=set()
  for root in [Path.home()/'.sceneforge-local',Path(os.environ.get('SCENEFORGE_LOCAL_DATA','/nonexistent'))]:
   try:candidates.add(int(json.loads((root/'instance.json').read_text())['port']))
   except (OSError,ValueError,KeyError):pass
  if os.name=='nt':
   result=subprocess.run(['netstat','-ano','-p','tcp'],capture_output=True,text=True,creationflags=0x08000000,timeout=10)
   for line in result.stdout.splitlines():
    m=re.search(r'127\.0\.0\.1:(\d+)\s+\S+\s+LISTENING',line)
    if m:candidates.add(int(m[1]))
  def probe(port):
   try:
    with request.urlopen('http://127.0.0.1:'+str(port)+'/local-api/health',timeout=1)as r:
     if json.load(r).get('service')=='sceneforge-local':return port
   except Exception:pass
  with concurrent.futures.ThreadPoolExecutor(max_workers=12)as pool:
   found=[p for p in pool.map(probe,sorted(candidates))if p]
  if len(found)!=1:raise ValueError('Không tìm thấy duy nhất một SceneForge đang chạy. Mở app hoặc nhập URL companion thủ công.')
  return 'http://127.0.0.1:'+str(found[0])

class RunCancelled(Exception):pass

class Lab:
 def __init__(self,root=DATA):
  self.root=Path(root);(self.root/'assets').mkdir(parents=True,exist_ok=True);(self.root/'runs').mkdir(exist_ok=True)
  self.bridge=Bridge();self.lock=threading.RLock();self.active=None;self.cancellations={};self.running_rows={}
 def asset(self,key):
  if not ID.fullmatch(str(key)):raise ValueError('Sai mã tệp.')
  meta=json.loads((self.root/'assets'/key/'meta.json').read_text());return meta,self.root/'assets'/key/'file'
 def upload(self,raw,name,mime):
  if not raw or len(raw)>128*1024**2:raise ValueError('Tệp rỗng hoặc vượt 128 MB.')
  if mime not in ('image/png','image/jpeg','image/webp','video/mp4','video/webm','video/quicktime'):raise ValueError('Dùng MP4/MOV/WebM hoặc PNG/JPEG/WebP.')
  if mime.startswith('image/')and len(raw)>6*1024**2:raise ValueError('Mỗi ảnh tối đa 6 MB.')
  key=secrets.token_hex(16);key=f'{key[:8]}-{key[8:12]}-{key[12:16]}-{key[16:20]}-{key[20:]}'
  folder=self.root/'assets'/key;folder.mkdir();(folder/'file').write_bytes(raw)
  meta=dict(id=key,name=Path(name).name,mime=mime,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest());(folder/'meta.json').write_text(json.dumps(meta));return meta
 def get(self,key):
  if not ID.fullmatch(str(key)):raise ValueError('Sai mã lượt.')
  return json.loads((self.root/'runs'/key/'run.json').read_text(encoding='utf8'))
 def save(self,row):
  with self.lock:
   file=self.root/'runs'/row['id']/'run.json';temp=file.with_suffix('.tmp');temp.write_text(json.dumps(row,ensure_ascii=False,indent=2),encoding='utf8');temp.replace(file)
 def history(self):
  return sorted([json.loads(p.read_text(encoding='utf8'))for p in (self.root/'runs').glob('*/run.json')],key=lambda r:r['created'],reverse=True)
 def blockers(self):
  status=self.bridge.call('/local-api/flow/simple/status');own={r['request_id']:r for r in self.history()}
  return {'active_request':status.get('active_request'),'selection':status.get('selection'),
   'unresolved':[{**r,'local_run':own.get(r['id'],{}).get('id'),'local_mode':own.get(r['id'],{}).get('mode'),'can_allow_new':r['id']in own and own[r['id']]['room_id']==r.get('room_id')}for r in status.get('unresolved',[])]}
 def allow_new(self,key,body):
  if body.get('confirm_new_request')is not True or body.get('acknowledge_possible_prior_charge')is not True:raise ValueError('Cần xác nhận tạo mới có thể tốn thêm credit.')
  if self.active:raise ValueError('Đang có lượt chạy thật, chưa gửi thêm.')
  row=self.get(key);status=self.bridge.call('/local-api/flow/simple/status')
  if status.get('active_request')==row['request_id']and row.get('cancel_requested'):
   self.control_stop(row);status=self.bridge.call('/local-api/flow/simple/status')
  if status.get('active_request'):raise ValueError('Flow đang xử lý một lượt; chưa gửi thêm.')
  record=self.bridge.call('/local-api/motion-studio/jobs/'+row['request_id']+'/allow-new',{'room_id':row['room_id'],'confirm_new_request':True,'acknowledge_possible_prior_charge':True,'selection_token':status.get('selection',{}).get('token')})
  row['record']=record;row['new_request_authorized']=True;self.save(row);return self.blockers()
 def create(self,body):
  import uuid
  with self.lock:
   if self.active:raise ValueError('Đang xử lý một lượt thử nghiệm; đợi kết quả hoặc kiểm tra lượt đó.')
   if body.get('confirm')is not True:raise ValueError('Mỗi lượt cần xác nhận riêng.')
   source,_=self.asset(body.get('source'));start=float(body['start']);end=float(body['end']);refs=body.get('references',[]);prompt=body.get('prompt','');analysis_prompt=body.get('analysis_prompt','')
   if not source['mime'].startswith('video/')or not 0<=start<end or not .2<=end-start<=15:raise ValueError('Đoạn thử nghiệm phải dài 0,2–15 giây. Không tự đổi thời lượng.')
   if not 1<=len(refs)<=5:raise ValueError('Đường video edit hiện có nhận 1–5 ảnh; không tự bỏ ảnh.')
   if not isinstance(prompt,str)or not prompt.strip()or len(prompt)>16000:raise ValueError('Prompt cần có nội dung, tối đa 16.000 ký tự.')
   if body.get('mode')not in ('Motion1','V1','V2.2','Custom')or body.get('model')!='omni-1.2-flash':raise ValueError('Chế độ/model chưa được đường video edit hiện tại hỗ trợ.')
   if analysis_prompt:raise ValueError('Bản test này chỉ gửi một tin nhắn; không nhận prompt phân tích riêng.')
   aspect=body.get('aspect','9:16')
   if aspect not in ('9:16','16:9'):raise ValueError('Chọn tỷ lệ 9:16 hoặc 16:9.')
   visibility=body.get('browser_visibility','headless')
   if visibility not in ('headless','headed'):raise ValueError('Chế độ trình duyệt không hợp lệ.')
   plan=[]
   for ref in refs:
    meta,_=self.asset(ref.get('asset'))
    if ref.get('role')not in ('person','outfit','product','background')or not meta['mime'].startswith('image/'):raise ValueError('Ảnh/vai trò không hợp lệ.')
    plan.append({**ref,'file':meta})
   status=self.bridge.call('/local-api/flow/simple/status');selection=status.get('selection',{})
   if not selection.get('available')or selection.get('account_id')!=body.get('account'):raise ValueError('Tài khoản đã đổi/chưa sẵn sàng. Đọc lại tài khoản trước khi tạo.')
   if status.get('active_request'):raise ValueError('Flow đang chạy một lượt thật; chờ hoàn tất trước khi gửi thêm.')
   if status.get('unresolved'):raise ValueError('Lượt cũ chưa rõ đang khóa hàng đợi. Chọn Tạo lượt mới bên dưới để xác nhận tiếp tục và giữ lịch sử cũ.')
   key=str(uuid.uuid4());(self.root/'runs'/key).mkdir()
   row=dict(id=key,request_id='flow-'+str(uuid.uuid4()),room_id='motion-test-'+key,created=time.time(),motion_mode='agent',allow_duration_mismatch=True,confirm_upload_terms=body.get('confirm_upload_terms')is True,state='preparing',message='Đang tải/cắt đoạn nguồn; chưa gửi tạo Flow.',source=source,start=start,end=end,references=plan,prompt=prompt,analysis_prompt=analysis_prompt,mode=body['mode'],model=body['model'],account={k:v for k,v in selection.items()if k!='token'},settings={'aspect':aspect,'browser_visibility':visibility},rating={},elapsed=0)
   self.save(row);self.active=key;self.cancellations[key]=threading.Event();self.running_rows[key]=row
   threading.Thread(target=self.execute,args=(row,selection['token']),daemon=True).start();return row
 def control_stop(self,row):
  # Independent connection: a slow upload/poll must not hold stop behind Bridge.lock.
  control=Bridge();control.connect(self.bridge.url)
  return control.call('/local-api/motion-studio/stop',{'request_id':row['request_id'],'room_id':row['room_id']})
 def stop(self,key):
  with self.lock:
   row=self.running_rows.get(key)or self.get(key)
   if row['state']in ('done','failed','unknown','missing','cancelled'):return row
   flag=self.cancellations.get(key)
   if not flag:raise ValueError('Lượt không chạy trong phiên này; đọc lại trạng thái trước.')
   flag.set();row['cancel_requested']=True;row['message']='Đang dừng lượt; không gửi thêm thao tác tạo.';self.save(row)
   dispatched=row.get('job_dispatched',False)
  if dispatched:
   try:
    record=self.control_stop(row)
    with self.lock:row['stop_record']=record;self.save(row)
   except Exception as e:
    # A job POST may not have arrived yet. The worker checks the flag again
    # immediately after its POST returns, and will send stop then.
    with self.lock:row['stop_error']=str(e);self.save(row)
  return self.get(key)
 def check_cancelled(self,row):
  if self.cancellations[row['id']].is_set():raise RunCancelled()
 def finish_cancel(self,row,submitted):
  if submitted:
   try:
    record=row.get('stop_record')or self.control_stop(row);self.apply(row,record)
    if row['state']not in ('done','failed','unknown','missing','cancelled'):
     row.update(state='unknown',message='Đã yêu cầu dừng trong app; chưa xác minh kết quả trên Flow. Không tự gửi lại.')
   except Exception as e:row.update(state='unknown',message='Đã yêu cầu dừng; chưa xác minh được trạng thái Flow: '+str(e))
  else:row.update(state='cancelled',message='Đã hủy trước khi gửi lệnh tạo video.')
  row['elapsed']=round(time.time()-row['created'],1);self.save(row)
 def execute(self,row,token):
  import base64
  submitted=False
  try:
   self.check_cancelled(row)
   _,source=self.asset(row['source']['id'])
   info=self.bridge.call('/local-api/motion-studio/sources',source.read_bytes(),{'Content-Type':row['source']['mime'],'X-Motion-Room':row['room_id']})
   self.check_cancelled(row)
   clip=self.bridge.call('/local-api/motion-studio/clips',{'source_id':info['id'],'room_id':row['room_id'],'scene_id':'test','part_id':'a','start':row['start'],'end':row['end']})
   self.check_cancelled(row)
   row['clip']=clip
   raw=self.bridge.call('/local-api/motion-studio/clips/'+clip['id']+'?room_id='+row['room_id'],binary=True)
   (self.root/'runs'/row['id']/'source.mp4').write_bytes(raw)
   self.check_cancelled(row)
   refs=[]
   for ref in row['references']:
    meta,file=self.asset(ref['asset']);refs.append({'role':ref['role'],'mime_type':meta['mime'],'data':base64.b64encode(file.read_bytes()).decode()})
   with self.lock:
    self.check_cancelled(row)
    row.update(state='submitting',message='Đang gửi clip + ảnh theo vai trò + prompt. Không tự gửi lại.',job_dispatched=True);self.save(row);submitted=True
   record=self.bridge.call('/local-api/motion-studio/jobs',{'request_id':row['request_id'],'room_id':row['room_id'],'scene_id':'test','part':'a','clip_id':clip['id'],'prompt':row['prompt'],'analysis_prompt':row.get('analysis_prompt',''),'references':refs,'model':row['model'],'agent_aspect':row.get('settings',{}).get('aspect','9:16'),'browser_visibility':row.get('settings',{}).get('browser_visibility','headless'),'motion_mode':'agent','allow_duration_mismatch':True,'confirm_upload_terms':row.get('confirm_upload_terms',False),'confirm_send':True,'selection_token':token})
   self.check_cancelled(row)
   self.apply(row,record)
   for _ in range(400):
    if row['state']in ('done','failed','unknown','missing','cancelled'):break
    if self.cancellations[row['id']].wait(1):raise RunCancelled()
    self.refresh(row)
   else:row.update(state='unknown',message='Hết thời gian theo dõi. Chỉ đọc lại trạng thái, không tự gửi tạo lại.');self.save(row)
  except RunCancelled:self.finish_cancel(row,submitted)
  except Exception as e:
   if self.cancellations[row['id']].is_set():self.finish_cancel(row,submitted);return
   row.update(state='unknown'if submitted else'failed',message=str(e),elapsed=round(time.time()-row['created'],1));self.save(row)
  finally:
   with self.lock:
    if self.active==row['id']:self.active=None
    self.cancellations.pop(row['id'],None);self.running_rows.pop(row['id'],None)
 def apply(self,row,record):
  row['rating']=self.get(row['id']).get('rating',{})
  row.update(state=record.get('state','unknown'),message=record.get('message')or record.get('phase')or'Đang chờ Flow',record=record,elapsed=round(time.time()-row['created'],1))
  if record.get('upload_dialog',{} )and record['upload_dialog'].get('available'):
   try:
    raw=self.bridge.call('/local-api/motion-studio/jobs/'+row['request_id']+'/upload-dialog?room_id='+row['room_id'],binary=True)
    (self.root/'runs'/row['id']/'dialog.png').write_bytes(raw);row['has_upload_dialog']=True
   except Exception:pass
  if row['state']=='done':
   raw=self.bridge.call('/local-api/motion-studio/jobs/'+row['request_id']+'/file?room_id='+row['room_id'],binary=True)
   result=record.get('result',{});expected=result.get('sha256')
   if not raw or expected and hashlib.sha256(raw).hexdigest()!=expected:raise ValueError('Tệp video không khớp kết quả backend; chưa nhận làm kết quả.')
   target=self.root/'runs'/row['id']/'result.mp4';temp=target.with_suffix('.tmp');temp.write_bytes(raw);temp.replace(target)
   row['result_mime']=result.get('mime_type','video/mp4');row['message']='Đã nhận video. So sánh với đoạn nguồn bên cạnh.';row['result_sha256']=hashlib.sha256(raw).hexdigest()
  self.save(row)
 def refresh(self,row):
  if row['state']=='cancelled':return row
  record=self.bridge.call('/local-api/motion-studio/jobs/'+row['request_id']+'?room_id='+row['room_id']);self.apply(row,record);return row

def serve(lab,port=0,open_browser=True):
 token=secrets.token_urlsafe(24)
 class Handler(BaseHTTPRequestHandler):
  def log_message(self,*args):pass
  def respond(self,value,status=200,mime='application/json'):
   raw=value if isinstance(value,bytes)else json.dumps(value,ensure_ascii=False).encode();self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(raw)));self.send_header('Content-Security-Policy',"frame-ancestors 'none'");self.send_header('Referrer-Policy','no-referrer');self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(raw)
  def handle_api(self):
   try:
    host=self.headers.get('Host');origin=self.headers.get('Origin')
    if host!='127.0.0.1:'+str(self.server.server_port)or origin and origin!='http://'+host:raise ValueError('Chỉ truy cập từ cửa sổ công cụ thử nghiệm.')
    path=parse.urlsplit(self.path).path
    if self.command=='GET':
     if path=='/':return self.respond((BASE/'index.html').read_bytes().replace(b'__SESSION_TOKEN__',token.encode()),mime='text/html; charset=utf-8')
     if path=='/app.js':return self.respond((BASE/'app.js').read_bytes(),mime='text/javascript; charset=utf-8')
     if path=='/api/runs':return self.respond(lab.history())
     match=re.fullmatch(r'/api/assets/([a-f0-9-]{36})',path)
     if match:
      meta,file=lab.asset(match[1]);return self.respond(file.read_bytes(),mime=meta['mime'])
     match=re.fullmatch(r'/api/runs/([a-f0-9-]{36})/dialog',path)
     if match:return self.respond((lab.root/'runs'/match[1]/'dialog.png').read_bytes(),mime='image/png')
     match=re.fullmatch(r'/api/runs/([a-f0-9-]{36})/(source|result)',path)
     if match:return self.respond((lab.root/'runs'/match[1]/(match[2]+'.mp4')).read_bytes(),mime=lab.get(match[1]).get('result_mime','video/mp4')if match[2]=='result'else'video/mp4')
     raise ValueError('Không có tài nguyên này.')
    if self.headers.get('X-Motion-Test')!=token:raise ValueError('Phiên công cụ đã đổi. Tải lại trang.')
    size=int(self.headers.get('Content-Length','0'))
    if not 0<size<=128*1024**2:raise ValueError('Yêu cầu rỗng/quá lớn.')
    raw=self.rfile.read(size)
    if path=='/api/assets':return self.respond(lab.upload(raw,parse.unquote(self.headers.get('X-File-Name','file')),self.headers.get('Content-Type','')))
    body=json.loads(raw)
    if path=='/api/shutdown':
     if lab.active:raise ValueError('Đang xử lý lượt. Đợi xong trước khi đóng công cụ.')
     threading.Thread(target=self.server.shutdown,daemon=True).start();return self.respond({'closed':True})
    if path=='/api/connect':
     if lab.active:raise ValueError('Đang xử lý lượt; không đổi companion giữa lượt.')
     url=body.get('url')or lab.bridge.discover();status=lab.bridge.connect(url)
     if not status.get('automatic_flow_edit'):raise ValueError('Companion chưa hỗ trợ video edit. Cần bản có Motion video edit (.208 trở lên).')
     try:support=lab.bridge.call('/local-api/motion-studio/upload-support')
     except Exception:raise ValueError('Cần cập nhật companion SceneForge .213 để xử lý hộp thoại upload; bản test riêng không tự sửa file app.')from None
     if not support.get('agent_motion')or not support.get('flexible_result_duration'):raise ValueError('Cần companion .217 để dùng clip + ảnh qua Agent và nhận video khác thời lượng nguồn.')
     if support.get('motion_auto_approval_cap',0)<15:raise ValueError('Cần companion .229 để tự duyệt tối đa 15 credit.')
     if not support.get('motion_browser_visibility'):raise ValueError('Cần companion .228 để chạy nền không hiện trình duyệt.')
     if not support.get('agent_framing'):raise ValueError('Cần companion .227 để tự đặt tỷ lệ khung hình.')
     if not support.get('settled_motion_stop'):raise ValueError('Cần companion .226 để cập nhật hàng đợi sau khi dừng Motion.')
     if not support.get('existing_agent_defaults'):raise ValueError('Cần companion .225 để gửi trực tiếp với cấu hình Agent đã chọn trên Flow.')
     if not support.get('explicit_new_request'):raise ValueError('Cần companion .220 để xác nhận lượt mới trực tiếp trong bản test.')
     return self.respond({'url':url,'status':status})
    if path=='/api/blockers':return self.respond(lab.blockers())
    if path=='/api/allow-new':return self.respond(lab.allow_new(body.get('run_id'),body))
    if path=='/api/accounts':
     status=lab.bridge.call('/local-api/status');flow=lab.bridge.call('/local-api/flow/simple/status');return self.respond({'accounts':[a for a in status.get('accounts',[])if a.get('service')=='flow'],'flow':flow})
    if path=='/api/account':
     if lab.active:raise ValueError('Đang thử nghiệm; không đổi tài khoản.')
     return self.respond(lab.bridge.call('/local-api/accounts/use',{'id':body['id']}))
    if path=='/api/runs':return self.respond(lab.create(body),201)
    match=re.fullmatch(r'/api/runs/([a-f0-9-]{36})/(refresh|rating|stop)',path)
    if match:
     row=lab.get(match[1])
     if match[2]=='stop':return self.respond(lab.stop(row['id']))
     if match[2]=='refresh':
      if lab.active==row['id']:return self.respond(row)
      row=lab.refresh(row)
     else:
      row['rating']={str(k)[:80]:str(v)[:2000]for k,v in body.items()};lab.save(row)
     return self.respond(row)
    raise ValueError('Không có thao tác này.')
   except Exception as e:self.respond({'detail':str(e)},400)
  do_GET=handle_api
  do_POST=handle_api
 server=ThreadingHTTPServer(('127.0.0.1',port),Handler)
 if open_browser:threading.Timer(.4,lambda:webbrowser.open('http://127.0.0.1:'+str(server.server_port))).start()
 return server

if __name__=='__main__':
 lab=Lab()
 # Restart never resends an interrupted operation. History can be read/refreshed explicitly.
 for row in lab.history():
  if row['state']not in ('done','failed','unknown','missing','cancelled'):
   row.update(state='unknown',message='Công cụ đã đóng giữa lượt. Kết nối và đọc lại trạng thái; không tự gửi lại.');lab.save(row)
 server=serve(lab);(lab.root/'tool-instance.json').write_text(json.dumps({'port':server.server_port}));print('Motion Studio Test V2.4.15 Single Message: http://127.0.0.1:'+str(server.server_port),flush=True);print('History: '+str(lab.root),flush=True)
 try:server.serve_forever()
 except KeyboardInterrupt:pass
 finally:server.server_close()

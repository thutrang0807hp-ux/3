"""Independent lab browser -> authenticated companion fixture -> real ffmpeg cut.
No Google request, no credit spend. Existing MotionFlow CLI integration tested separately.
"""
import base64,hashlib,importlib.util,io,json,re,subprocess,tempfile,threading,time
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib import request
from PIL import Image
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('lab',ROOT/'tools/motion-test-v22/server.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
with tempfile.TemporaryDirectory()as folder:
 root=Path(folder);video=root/'input.mp4';subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=s=180x320:d=5','-c:v','libx264','-pix_fmt','yuv420p',str(video)],check=True)
 calls=[];jobs={};uploads={};pngs=[];unresolved=[]
 for c in ['red','blue','green','yellow','purple']:
  b=io.BytesIO();Image.new('RGB',(32,48),c).save(b,format='PNG');pngs.append(b.getvalue())
 selection={'available':True,'account_id':'account','account_name':'Fixture Flow','token':'fixture-token'}
 scenario={'hold':False}
 class Upstream(BaseHTTPRequestHandler):
  def log_message(self,*a):pass
  def send(self,v,mime='application/json',code=200):
   raw=v if isinstance(v,bytes)else json.dumps(v).encode();self.send_response(code);self.send_header('Content-Type',mime);self.send_header('Set-Cookie','session=fixture; Path=/local-api');self.end_headers();self.wfile.write(raw)
  def do_GET(self):
   if self.path=='/local-api/health':return self.send({'service':'sceneforge-local'})
   if self.path=='/':return self.send(b'<html>Companion fixture</html>','text/html')
   assert self.headers.get('Cookie')=='session=fixture','bridge cookie missing'
   if self.path=='/local-api/motion-studio/upload-support':return self.send({'upload_dialog_wait':True,'confirm_upload_terms':True,'version':229,'motion_auto_approval_cap':15,'motion_browser_visibility':True,'agent_framing':True,'settled_motion_stop':True,'agent_motion':True,'flexible_result_duration':True,'existing_agent_defaults':True,'two_turn_prompt':True,'explicit_new_request':True})
   if self.path=='/local-api/motion-studio/status':return self.send({'automatic_flow_edit':True})
   if self.path=='/local-api/status':return self.send({'accounts':[{'service':'flow','id':'account','name':'Fixture Flow'}]})
   if self.path=='/local-api/flow/simple/status':return self.send({'selection':selection,'active_request':None,'unresolved':unresolved})
   if self.path.startswith('/local-api/motion-studio/clips/'):return self.send((root/'cut.mp4').read_bytes(),'video/mp4')
   if '/jobs/'in self.path:
    rid=self.path.split('/jobs/')[1].split('/')[0].split('?')[0];row=jobs[rid]
    if '/file?'in self.path:return self.send((root/(rid+'.mp4')).read_bytes(),'video/mp4')
    if row['state']=='running'and not scenario['hold']:row['state']='done'
    return self.send(row)
   raise AssertionError(self.path)
  def do_POST(self):
   assert self.headers.get('Cookie')=='session=fixture'and self.headers.get('X-SceneForge-Local')=='1'
   raw=self.rfile.read(int(self.headers['Content-Length']));calls.append(self.path)
   if self.path=='/local-api/motion-studio/sources':
    assert raw==video.read_bytes();uploads['room']=self.headers['X-Motion-Room'];return self.send({'id':'source'})
   body=json.loads(raw)
   if self.path=='/local-api/motion-studio/stop':
    assert body['request_id']in jobs and body['room_id'].startswith('motion-test-')
    jobs[body['request_id']].update(state='unknown',message='Đã dừng trong app; kiểm tra lượt Flow trước khi tạo lại.')
    return self.send(jobs[body['request_id']])
   if self.path.endswith('/allow-new'):
    rid=self.path.split('/jobs/')[1].split('/')[0];assert body['acknowledge_possible_prior_charge']is True and body['confirm_new_request']is True
    unresolved[:]=[r for r in unresolved if r['id']!=rid];return self.send({'state':'unknown','saved_video_review':{'allow_new_generation':True}})
   if self.path=='/local-api/accounts/use':return self.send({'ok':True})
   if self.path=='/local-api/motion-studio/clips':
    assert body['start']==1 and body['end']==4 and body['room_id']==uploads['room']
    subprocess.run(['ffmpeg','-v','error','-y','-ss','1','-i',str(video),'-t','3','-c:v','libx264','-pix_fmt','yuv420p',str(root/'cut.mp4')],check=True)
    return self.send({'id':'cut','duration':3,'width':180,'height':320})
   if self.path=='/local-api/motion-studio/jobs':
    assert body['motion_mode']=='agent'and body['allow_duration_mismatch']is True
    assert not body.get('analysis_prompt'),'single-message tool sent analysis prompt'
    assert body['agent_aspect']in ('9:16','16:9')and body['browser_visibility']in ('headless','headed')
    assert body['clip_id']=='cut'and body['model']=='omni-1.2-flash'and body['confirm_send']is True
    refs=body['references'];assert [r['role']for r in refs]==['person','person','outfit','product','background']
    assert [base64.b64decode(r['data'])for r in refs]==pngs
    assert body['selection_token']=='fixture-token'and '[REFERENCE_MAPPING]'not in body['prompt']
    rid=body['request_id'];data=(root/'cut.mp4').read_bytes();(root/(rid+'.mp4')).write_bytes(data)
    jobs[rid]={'state':'running','message':'Fixture provider processing','result':{'mime_type':'video/mp4','sha256':hashlib.sha256(data).hexdigest()}}
    return self.send(jobs[rid])
   raise AssertionError(self.path)
 upstream=ThreadingHTTPServer(('127.0.0.1',0),Upstream);threading.Thread(target=upstream.serve_forever,daemon=True).start()
 lab=module.Lab(root/'lab');server=module.serve(lab,open_browser=False);threading.Thread(target=server.serve_forever,daemon=True).start();errors=[]
 with sync_playwright()as pw:
  browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=browser.new_page(viewport={'width':1280,'height':1000});page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',lambda d:d.accept())
  page.goto('http://127.0.0.1:'+str(server.server_port))
  lab.bridge.discover=lambda:(_ for _ in ()).throw(ValueError('Không tìm thấy duy nhất một SceneForge đang chạy.'))
  page.locator('#connect').click();expect(page.locator('#connection')).to_contain_text('Kết nối thất bại: Không tìm thấy')
  expect(page.locator('#connect')).to_be_enabled();expect(page.locator('#generate')).to_be_disabled();assert not jobs
  page.locator('#companion').fill('http://127.0.0.1:'+str(upstream.server_port));page.locator('#connect').click();expect(page.locator('#connection')).to_contain_text('Sẵn sàng')
  expect(page.locator('#connection')).to_contain_text('Đã kết nối http://127.0.0.1:'+str(upstream.server_port))
  expect(page.locator('#connect')).to_be_enabled()
  expect(page.locator('#aspect')).to_have_value('9:16');expect(page.locator('#backgroundBrowser')).to_be_checked()
  page.locator('#videoFile').set_input_files(str(video));page.wait_for_function('document.querySelector("#sourcePreview").duration>0');page.locator('#start').fill('1');page.locator('#end').fill('4')
  page.locator('#addPerson').click()
  for group,raw in zip(['person-1','person-2','outfit','product','background'],pngs):
   page.locator('[data-group="'+group+'"] [data-upload]').set_input_files({'name':group+'.png','mimeType':'image/png','buffer':raw});page.wait_for_function('(g)=>!!document.querySelector(`[data-group="${g}"] img`)',arg=group)
  page.locator('#mode').select_option('V2.2')
  page.locator('[data-group="person-1"] [data-target]').fill('Person on the left');page.locator('[data-group="person-2"] [data-target]').fill('Person on the right')
  prompt=page.locator('#prompt').input_value();assert 'Person on the left'in prompt and 'Person on the right'in prompt
  assert all('['+k+']'in prompt for k in ['PERSON','OUTFIT','PRODUCT','ENVIRONMENT'])
  assert '[ROLE_NOTES]'not in prompt and '[REFERENCE_MAPPING]'not in prompt and 'undefined'not in prompt and 'null'not in prompt
  page.locator('[data-group="product"] [data-description]').fill('Preserve genuine label');assert '[ROLE_NOTES]'in page.locator('#prompt').input_value()
  page.evaluate('''()=>{const groups=MotionTest.groups,saved=groups.map(g=>g.images);groups.forEach(g=>{if(g.role!=='product')g.images=[]});const text=MotionTest.buildPrompt('V2.2');if(text.includes('[PERSON]')||text.includes('[OUTFIT]')||text.includes('[ENVIRONMENT]')||!text.includes('[PRODUCT]'))throw Error('inactive role sections emitted');groups.forEach((g,i)=>g.images=saved[i]);}''')
  # Custom prompt is exact and edits survive input changes and mode roundtrip.
  page.locator('#mode').select_option('Custom');page.locator('#prompt').fill('EXACT CUSTOM');page.locator('[data-group="outfit"] [data-description]').fill('Blue garment');assert page.locator('#prompt').input_value()=='EXACT CUSTOM'
  page.locator('#mode').select_option('V2.2');assert '[TASK]'in page.locator('#prompt').input_value()
  assert not any('/jobs'in c for c in calls),'preparation submitted a generation'
  page.locator('#generate').click();page.wait_for_function('document.querySelector("#download").hidden===false',timeout=20000)
  expect(page.locator('#compareSource')).to_have_attribute('src',re.compile('/source$'));expect(page.locator('#result')).to_have_attribute('src',re.compile('/result$'))
  assert len(jobs)==1
  page.locator('#rating0').select_option('4');page.locator('#ratingNotes').fill('Motion test');page.locator('#saveRating').click();expect(page.locator('#status')).to_contain_text('Đã lưu đánh giá')
  page.locator('#backgroundBrowser').uncheck();page.locator('#aspect').select_option('16:9');page.locator('#mode').select_option('V1');page.locator('#generate').click();page.wait_for_function('document.querySelectorAll("#history button").length===2',timeout=15000);page.wait_for_function('!document.querySelector("#generate").disabled',timeout=20000);assert len(jobs)==2
  rows=lab.history();assert rows[0]['source']==rows[1]['source']and rows[0]['references']==rows[1]['references']and rows[0]['model']==rows[1]['model']and rows[0]['start']==rows[1]['start']and rows[0]['end']==rows[1]['end']
  assert rows[0]['settings']['browser_visibility']=='headed'and rows[1]['settings']['browser_visibility']=='headless'
  assert rows[0]['settings']['aspect']=='16:9'and rows[1]['settings']['aspect']=='9:16'
  assert 'token'not in rows[0]['account']
  assert module.Lab(root/'lab').history()==rows,'history not durable'
  page.locator('#mode').select_option('Motion1')
  assert page.locator('#analysisPrompt').count()==0
  text=page.locator('#prompt').input_value()
  required_prefix='Video generation command (execute in 1 turn):\n\nFIRST, use analyze_artifact to analyze BOTH the attached video (extracting exact hand actions and camera framing) AND the attached reference image (extracting exact colors, gradients, materials, and label text of the product).\n\nSECOND, immediately call generate_video_with_references using ONLY the attached reference images. Build a highly detailed English prompt that explicitly incorporates the analyzed product colors and materials from step 1, ensuring the generated video mirrors the original action while keeping the exact product colors.'
  assert text.startswith(required_prefix+'\n\nREFERENCE IMAGE ROLES:\n')
  assert "Image 1 — PERSON: Use only for the person's appearance."in text
  assert "Image 4 — PRODUCT: Use for the replacement product's exact shape, colors, gradients, materials, branding and label text."in text
  assert 'Image 5 — BACKGROUND: Use for the replacement environment.'in text
  assert 'Preserve genuine label'in text and 'credit'not in text and 'Omni'not in text
  assert 'R1, R2 làm image references'not in text
  page.evaluate("""()=>{const gs=MotionTest.groups,saved=gs.map(g=>g.images);gs.forEach(g=>{if(g.id==='person-2'||g.role==='outfit')g.images=[]});const text=MotionTest.buildPrompt('Motion1');if(!text.includes('Image 1 — PERSON:')||!text.includes('Image 2 — PRODUCT:')||!text.includes('Image 3 — BACKGROUND:'))throw Error('three-role order mismatch');gs.forEach((g,i)=>g.images=saved[i]);}""")
  page.locator('#prompt').fill('CUSTOM ONE MESSAGE')
  page.locator('[data-group="product"] [data-description]').fill('Product note updated')
  assert page.locator('#prompt').input_value()=='CUSTOM ONE MESSAGE'
  page.locator('#mode').select_option('V1');page.locator('#mode').select_option('Motion1')
  assert page.locator('#prompt').input_value()=='CUSTOM ONE MESSAGE'
  page.locator('#resetPrompt').click();assert 'Product note updated'in page.locator('#prompt').input_value()
  page.locator('#generate').click();page.wait_for_function('document.querySelectorAll("#history button").length===3',timeout=15000);page.wait_for_function('!document.querySelector("#generate").disabled',timeout=20000)
  assert not lab.history()[0]['analysis_prompt'] and lab.history()[0]['mode']=='Motion1'
  assert len(jobs)==3
  expect(page.locator('#runProgress')).to_have_attribute('value','6')
  expect(page.locator('#runStep')).to_contain_text('Đã nhận video')
  assert page.locator('#runElapsed').inner_text()
  old=lab.history()[0];unresolved.append({'id':old['request_id'],'room_id':old['room_id'],'account_id':'account'})
  before_jobs=len(jobs);page.locator('#generate').click();expect(page.locator('#runBlockers')).to_be_visible()
  assert len(jobs)==before_jobs,'blocked create actually sent a request'
  page.locator('[data-new-run]').click();page.wait_for_function('(n)=>document.querySelectorAll("#history button").length===n',arg=before_jobs+1,timeout=15000);page.wait_for_function('!document.querySelector("#generate").disabled',timeout=20000)
  assert not unresolved and len(jobs)==before_jobs+1
  assert next(r for r in lab.history()if r['id']==old['id'])['new_request_authorized']is True
  # Provider/clip failures must not trigger image-only route or any generation fallback.
  before=len(jobs);original=lab.bridge.call
  def fail(path,*a,**kw):
   if path=='/local-api/motion-studio/clips':raise ValueError('Provider rejected source clip')
   return original(path,*a,**kw)
  lab.bridge.call=fail;page.locator('#generate').click();page.wait_for_function('document.querySelector("#status").textContent.includes("Provider rejected source clip")',timeout=15000);assert len(jobs)==before
  assert page.locator('#compareSource').get_attribute('src')is None and page.locator('#result').get_attribute('src')is None,'failed run displayed previous media'
  lab.bridge.call=original
  scenario['hold']=True;before=len(jobs)
  page.locator('#generate').click();expect(page.locator('#status')).to_contain_text('running · Fixture provider processing',timeout=20000)
  expect(page.locator('#stopRun')).to_be_enabled();page.locator('#stopRun').click()
  expect(page.locator('#status')).to_contain_text('Đã dừng trong app',timeout=15000)
  page.wait_for_function('!document.querySelector("#generate").disabled',timeout=10000)
  expect(page.locator('#stopRun')).to_be_disabled()
  assert len(jobs)==before+1 and calls.count('/local-api/motion-studio/stop')>=1
  assert lab.history()[0]['state']=='unknown'and lab.history()[0]['cancel_requested']
  stopped=lab.history()[0];before_calls=len(calls);assert lab.stop(stopped['id'])['state']=='unknown';assert len(calls)==before_calls
  assert not errors,errors
  page.screenshot(path='/tmp/motion-test-v22.png',full_page=True)
  browser.close()
 server.shutdown();upstream.shutdown()
 print('PASS independent lab browser, authenticated companion, five ordered role images incl two people, dynamic V2.2/custom/V1, no implicit generation, real source cut, exact source/refs/model comparison, result/history/rating persistence, source failure never falls back; no live Flow or Windows execution')

"""Prompt parity, settings, legacy preservation in the actual Motion node. No Google."""
import re,json
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[2]
trial=(ROOT/'tools/motion-test-v22/app.js').read_text()
prefix=json.loads(re.search(r'("Video generation command.*?colors\.")',trial).group(1))
golden=prefix+"\n\nREFERENCE IMAGE ROLES:\nImage 1 — PERSON: Use only for the person's appearance.\nImage 2 — PRODUCT: Use for the replacement product's exact shape, colors, gradients, materials, branding and label text.\nImage 3 — BACKGROUND: Use for the replacement environment."
html=(ROOT/'workflow.html').read_text().replace('<script id="frame-studio-node">','<script>if(!project)project=blankProject();</script><script id="frame-studio-node">')
with sync_playwright()as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=browser.new_page(viewport={'width':1440,'height':1000});errors=[];posts=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 def route(r):
  if '/local-api/'in r.request.url:
   if r.request.method=='POST':posts.append(r.request.url)
   return r.fulfill(json={'enabled':True,'selection':{'available':True,'account_id':'fixture'},'active_request':None,'unresolved':[],'accounts':[]})
  r.fulfill(body=html,content_type='text/html')
 page.route('**/*',route);page.goto('http://127.0.0.1/workflow.html?mode=reference');page.wait_for_function('window.SFMotionStudio&&project')
 page.evaluate('''golden=>{
  storeProject=async()=>{};save=()=>{};project=blankProject();project.id='node-prompt';project.workflowVariant='motion';project.source={asset:'source',duration:3};assets.set('source',new Blob(['video'],{type:'video/mp4'}));project.script=[];
  const image=SAMPLE.frames[0];for(const role of ['person','product','background'])project.refs[role]={images:[{id:role,image}],description:''};
  project.scenes=[sceneRecord(0,.8,0,[image]),sceneRecord(.8,1.6,1,[image])];const s=project.scenes[0],p=clipParts(s)[0];
  if(SFMotionStudio.effectivePrompt(s,p)!==golden)throw Error('node prompt differs from approved test prompt');
  const old=project.scenes[1],part=clipParts(old)[0],r=SFMotionStudio.state().rows[old.id+':'+part.id]={en:'LEGACY PROMPT',vi:'legacy',promptSource:'default',defaultBinding:'old'};
  assets.set('legacy',new Blob(['result'],{type:'video/mp4'}));const clip={id:'legacy',part:part.id,asset:'legacy',duration:.8,slotStart:part.start,slotEnd:part.end,tail:image,generationSignature:SFMotionStudio.signature(old,part)};old.clips=[clip];old.chosen={[part.id]:clip.id};
  if(SFMotionStudio.effectivePrompt(old,part)!=='LEGACY PROMPT'||r.en!=='LEGACY PROMPT')throw Error('legacy clip prompt overwritten');
  render();SFMotionStudio.showDetail(s,p);
 }''',golden)
 page.evaluate("""async()=>{
  const s=project.scenes[1],p=clipParts(s)[0],before=SFMotionStudio.signature(s,p),original=workflowLocalRequest,ask=confirm;
  workflowLocalRequest=async path=>path.endsWith('upload-support')?{motion_node_agent:true,motion_auto_approval_cap:15,agent_framing:true,motion_browser_visibility:true}:{selection:{available:true},unresolved:[]};window.confirm=()=>false;
  try{await SFMotionStudio.createFlow(s,p,project.id);}finally{workflowLocalRequest=original;window.confirm=ask;}
  if(SFMotionStudio.signature(s,p)!==before)throw Error('cancelled confirmation invalidated legacy clip');
 }""")
 expect(page.locator('#msEn')).to_have_value(golden)
 expect(page.locator('#modal [data-ms-setting=aspect]')).to_have_value('9:16');expect(page.locator('#modal [data-ms-setting=background]')).to_be_checked()
 page.locator('#modal [data-ms-setting=aspect]').select_option('16:9')
 expect(page.locator('#modal [data-ms-setting=aspect]')).to_have_value('16:9')
 page.locator('#modal [data-ms-setting=background]').uncheck();expect(page.locator('#modal [data-ms-setting=background]')).not_to_be_checked()
 page.locator('#msEn').fill('EXACT MANUAL PROMPT');page.locator('#modal [data-ms-setting=aspect]').select_option('9:16');expect(page.locator('#msEn')).to_have_value('EXACT MANUAL PROMPT')
 page.evaluate('closeModal();render();SFMotionStudio.focusNode("node-motion-clips")')
 page.locator('#node-motion-clips [data-ms-setting=aspect]').select_option('16:9')
 assert page.evaluate('SFMotionStudio.state().videoOptions.aspect')=='16:9'
 assert page.evaluate('project.scenes[1].clips[0].id')=='legacy'
 assert page.evaluate('SFMotionStudio.state().rows[project.scenes[1].id+":a"].en')=='LEGACY PROMPT'
 assert not posts,'viewing/changing settings generated a remote request'
 assert not errors,errors
 browser.close()
print('PASS exact trial/node prompt parity, role order, 9:16 default, per-clip/global options, manual prompt retained, legacy versions preserved, no implicit generation')

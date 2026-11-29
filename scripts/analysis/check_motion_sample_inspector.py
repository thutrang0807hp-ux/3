"""Motion inspector uses the sample inspector's layout/controls, with ready local prompt."""
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[2]
html=(ROOT/'workflow.html').read_text().replace('<script id="frame-studio-node">','<script>if(!project)project=blankProject();</script><script id="frame-studio-node">')
with sync_playwright()as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);context=browser.new_context(viewport={'width':1280,'height':900},permissions=['clipboard-read','clipboard-write']);page=context.new_page();calls=[];errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 def route(r):
  if '/local-api/'in r.request.url:
   if r.request.method=='POST':calls.append(r.request.url)
   r.fulfill(json={'installed':True,'enabled':True,'selection':{'available':True,'account_id':'fixture'},'accounts':[],'logs':[]})
  else:r.fulfill(body=html,content_type='text/html')
 page.route('**/*',route);page.goto('http://127.0.0.1/workflow.html?mode=reference');page.wait_for_function('window.SFMotionStudio&&project')
 page.evaluate('''()=>{
  storeProject=async()=>{};save=()=>{};project=blankProject();project.id='inspector';project.workflowVariant='motion';
  const image=SAMPLE.frames[0];project.source={asset:'source',duration:4};assets.set('source',new Blob(['fixture'],{type:'video/mp4'}));
  project.refs.person={images:[{id:'person',image}],description:'Người'};
  project.script=[{id:'line',start:0,end:4,newText:'Lời mới đúng sản phẩm.',original:'OLD_SAMPLE_SPEECH'}];
  const s=sceneRecord(0,4,0,[image]);s.motion.en={camera:'Fixed camera',action:'Rotate gently'};project.scenes=[s];render();SFMotionStudio.showDetail(s,clipParts(s)[0]);
 }''')
 expect(page.locator('#modal.vn58Modal .vnDetail')).to_be_visible();expect(page.locator('.vnDetailPlayer')).to_be_visible()
 expect(page.locator('#msEn')).to_be_visible();expect(page.locator('#msVi')).to_be_hidden()
 prompt=page.locator('#msEn').input_value()
 assert 'Edit the attached source-clip.mp4' in prompt and 'Rotate gently'in prompt and 'Lời mới đúng sản phẩm.'in prompt and 'OLD_SAMPLE_SPEECH'not in prompt
 assert len(prompt)>1000
 assert page.locator('.msSceneReferences img[src]').count()==0
 page.locator('.msSceneReferences summary').click()
 expect(page.locator('.msSceneReferences img').first).to_have_attribute('src',page.evaluate('project.refs.person.images[0].image'))
 page.locator('[data-ms-reference="0"]').click();expect(page.locator('.msReferenceViewer')).to_be_visible()
 page.locator('.msReferenceViewer button').click();assert page.locator('#msEn').input_value()==prompt
 page.locator('.msSceneReferences summary').click()
 page.locator('[data-ms=copy-prompt]').click();assert page.evaluate('navigator.clipboard.readText()')==prompt
 for label in ['Chép prompt','Local viết lại','Về prompt đã dùng','✓ Duyệt clip','Tạo 1 video trên Flow','Đọc lại trạng thái','Kiểm tra clip cũ','Tải báo cáo JSON','Xem lịch sử']:
  expect(page.get_by_role('button',name=label,exact=True)).to_be_visible()
 expect(page.locator('[data-ms=flow-create]')).to_be_enabled()
 assert page.locator('#node-motion-kit').count()==0
 assert 'Duyệt ảnh' not in page.locator('#modal').inner_text()
 assert not calls,'opening inspector submitted a job'
 assert page.locator('.msSteps').count()==0
 page.screenshot(path='/tmp/motion209-inspector.png')
 page.locator('#msEn').fill('CUSTOM PROMPT')
 page.locator('[data-ms=local-rewrite]').click();assert 'Edit the attached source-clip.mp4'in page.locator('#msEn').input_value()
 assert page.evaluate('SFMotionStudio.state().rows[project.scenes[0].id+":a"].promptHistory.length')==1
 page.evaluate('''()=>{SFMotionStudio.state().approvedInput=SFMotionStudio.kitInput();SFMotionStudio.showDetail(project.scenes[0],clipParts(project.scenes[0])[0]);}''')
 expect(page.locator('[data-ms=flow-create]')).to_be_enabled()
 page.locator('#msEn').fill('EXACT USER PROMPT')
 assert page.evaluate('makePrompt(project.scenes[0],clipParts(project.scenes[0])[0])')=='EXACT USER PROMPT'
 page.locator('#msEn').fill('');expect(page.locator('[data-ms=flow-create]')).to_be_disabled()
 page.locator('[data-ms=local-rewrite]').click();expect(page.locator('[data-ms=flow-create]')).to_be_enabled()
 assert not calls
 page.evaluate("""async()=>{
  const check=(v,m)=>{if(!v)throw Error(m)},s=project.scenes[0],p=clipParts(s)[0],png=project.refs.person.images[0].image;
  const image=(id)=>({id,image:png});
  project.refs.person.images=[image('p1'),image('p2')];s.referenceImages={person:['p2']};
  project.refs.outfit={images:[image('o')],description:''};project.refs.product={images:[image('d1'),image('d2')],description:''};project.refs.background={images:[image('b')],description:''};
  SFMotionStudio.state().kit=[{approved:true,asset:'missing-generated-kit',input:'stale'}];SFMotionStudio.state().approvedInput=null;
  let refs=await SFMotionStudio.references(s);check(refs.map(r=>r.role).join(',')==='person,outfit,product,product,background','direct role/order wrong');
  check(refs.every(r=>r.data===png.split(',')[1]),'reference bytes changed');
  const before=SFMotionStudio.signature(s,p);s.frameReferenceChoices={outfit:{mode:'keep'},background:{mode:'custom',images:[image('custom')],description:'Custom'}};
  refs=await SFMotionStudio.references(s);check(refs.map(r=>r.role).join(',')==='person,product,product,background','keep/custom ignored');
  check(before!==SFMotionStudio.signature(s,p),'scene selection did not invalidate input');
  project.refs.product.images.push(image('d3'),image('d4'));let blocked=false;try{await SFMotionStudio.references(s)}catch(e){blocked=e.message.includes('1–5')}check(blocked,'too many refs silently truncated');
 }""")
 assert not errors,errors
 browser.close()
print('PASS shared sample CSS/layout, nine primary controls, one visible full prompt ready without AI/upload, script/motion bound, direct references without approval gate and local rewrite history')

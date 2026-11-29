"""Real Chromium: 28-clip gallery, filters, detail/navigation, edits and versions."""
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[2]
html=(ROOT/'workflow.html').read_text().replace('<script id="frame-studio-node">','<script>if(!project)project=blankProject();</script><script id="frame-studio-node">')
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 page=browser.new_page(viewport={'width':1440,'height':1000});errors=[];posts=[];page.on('pageerror',lambda e:errors.append(str(e)))
 def route(r):
  if '/local-api/' in r.request.url:
   if r.request.method=='POST':posts.append(r.request.url)
   r.fulfill(json={'installed':True,'enabled':True,'accounts':[],'selection':{'available':True,'account_id':'fixture'},'logs':[]})
  else:r.fulfill(body=html,content_type='text/html')
 page.route('**/*',route);page.goto('http://127.0.0.1/workflow.html?mode=reference');page.wait_for_function('window.SFMotionStudio&&project')
 page.evaluate('''()=>{
  storeProject=async()=>{};save=()=>{};
  project=blankProject();project.id='gallery';project.workflowVariant='motion';project.source={asset:'source',duration:112};
  const image=SAMPLE.frames[0];project.refs.person={images:[{id:'person',image}],description:'Người'};
  project.scenes=Array.from({length:28},(_,i)=>sceneRecord(i*4,i*4+4,i,[image]));
  const m=SFMotionStudio.state();m.approvedInput=SFMotionStudio.kitInput();assets.set('result',new Blob(['fixture'],{type:'video/mp4'}));
  for(let i=0;i<2;i++){
   const s=project.scenes[i],p=clipParts(s)[0];
   const c={id:'result'+i,part:p.id,version:1,asset:'result',duration:4,width:180,height:320,slotStart:p.start,slotEnd:p.end,generationSignature:SFMotionStudio.signature(s,p),tail:image,reviewDecision:{status:i?'pending':'accepted'}};
   s.clips=[c];s.chosen={[p.id]:c.id};s.receivedClipIds=i?[]:[c.id];
  }
  const s=project.scenes[2],p=clipParts(s)[0];m.rows[s.id+':'+p.id]={clip:{id:'prepared'}};m.rows[s.id+':'+p.id].preparedInput=SFMotionStudio.signature(s,p);
  render();SFMotionStudio.focusNode('node-motion-clips');
 }''')
 expect(page.locator('#node-motion-clips .vnTile')).to_have_count(28)
 assert page.locator('#node-motion-clips .vnTiles').evaluate('n=>getComputedStyle(n).gridTemplateColumns.split(" ").length')==5
 assert page.locator('#node-motion-clips .vnTiles').evaluate('n=>n.scrollHeight>n.clientHeight')
 page.evaluate("view.z=1;SFMotionStudio.focusNode('node-motion-clips');view.x+=80;applyView();");page.wait_for_timeout(100);page.locator('#node-motion-clips').screenshot(path='/tmp/motion210-node.png');page.screenshot(path='/tmp/motion207-gallery.png')
 for key,total in [('review',1),('all',28)]:
  page.locator(f'[data-ms="filter"][data-filter="{key}"]').click();expect(page.locator('#node-motion-clips .vnTile')).to_have_count(total)
 before=len(posts);page.locator('#node-motion-clips .vnTile').first.click();expect(page.locator('[data-ms-detail]')).to_be_visible()
 expect(page.locator('#modalTitle')).to_contain_text('Cảnh 1')
 page.locator('.msManualTools summary').click();page.locator('#msVi').fill('Giữ chuyển động, thay người.');page.locator('#msEn').fill('Preserve source motion; replace the person.')
 page.locator('[data-ms-detail] [data-ms="detail"]').last.click();expect(page.locator('#modalTitle')).to_contain_text('Cảnh 2')
 page.locator('[data-ms-detail] [data-ms="detail"]').first.click();expect(page.locator('#msVi')).to_have_value('Giữ chuyển động, thay người.')
 assert len(posts)==before,'opening/navigating the detail sent a remote job'
 page.screenshot(path='/tmp/motion207-detail.png')
 page.evaluate('''()=>{const s=project.scenes[0],p=clipParts(s)[0];s.clips.push({...s.clips[0],id:'version2',version:2});SFMotionStudio.showDetail(s,p);}''')
 page.locator('[data-ms=version][data-version-id=version2]').click();assert page.evaluate('project.scenes[0].chosen.a')=='version2'
 page.evaluate('closeModal();project.workflowVariant=undefined;render()')
 expect(page.locator('#node-motion-clips')).to_have_count(0);expect(page.locator('#node-videos')).to_have_count(1)
 assert not errors,errors
 browser.close()
print('PASS 28 tiles/5 columns, state filters, no-send detail/navigation, edits retained, version selection and sample branch preserved')

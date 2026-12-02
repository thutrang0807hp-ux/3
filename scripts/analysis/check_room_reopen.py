"""Restoring a seeded room must not rewrite media or reread source files."""
import asyncio
from pathlib import Path
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[2]
async def main():
 async with async_playwright() as pw:
  browser=await pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=await browser.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  await page.add_init_script('window.projectPuts=0;const put=IDBObjectStore.prototype.put;IDBObjectStore.prototype.put=function(...args){if(this.name==="projects")projectPuts++;return put.apply(this,args)}')
  async def route(r):
   if '/local-api/' in r.request.url:await r.fulfill(json={});return
   await r.fulfill(body=(ROOT/'workflow.html').read_text(),content_type='text/html')
  await page.route('**/*',route);await page.goto('http://127.0.0.1:43891/workflow.html?room=reopen-fixture&mode=reference');await page.wait_for_function('!!window.SceneForgeWorkflow?.openRoom')
  await page.evaluate('''async()=>{
   project=blankProject();project.id='reopen-fixture';project.name='Heavy room';project.roomSeeded=true;project.workflowVariant='motion';project.source={asset:'source',name:'source.mp4',duration:160,poster:''};
   for(let i=0;i<30;i++)assets.set('video'+i,new Blob([new Uint8Array(1024*1024)],{type:'video/mp4'}));assets.set('source',new Blob([new Uint8Array(8*1024*1024)],{type:'video/mp4'}));
   project.scenes=Array.from({length:20},(_,i)=>sceneRecord(i*8,(i+1)*8,i,[]));save();await SceneForgeWorkflow.flushForClose();
  }''')
  await page.reload();await page.wait_for_function('!!window.SceneForgeWorkflow?.openRoom');await page.wait_for_timeout(500)
  result=await page.evaluate('''async()=>{
   const check=(v,m)=>{if(!v)throw Error(m)},p=projectPuts;check(p===0,'Restoring saved room rewrote all project/media');check(assets.size===31,'Saved media was dropped');
   let draws=0;const old=render;render=(...args)=>{draws++;return old(...args)};
   const before=performance.now(),result=await SceneForgeWorkflow.openRoom({id:project.id,name:project.name,reuseLoaded:true,hostNavigation:true,workflowVariant:'motion',product:null});
   const unchangedOpenMs=performance.now()-before;check(result.unchanged&&draws===0&&projectPuts===p,'Unchanged reopen rebuilt or saved full room');await SceneForgeWorkflow.flushRoom();check(projectPuts===p,'Clean departure rewrote full room');
   await SceneForgeWorkflow.openRoom({id:project.id,name:'Renamed room',reuseLoaded:true,hostNavigation:true,workflowVariant:'motion',product:null});check(project.name==='Renamed room'&&projectPuts>p,'Changed metadata not saved');
   const after=projectPuts;save();await SceneForgeWorkflow.flushRoom();check(projectPuts>after,'Dirty edits not flushed');check(assets.size===31,'Edits lost media');
   return {unchangedOpenMs,restoredMedia:assets.size,initialProjectWrites:p,dirtyEditsSaved:true};
  }''');print('PASS workflow:',result);await page.close()
  page=await browser.new_page()
  async def shell_route(r):
   if '/local-api/' in r.request.url:await r.fulfill(json={});return
   await r.fulfill(body=(ROOT/'index.html').read_text(),content_type='text/html')
  await page.route('**/*',shell_route);await page.goto('https://sceneforge.test/shell');await page.wait_for_function('!!window.SceneForgeApp?.getReadiness().rooms')
  result=await page.evaluate('''async()=>{
   const check=(v,m)=>{if(!v)throw Error(m)},r={id:'ready-room',name:'Ready',mode:'reference',workflowVariant:'motion',refs:{},productId:'p'};
   products=[{id:'p',name:'Product',refs:{product:{description:'Facts',images:[]}}}];const frame=document.createElement('iframe');frame.id='workflowFrame';document.querySelector('#roomFrames').append(frame);
   let state={id:r.id,roomSeeded:true};frame.contentWindow.SceneForgeWorkflow={getOpenState:()=>state};const old=io;let sourceReads=0;io=(store,mode,key,...rest)=>{if(store==='files'){sourceReads++;return Promise.resolve(new Blob(['source']))}return old(store,mode,key,...rest)};
   const loaded=await roomPayload(r);check(loaded.file===null&&sourceReads===0,'Loaded room reread source');
   state={id:'another-room',roomSeeded:true};const fresh=await roomPayload(r);check(sourceReads===1&&fresh.file instanceof Blob,'Cold room no longer reads source');
   state={id:r.id,roomSeeded:false};await roomPayload(r);check(sourceReads===2,'Unseeded room no longer reads source');
   return {loadedRoomSourceReads:0,coldAndUnseededSourceReads:sourceReads};
  }''');print('PASS shell:',result);assert not errors,errors;await browser.close()
if __name__=='__main__':asyncio.run(main())

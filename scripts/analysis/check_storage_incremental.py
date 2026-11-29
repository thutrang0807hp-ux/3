"""Reload with dirty metadata must retain media hashes without reuploading video."""
import asyncio,json,hashlib
from pathlib import Path
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[2]
s=(ROOT/'index.html').read_text();module=s[s.index('window.SceneForgeStorage=(()=>{'):s.index('let appBootReady=')]
fixture='<script>window.SceneForgeCloseTrace={step:(n,f)=>f()};</script><script>'+(ROOT/'scripts/ui/storage_codec.js').read_text()+'</script><script>'+module+'</script><script>window.ready=SceneForgeStorage.ready();</script>'
async def main():
 raw=Path('/tmp/sceneforge-local-source-real.mp4').read_bytes();digest=hashlib.sha256(raw).hexdigest()
 remote={'library_id':'incremental-library','revision':1,'records':[{'db':'sceneforge-app-shell','store':'rooms','key':'room','value':{'id':'room','name':'base'}},{'db':'sceneforge-app-shell','store':'files','key':'room:source','value':{'$sf':'file','hash':digest,'type':'video/mp4','name':'real.mp4','lastModified':1}}],'mutations':[]};uploads=[]
 async with async_playwright()as pw:
  b=await pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=await b.new_page()
  await page.add_init_script("window.baselineWrites=0;const put=IDBObjectStore.prototype.put;IDBObjectStore.prototype.put=function(...a){if(this.transaction.db.name==='sceneforge-sync-baseline'&&a[1]==='incremental-library')baselineWrites++;return put.apply(this,a)}")
  async def route(r):
   path=r.request.url.split('/local-api/library/')[-1]
   if '/local-api/library/'not in r.request.url:await r.fulfill(body=fixture,content_type='text/html');return
   if path.startswith('status'):data={'root':'/test','revision':remote['revision'],'backups':[]}
   elif path=='snapshot'and r.request.method=='POST':
    body=r.request.post_data_json;assert body['revision']==remote['revision'];remote.update(revision=remote['revision']+1,records=body['records']);data=remote
   elif path=='snapshot':data=remote
   elif path=='assets':uploads.append(True);data={'hash':digest,'size':len(raw)}
   elif path=='assets/'+digest:await r.fulfill(body=raw,content_type='video/mp4');return
   else:raise AssertionError(path)
   await r.fulfill(json=data)
  await page.route('http://**/*',route);await page.goto('http://127.0.0.1:43892/');await page.evaluate('ready')
  await page.evaluate("async()=>{const db=await new Promise(ok=>{const r=indexedDB.open('sceneforge-app-shell',1);r.onsuccess=()=>ok(r.result)});await new Promise(ok=>{const tx=db.transaction('rooms','readwrite');tx.objectStore('rooms').put({id:'room',name:'changed'},'room');tx.oncomplete=ok});db.close()}")
  await page.reload();await page.evaluate('ready');assert await page.evaluate('baselineWrites')==0,'unchanged baseline rewritten'
  await page.evaluate('SceneForgeStorage.checkpoint()');assert not uploads,'unchanged video was uploaded again'
  assert next(r for r in remote['records']if r['key']=='room')['value']['name']=='changed'
  assert next(r for r in remote['records']if r['key']=='room:source')['value']['hash']==digest
  compact=await page.evaluate("""async()=>{const a={version:1,samples:[{at:.1,bbox:[.1,.2,.3,.4]}]},b=structuredClone(a);const p={scenes:[{id:'s',start:0,end:1,cpu:{local_scene_analysis:a}}],analysis:{local:{result:{scenes:[{scene_id:'s',start:0,end:1,local_scene_analysis:b}]}}}};const r=await SFStorageCodec.run('compactProject',p);if(JSON.stringify(r.scenes[0].cpu.local_scene_analysis)!==JSON.stringify(a))throw Error('measurement changed');if(r.analysis.local.result.scenes[0].local_scene_analysis)throw Error('duplicate kept');b.samples[0].at=.2;const different=await SFStorageCodec.run('compactProject',p);if(!different.analysis.local.result.scenes[0].local_scene_analysis)throw Error('different data discarded');return true}""");assert compact
  await b.close()
 report={'real_video_bytes':len(raw),'unchanged_video_reuploads_on_dirty_reload':len(uploads),'unchanged_baseline_rewrites_on_reload':0,'metadata_edits_preserved':True,'exact_duplicate_only_compacted':True,'linux_chromium':True,'windows_tested':False}
 out=ROOT/'diagnostics/storage-v201';out.mkdir(exist_ok=True);(out/'incremental-reload.json').write_text(json.dumps(report,indent=2));print('PASS',report)
asyncio.run(main())

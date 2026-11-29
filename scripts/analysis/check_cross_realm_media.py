"""Actual iframe writes: parent File identity reuse must avoid repeated byte reads."""
import asyncio,hashlib,json,subprocess
from pathlib import Path
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[2]
def module(s):return s[s.index('window.SceneForgeStorage=(()=>{'):s.index('let appBootReady=')]
async def trial(browser,label):
 s=subprocess.check_output(['git','show','0df222a:index.html'],text=True,cwd=ROOT)if label=='before'else(ROOT/'index.html').read_text();fixture='<script>window.SceneForgeCloseTrace={step:(n,f)=>f()};</script><script>'+(ROOT/'scripts/ui/storage_codec.js').read_text()+'</script><script>'+module(s)+'</script>'
 raw=Path('/tmp/sceneforge-local-source-real.mp4').read_bytes();remote={'library_id':'iframe-media','revision':0,'records':[],'mutations':[]};uploads=[]
 page=await browser.new_page()
 async def route(r):
  path=r.request.url.split('/local-api/library/')[-1]
  if r.request.url.endswith('/child'):await r.fulfill(body='<html></html>',content_type='text/html');return
  if r.request.url.endswith('/source.mp4'):await r.fulfill(body=raw,content_type='video/mp4');return
  if '/local-api/library/'not in r.request.url:await r.fulfill(body=fixture,content_type='text/html');return
  if path.startswith('status'):data={'root':'/test','revision':remote['revision'],'backups':[]}
  elif path=='snapshot'and r.request.method=='POST':
   body=r.request.post_data_json;assert body['revision']==remote['revision'];remote.update(revision=remote['revision']+1,records=body['records']);data=remote
  elif path=='snapshot':data=remote
  elif path=='assets':
   content=r.request.post_data_buffer;digest=hashlib.sha256(content).hexdigest();uploads.append(digest);data={'hash':digest,'size':len(content)}
  else:raise AssertionError(path)
  await r.fulfill(json=data)
 await page.route('http://**/*',route);await page.goto('http://127.0.0.1:43892/');await page.evaluate('SceneForgeStorage.ready()')
 result=await page.evaluate('''async()=>{
 const file=new File([await(await fetch('/source.mp4')).blob()],'real.mp4',{type:'video/mp4',lastModified:1});window.sharedFile=file;
 const child=document.createElement('iframe');child.src='/child';await new Promise(ok=>{child.onload=ok;document.body.append(child)});SceneForgeStorage.observeWindow(child.contentWindow);
 const w=child.contentWindow;if(file instanceof w.Blob)throw Error('fixture did not cross realm');
 const db=await new Promise((ok,no)=>{const r=w.indexedDB.open('sceneforge-workflows',1);r.onsuccess=()=>ok(r.result);r.onerror=()=>no(r.error)});
 const write=(text,blob)=>new Promise((ok,no)=>{const tx=db.transaction('projects','readwrite');tx.objectStore('projects').put({id:'room',text,assetEntries:[['source',blob]]});tx.oncomplete=ok;tx.onerror=()=>no(tx.error)});
 await write('one',file);await SceneForgeStorage.checkpoint();
 let byteReads=0;const old=Blob.prototype.slice;Blob.prototype.slice=function(...a){byteReads++;return old.apply(this,a)};
 await write('two',file);await SceneForgeStorage.checkpoint();await write('three',file);await SceneForgeStorage.checkpoint();const repeatReads=byteReads;
 const bytes=new Uint8Array(await file.arrayBuffer());bytes[0]^=1;const replacement=new File([bytes],'real.mp4',{type:'video/mp4',lastModified:1});
 await write('replacement',replacement);await SceneForgeStorage.checkpoint();Blob.prototype.slice=old;db.close();
 return {repeat_byte_slice_reads:repeatReads,parent_file_not_instanceof_child_blob:true,final_revision:SceneForgeStorage.state.revision};
 }''')
 assert len(uploads)==2 and uploads[0]!=uploads[1],uploads
 saved=next(r for r in remote['records']if r['db']=='sceneforge-workflows')['value'];assert saved['text']=='replacement'and saved['assetEntries'][0][1]['hash']==uploads[-1]
 result['uploads']=len(uploads);result['same_size_name_date_replacement_detected']=True;await page.close();return result
async def main():
 async with async_playwright()as pw:
  b=await pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);report={}
  for label in ['before','after']:report[label]=await trial(b,label)
  await b.close()
 assert report['before']['repeat_byte_slice_reads']>0,report
 assert report['after']['repeat_byte_slice_reads']==0,report
 out=ROOT/'diagnostics/media-save-v202';out.mkdir(exist_ok=True);(out/'cross-realm.json').write_text(json.dumps(report,indent=2));print('PASS',report)
asyncio.run(main())

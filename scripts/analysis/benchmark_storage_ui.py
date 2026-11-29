"""Large technical metadata: UI heartbeat during real checkpoint, old vs new shell."""
import asyncio,json,subprocess
from pathlib import Path
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[2]
def module(s):return s[s.index('window.SceneForgeStorage=(()=>{'):s.index('let appBootReady=')]
async def trial(browser,label):
 source=subprocess.check_output(['git','show','6436b1d:index.html'],cwd=ROOT,text=True)if label=='before'else(ROOT/'index.html').read_text()
 codec=''if label=='before'else'<script>'+(ROOT/'scripts/ui/storage_codec.js').read_text()+'</script>'
 fixture='<script>window.SceneForgeCloseTrace={step:(n,f)=>f()};</script>'+codec+'<script>'+module(source)+'</script>'
 remote={'library_id':'perf-library','revision':1,'records':[{'db':'sceneforge-app-shell','store':'rooms','key':'room','value':{'id':'room','name':'unchanged'}}],'mutations':[]};posts=[]
 async def route(r):
  path=r.request.url.split('/local-api/library/')[-1]
  if '/local-api/library/'not in r.request.url:await r.fulfill(body=fixture,content_type='text/html');return
  if path.startswith('status'):data={'root':'/test','revision':remote['revision'],'backups':[]}
  elif path=='snapshot'and r.request.method=='POST':
   body=r.request.post_data_json;posts.append(body);assert body['revision']==remote['revision'];remote.update(revision=remote['revision']+1,records=body['records']);data=remote
  elif path=='snapshot':data=remote
  else:raise AssertionError(path)
  await r.fulfill(json=data)
 page=await browser.new_page();await page.route('http://**/*',route);await page.goto('http://127.0.0.1:43892/');await page.evaluate('SceneForgeStorage.ready()')
 # 120k measured samples; same shape on both runs. No synthetic video claim.
 result=await page.evaluate('''async()=>{
 const db=await new Promise((ok,no)=>{const r=indexedDB.open('sceneforge-workflows',1);r.onsuccess=()=>ok(r.result);r.onerror=()=>no(r.error)});
 const sample=i=>({at:i/12,confidence:.75,bbox:[.1,.2,.3,.4],velocity:[.03,.02],motion_basis:'camera_compensated',speed:.036,visible:true,source_interval:[0,30]});
 const row={id:'big-project',scenes:Array.from({length:12},(_,n)=>({id:'s'+n,local_scene_analysis:{OBJECT_MOTION:{tracks:[{id:'region-1',samples:Array.from({length:10000},(_,i)=>sample(i))}]}}}))};
 await new Promise((ok,no)=>{const tx=db.transaction('projects','readwrite');tx.objectStore('projects').put(row);tx.oncomplete=ok;tx.onerror=()=>no(tx.error)});db.close();
 let last=performance.now(),maxGap=0,ticks=0;const timer=setInterval(()=>{const now=performance.now();maxGap=Math.max(maxGap,now-last);last=now;ticks++},16),at=performance.now();
 await SceneForgeStorage.checkpoint();await new Promise(ok=>setTimeout(ok,30));clearInterval(timer);
 return {wall_seconds:(performance.now()-at)/1000,max_ui_heartbeat_gap_ms:maxGap,heartbeat_ticks:ticks,active:SceneForgeStorage.state.active,dirty:SceneForgeStorage.state.dirty};
 }''')
 assert result['active']and result['dirty']==0 and len(posts)==1,(result,len(posts))
 assert len(next(r for r in remote['records']if r['key']=='big-project')['value']['scenes'])==12
 result['metadata_bytes']=len(json.dumps(posts[0]['records']).encode());await page.close();return result
async def main():
 async with async_playwright()as p:
  browser=await p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);report={}
  for label in ['before','after']:report[label]=await trial(browser,label)
  await browser.close()
 assert report['after']['max_ui_heartbeat_gap_ms']<report['before']['max_ui_heartbeat_gap_ms']*.65,report
 out=ROOT/'diagnostics/storage-v201';out.mkdir(exist_ok=True);(out/'ui-heartbeat.json').write_text(json.dumps({'scope':'Chromium/Linux, 120000 generated technical samples through actual shell checkpoint; mocked local HTTP store, no real disk/network throughput claim','results':report},indent=2));print('PASS',json.dumps(report))
asyncio.run(main())

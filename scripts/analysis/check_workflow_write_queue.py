"""Async draft compaction must not reorder edits, media captures or close flush."""
import asyncio
from pathlib import Path
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[2]
s=(ROOT/'workflow.html').read_text();a=s.index('let workflowWriteTail=Promise.resolve();');b=s.index('async function storeProject()',a);write=s[a:b]
async def main():
 async with async_playwright()as pw:
  browser=await pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=await browser.new_page()
  fixture='<div id="saveStatus"></div><script>const clone=structuredClone,$=s=>document.querySelector(s);let db,workflowEditVersion=1,workflowSavedVersion=-1,workflowSavedId=null,project={id:"room",title:"old",analysis:{local:{result:{scenes:[{local_scene_analysis:{version:1}}]}}}};const assets=new Map([["source",new Blob(["old bytes"])]]),workflowWrites=new Set(),order=[];window.SFStorageCodec={run:async(op,value)=>{order.push(value.title);await new Promise(ok=>setTimeout(ok,50));return value}};'+write+'</script>'
  await page.route('http://**/*',lambda r:r.fulfill(body=fixture,content_type='text/html'));await page.goto('http://127.0.0.1:43892/queue')
  result=await page.evaluate('''async()=>{db=await new Promise((ok,no)=>{const r=indexedDB.open('draft-queue-test',1);r.onupgradeneeded=()=>r.result.createObjectStore('projects',{keyPath:'id'});r.onsuccess=()=>ok(r.result);r.onerror=()=>no(r.error)});const captured=[],put=IDBObjectStore.prototype.put;IDBObjectStore.prototype.put=function(row){captured.push(row);return put.call(this,row)};const first=writeWorkflowDraft();project.title='new';workflowEditVersion=2;assets.set('source',new Blob(['new bytes']));const second=writeWorkflowDraft();if(workflowWrites.size!==2)throw Error('preparation escaped close flush');await Promise.all([...workflowWrites]);await Promise.all([first,second]);if(order.join(',')!=='old,new'||captured.map(x=>x.title).join(',')!=='old,new')throw Error('writes reordered');if(await captured[0].assetEntries[0][1].text()!=='old bytes'||await captured[1].assetEntries[0][1].text()!=='new bytes')throw Error('media capture mismatch');const saved=await new Promise(ok=>{const r=db.transaction('projects').objectStore('projects').get('room');r.onsuccess=()=>ok(r.result)});if(saved.title!=='new'||workflowSavedVersion!==2||workflowWrites.size)throw Error('new edit lost');db.close();return true}''');assert result
  await browser.close()
 print('PASS serialized draft preparation+IDB writes; newer text/media retained; close tracks pending preparation')
asyncio.run(main())

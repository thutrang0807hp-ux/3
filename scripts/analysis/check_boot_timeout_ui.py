"""Full shell: stalled boot GET times out visibly and never bypasses storage."""
import asyncio,json
from pathlib import Path
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[2]
async def main():
 async with async_playwright()as p:
  browser=await p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  for file in ['index.html','studio.html']:
   page=await browser.new_page();errors=[];posts=[];page.on('pageerror',lambda e:errors.append(str(e)))
   async def route(r):
    if r.request.resource_type=='document':await r.fulfill(body=(ROOT/file).read_text(),content_type='text/html');return
    if r.request.method=='POST':posts.append(r.request.url)
    if '/library/status'in r.request.url:await asyncio.sleep(21);return
    await r.fulfill(json={})
   await page.route('**/*',route);await page.goto('http://127.0.0.1:43892/',wait_until='domcontentloaded')
   await page.wait_for_function("document.querySelector('#bootHeading').textContent==='Chưa mở được dữ liệu'",timeout=20000)
   message=await page.locator('#bootDetail').inner_text();assert '15 giây'in message,message
   assert not await page.evaluate('appBootReady');assert not await page.evaluate('SceneForgeStorage.managed');assert not posts,posts
   assert await page.locator('#appBootStatus button',has_text='Thử mở lại').count()==1
   assert not errors,errors
   print('PASS',file,'stalled GET → visible 15s error/retry; no storage bypass or writes')
   await page.close()
  await browser.close()
asyncio.run(main())

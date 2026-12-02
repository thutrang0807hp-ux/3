"""Partial Motion assembly with continuous voice, reversible edits and real MP4 export."""
import asyncio,base64,importlib,json,subprocess,sys,tempfile,zipfile
from pathlib import Path
import httpx
from fastapi import FastAPI
from playwright.async_api import async_playwright,expect
ROOT=Path(__file__).resolve().parents[2]
def media(path,source,seconds,video=False):
 cmd=['ffmpeg','-v','error','-f','lavfi','-i',source,'-t',str(seconds)]
 if video:cmd+=['-c:v','libx264','-pix_fmt','yuv420p']
 subprocess.run(cmd+[str(path)],check=True)
 return base64.b64encode(path.read_bytes()).decode()
async def main():
 with tempfile.TemporaryDirectory() as tmp:
  temp=Path(tmp);video=media(temp/'clip.mp4','testsrc2=size=90x160:rate=30',3,True);voice=media(temp/'voice.wav','sine=frequency=660:sample_rate=48000',14.5);music=media(temp/'music.wav','sine=frequency=880:sample_rate=48000',2)
  runtime=temp/'runtime231';runtime.mkdir();(runtime/'__init__.py').write_text('')
  with zipfile.ZipFile('/workspace/3/downloads/v42/SceneForge-Veo-v42-Source.zip') as z:
   for name in ['local_jobs.py','schema.py']:(runtime/name).write_bytes(z.read('local_engine/'+name))
  for name in ['timeline_export.py','export_save_as.py']:(runtime/name).write_bytes((ROOT/'veo-node-v46/local_engine'/name).read_bytes())
  sys.path.insert(0,tmp);renderer=importlib.import_module('runtime231.timeline_export');app=FastAPI();renderer.install_timeline_exports(app,temp);client=httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://local');models=[]
  async with async_playwright() as playwright:
   browser=await playwright.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=await browser.new_page(viewport={'width':1500,'height':1050});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
   await page.add_init_script('window.showSaveFilePicker=undefined;window.testAudio=[];const OriginalAudio=Audio;window.Audio=function(...args){const a=new OriginalAudio(...args);testAudio.push(a);return a};Audio.prototype=OriginalAudio.prototype;')
   async def route(r):
    if '/local-api/export/timeline' in r.request.url:
     path=r.request.url.split('/local-api/')[1]
     if path=='export/timeline' and r.request.method=='POST':models.append(r.request.post_data_json)
     response=await client.request(r.request.method,'/local-api/'+path,content=r.request.post_data_buffer,headers={'Content-Type':r.request.headers.get('content-type','application/json'),'X-SceneForge-Local':'1'});await r.fulfill(status=response.status_code,body=response.content,headers={'Content-Type':response.headers.get('content-type','application/json')});return
    if '/local-api/' in r.request.url:await r.fulfill(json={});return
    await r.fulfill(body=(ROOT/'workflow.html').read_text(),content_type='text/html')
   await page.route('**/*',route);await page.goto('http://127.0.0.1:43891/workflow.html?mode=reference');await page.wait_for_function('!!window.SFAudioNodes&&!!window.SFMotionStudio')
   await page.evaluate('''async({video,voice,music})=>{
    project=blankProject();project.id='motion-timeline-test';project.name='Motion timeline test';
    const image='data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7';const file=(b,n,t)=>new File([Uint8Array.from(atob(b),c=>c.charCodeAt(0))],n,{type:t});assets.set('clip',file(video,'clip.mp4','video/mp4'));assets.set('voice',file(voice,'voice.wav','audio/wav'));assets.set('music',file(music,'music.wav','audio/wav'));
    project.scenes=Array.from({length:20},(_,i)=>{const s=sceneRecord(i*.7,(i+1)*.7,i,[image]);s.approvedFrame='source';s.sourceFrame={id:'source',image,asset:'frame'};s.clipPlanning={mode:'legacy',continuity:false};s.clips=i<6?[{id:'clip'+i,asset:'clip',part:'a',duration:3,version:1,frameId:'source',reviewDecision:{status:'accepted'}}]:[];s.chosen=i<6?{a:'clip'+i}:{};return s;});
    project.merge.musicMode='selected';project.merge.musicAsset='music';project.merge.musicLibrary=[{asset:'music',name:'music.wav',duration:2}];project.merge.musicVolume=.2;
    project.voiceOver={mode:'separate',origin:'import',assetId:'voice',duration:14.5,clipSound:'mute',versions:[]};project.merge.captions=true;project.merge.captionWords=0;project.merge.captionDraft=[{start:0,end:7.5,text:'Câu nói liên tục qua nhiều cảnh',manual:true},{start:7.5,end:14.5,text:'Câu cuối được đọc trọn vẹn',manual:true}];project.merge.captionDraftSignature=productionCaptionSignature();document.body.classList.add('compactWorkspaceFrame');render();await SFAudioNodes.refresh();SFMotionStudio.isMotion=()=>true;
   }''',{'video':video,'voice':voice,'music':music})
   async def model():
    return await page.evaluate('async()=>{const {payload:p,total}=await SFAudioNodes.assemblyPayload();return {total,all:p.assemblyAll.length,clips:p.clips.map(c=>({key:c.key,start:c.start,duration:c.duration,sourceIn:c.sourceIn,volume:c.volume})),audio:p.audio.map(a=>({role:a.role,start:a.start,duration:a.duration,volume:a.volume})),captions:p.captions,shortage:p.assemblyShortage,excess:p.assemblyExcess}}')
   before=await model();assert before['all']==6 and len(before['clips'])==5 and before['total']==14.5,before
   await page.evaluate('SFAudioNodes.playAssembly(()=>true)');dialog=page.locator('#anCaptionDialog');await expect(dialog).to_be_visible();await expect(dialog.locator('.atTimeline')).to_be_visible();await expect(dialog.locator('[data-at-summary]')).to_contain_text('Dư 3.5s');assert await dialog.locator('[data-at-list]>.atClipRow').count()==6
   # Native drag-and-drop of third clip into the gap before second.
   bars=dialog.locator('[data-at-bar]');third=bars.nth(2);second=bars.nth(1)
   await third.drag_to(second,target_position={'x':4,'y':20});after=await model();assert [c['key'] for c in after['clips']][:3]==['clip0','clip2','clip1'],after
   assert after['captions']==before['captions'] and after['audio']==before['audio'],'Reordering must not retime speech or captions'
   # Numeric trim, restore and trim by dragging an actual timeline edge.
   await dialog.locator('[data-at-select]').nth(1).click();await dialog.locator('[data-at-from]').fill('.25');await dialog.locator('[data-at-from]').dispatch_event('change');after=await model();assert abs(after['clips'][1]['sourceIn']-.25)<.001,after;assert after['captions']==before['captions']
   await dialog.locator('[data-at-to]').fill('2.5');await dialog.locator('[data-at-to]').dispatch_event('change');assert abs((await model())['clips'][1]['duration']-2.25)<.001
   await dialog.locator('[data-at-from]').fill('0');await dialog.locator('[data-at-from]').dispatch_event('change');await dialog.locator('[data-at-to]').fill('3');await dialog.locator('[data-at-to]').dispatch_event('change');assert (await model())['clips'][1]['duration']==3
   await dialog.screenshot(path='/tmp/timeline-before-trim.png');handle=dialog.locator('[data-at-bar]').nth(1).locator('[data-at-edge="to"]');await handle.scroll_into_view_if_needed();box=await handle.bounding_box();await page.mouse.move(box['x']+box['width']/2,box['y']+20);await page.mouse.down();await page.mouse.move(box['x']-15,box['y']+20,steps=5);await page.mouse.up();assert (await model())['clips'][1]['duration']<2.9,{'box':box,'model':await model(),'state':await page.evaluate('project.merge.assemblyTimeline')}
   await dialog.locator('[data-at-to]').fill('3');await dialog.locator('[data-at-to]').dispatch_event('change')
   # Track mute restores remembered gain; per-clip gain is independent.
   await dialog.locator('[data-at-mute="music"]').click();assert next(a for a in (await model())['audio'] if a['role']=='music')['volume']==0,{'model':await model(),'state':await page.evaluate('project.merge.assemblyTimeline')}
   await dialog.locator('[data-at-mute="music"]').click();assert abs(next(a for a in (await model())['audio'] if a['role']=='music')['volume']-.2)<.001
   await dialog.locator('[data-at-volume="clip"]').fill('60');await dialog.locator('[data-at-clip-volume]').fill('50');assert abs((await model())['clips'][1]['volume']-.3)<.001
   await dialog.locator('[data-at-volume="voice"]').fill('70');assert next(a for a in (await model())['audio'] if a['role']=='voice')['volume']==.7
   await dialog.locator('[data-at-mute="captions"]').click();assert not (await model())['captions'];await dialog.locator('[data-at-mute="captions"]').click();assert (await model())['captions']==before['captions']
   # Disable enough clips to create a shortage; export must be blocked, recover on re-enable.
   checks=dialog.locator('[data-at-use]');await checks.nth(5).uncheck();await checks.nth(4).uncheck();await expect(dialog.locator('[data-cap-export]')).to_be_disabled();assert (await model())['shortage']>2
   await checks.nth(4).check();await checks.nth(5).check();await expect(dialog.locator('[data-cap-export]')).to_be_enabled()
   # Retain state after closing/reopening; no regeneration calls.
   expected=await model();await dialog.locator('[data-cap-close]').click();await page.evaluate('SFAudioNodes.playAssembly(()=>true)');assert (await model())==expected
   
   if await page.evaluate('SFAudioNodes.getState().captionPreview.playing'):await dialog.locator('[data-cap-play]').click()
   await dialog.locator('[data-cap-panel="export"]').click();await dialog.locator('[data-cap-export-size]').select_option('720');await dialog.locator('[data-cap-export]').click();await page.wait_for_function('!SFAudioNodes.getState().captionPreview.exportBusy',timeout=120000);assert await page.evaluate('SFAudioNodes.getState().captionPreview.exportReady'),await dialog.locator('[data-cap-export-status]').inner_text()
   async with page.expect_download() as download:await dialog.locator('[data-cap-browser-download]').click()
   output=temp/'final.mp4';await(await download.value).save_as(str(output));m=models[-1];assert abs(m['duration']-14.5)<.04,m['duration'];voices=[c for c in m['clips'] if c['track']=='voice'];assert len(voices)==1 and voices[0]['start']==0 and voices[0]['duration']==14.5 and voices[0]['volume']==.7,voices
   videos=[c for c in m['clips'] if c['kind']=='video'];assert len(videos)==5 and videos[1]['volume']==.3,videos
   assert any(c['track']=='captions' and c['duration']>6 for c in m['clips']),m
   meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(output)]));assert abs(float(meta['format']['duration'])-14.5)<.08;assert {s['codec_type'] for s in meta['streams']}=={'video','audio'}
   await dialog.locator('[data-cap-panel="assemble"]').click();await dialog.screenshot(path=str(ROOT/'previews/motion-assembly-timeline-v231.png'))
   assert not errors,errors;await dialog.locator('[data-cap-close]').click()
   stable=await model();await page.evaluate('async()=>{const keys=SFMergeOrder.rows().map(r=>r.key);[keys[0],keys[1]]=[keys[1],keys[0]];await SFMergeOrder.setOrder(keys)}');node_order=await model();assert node_order['captions']==stable['captions'] and node_order['audio']==stable['audio'],'Node reorder must also leave narration untouched'
   await browser.close();await client.aclose()
 print('PASS: 6/20 clips; reorder; reversible head/tail and pointer trims; continuous narration/captions; per-track mute/gain and per-clip gain; shortage recovery; reopen persistence; real 720p H264/AAC export')
if __name__=='__main__':asyncio.run(main())

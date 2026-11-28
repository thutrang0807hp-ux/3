"""Real CPU job API, FFmpeg proxy, scene checkpoint and cancellation; no providers."""
import asyncio,hashlib,importlib,json,os,subprocess,sys,tempfile,zipfile
from pathlib import Path
import httpx
from fastapi import FastAPI
ROOT=Path(__file__).resolve().parents[2]
async def main():
 with tempfile.TemporaryDirectory(prefix='sf-local-real-')as td:
  root=Path(td);pkg=root/'runtime'/'local_engine';pkg.mkdir(parents=True)
  with zipfile.ZipFile(ROOT/'downloads/v42/SceneForge-Veo-v42-Source.zip')as archive:
   for name in archive.namelist():
    if name.startswith('local_engine/')and name.endswith('.py')and '/'not in name[len('local_engine/'):]: (pkg/Path(name).name).write_bytes(archive.read(name))
  for name in ['cpu_analysis.py','cpu_worker.py','motion.py','local_scene_analyzer.py','region_tracking.py','cpu_checkpoint.py']:(pkg/name).write_bytes((ROOT/'veo-node-v46/local_engine'/name).read_bytes())
  sys.path.insert(0,str(pkg.parent));os.environ['PYTHONPATH']=str(pkg.parent)+os.pathsep+os.environ.get('PYTHONPATH','')
  module=importlib.import_module('local_engine.cpu_analysis');app=FastAPI();data=root/'data';data.mkdir();jobs=module.install_cpu_analysis(app,data)
  video=root/'real.mp4';subprocess.run(['ffmpeg','-v','error','-i','/tmp/sceneforge-real-walking.avi','-t','8','-an','-c:v','libx264','-pix_fmt','yuv420p','-y',str(video)],check=True);raw=video.read_bytes();Path('/tmp/sceneforge-local-source-real.mp4').write_bytes(raw)
  async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://test')as client:
   r=await client.post('/local-api/analysis/local/upload?duration=8&threshold=27&min_scene=.35&technical=true&ocr=false&transcribe=false&room_id=keep-room',headers={'X-SceneForge-Scene-Intervals':json.dumps([{'id':'preserve-scene','start':0,'end':8}])},content=raw);assert r.status_code==200,r.text;id=r.json()['id']
   for _ in range(600):
    job=(await client.get('/local-api/analysis/local/jobs/'+id)).json()
    if job['state']in ['done','error','paused']:break
    await asyncio.sleep(.05)
   assert job['state']=='done',job
   result=job['result'];assert result['provider_requests']==0 and result['local_scene_analyzer_version']==1 and result['source_sha256']==hashlib.sha256(raw).hexdigest()
   assert job['room_id']=='keep-room' and result['scenes'][0]['start']==0 and result['scenes'][-1]['end']==8
   assert result['scenes'][0]['scene_id']=='preserve-scene'
   assert result['transcript']==[] and all(s['local_scene_analysis']['ACTION_TIMELINE'] for s in result['scenes'])
   folder=ROOT/'diagnostics/local-scene-analyzer';folder.mkdir(exist_ok=True);(folder/'actual-cpu-job.json').write_text(json.dumps(result,indent=2))
   # Scene checkpoints remain reusable; no scheduled/background continuous work.
   r=await client.post('/local-api/analysis/local/upload?duration=8&threshold=27&min_scene=.35&technical=true&ocr=false&transcribe=false&room_id=keep-room',headers={'X-SceneForge-Scene-Intervals':json.dumps([{'id':'preserve-scene','start':0,'end':8}])},content=raw);id=r.json()['id'];cancel=await client.post('/local-api/analysis/local/jobs/'+id+'/cancel',json={});assert cancel.status_code==200 and cancel.json()['state']=='paused',cancel.text
   assert cancel.json()['resumable'];await client.post('/local-api/analysis/local/jobs/'+id+'/resume',json={'confirm':True})
   for _ in range(600):
    resumed=(await client.get('/local-api/analysis/local/jobs/'+id)).json()
    if resumed['state']in ['done','error','paused']:break
    await asyncio.sleep(.05)
   assert resumed['state']=='done',resumed
   assert resumed['result']['source_sha256']==result['source_sha256'] and resumed['room_id']=='keep-room'
   count=len(jobs);bad=await client.post('/local-api/analysis/local/upload?duration=8&technical=true',headers={'X-SceneForge-Scene-Intervals':json.dumps([{'id':'bad','start':0,'end':4}])},content=raw);assert bad.status_code==400 and len(jobs)==count
   manual=[{'id':'manual-A','start':0,'end':3.125},{'id':'manual-B','start':3.125,'end':8}]
   accepted=await client.post('/local-api/analysis/local/upload?duration=8&technical=true&ocr=false&transcribe=false&room_id=keep-room',headers={'X-SceneForge-Scene-Intervals':json.dumps(manual)},content=raw);assert accepted.status_code==200,accepted.text;manual_id=accepted.json()['id']
   for _ in range(600):
    existing=(await client.get('/local-api/analysis/local/jobs/'+manual_id)).json()
    if existing['state']in ['done','error','paused']:break
    await asyncio.sleep(.05)
   assert existing['state']=='done',existing
   assert [{'id':s['scene_id'],'start':s['start'],'end':s['end']}for s in existing['result']['scenes']]==manual,'manual cuts/IDs were changed'
   # Other analysis sources retain the legacy lightweight CPU path by default.
   legacy=await client.post('/local-api/analysis/local/upload?duration=8&threshold=27&min_scene=.35&ocr=false&transcribe=false&room_id=keep-room',headers={'X-SceneForge-Scene-Intervals':json.dumps([{'id':'preserve-scene','start':0,'end':8}])},content=raw);legacy_id=legacy.json()['id']
   for _ in range(600):
    old=(await client.get('/local-api/analysis/local/jobs/'+legacy_id)).json()
    if old['state']in ['done','error','paused']:break
    await asyncio.sleep(.05)
   assert old['state']=='done'and old['technical']is False and old['result']['local_scene_analyzer_version']==0,old
   assert all(row.get('local_scene_analysis')is None for row in old['result']['scenes'])
  print('PASS real recording through CPU upload → proxy → OpenCV timeline → JSON; original intervals/hash/room preserved, zero providers; pause/resume.')
if __name__=='__main__':asyncio.run(main())

"""Before/after isolated worker timing/RSS on the same real video and common proxy."""
import hashlib,json,os,shutil,subprocess,sys,tempfile,time,zipfile,statistics
from pathlib import Path
import psutil
ROOT=Path(__file__).resolve().parents[2]
NAMES=['walking','david','dudek','faceocc2']

def runtime(root,new):
 pkg=root/'local_engine';pkg.mkdir(parents=True)
 with zipfile.ZipFile(ROOT/'downloads/v42/SceneForge-Veo-v42-Source.zip')as z:
  for name in z.namelist():
   if name.startswith('local_engine/')and name.endswith('.py')and '/'not in name[len('local_engine/'):]: (pkg/Path(name).name).write_bytes(z.read(name))
 if new:
  for name in ['cpu_worker.py','motion.py','local_scene_analyzer.py','region_tracking.py','cpu_checkpoint.py']:(pkg/name).write_bytes((ROOT/'veo-node-v46/local_engine'/name).read_bytes())
 return pkg.parent


def trial(engine,work):
 env={**os.environ,'PYTHONPATH':str(engine)+os.pathsep+os.environ.get('PYTHONPATH','')};start=time.perf_counter();peak=0;cpus={}
 process=subprocess.Popen([sys.executable,'-m','local_engine.cpu_worker',str(work/'config.json')],env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 while process.poll()is None:
  try:
   tree=[psutil.Process(process.pid)]+psutil.Process(process.pid).children(recursive=True);rss=0
   for child in tree:
    try:rss+=child.memory_info().rss;cpu=child.cpu_times();cpus[child.pid]=cpu.user+cpu.system
    except psutil.Error:pass
   peak=max(peak,rss)
  except psutil.Error:pass
  time.sleep(.02)
 out,err=process.communicate();assert process.returncode==0,err.decode()[-3000:]
 result=json.loads((work/'result.json').read_text());return {'wall_seconds':round(time.perf_counter()-start,4),'peak_worker_tree_rss_mib':round(peak/1024**2,2),'sampled_worker_tree_cpu_seconds':round(sum(cpus.values()),4),'scene_count':len(result['scenes']),'provider_requests':result['provider_requests']}


def run():
 report=[]
 with tempfile.TemporaryDirectory(prefix='sf-real-before-after-')as td:
  root=Path(td);before=runtime(root/'before',False);after=runtime(root/'after',True)
  for name in NAMES:
   folder=root/name;folder.mkdir();video=Path('/tmp/sceneforge-real-'+name+('.avi'if name=='walking'else'.webm'));source=folder/'input.mp4'
   subprocess.run(['ffmpeg','-v','error','-i',str(video),'-t','8','-an','-c:v','libx264','-pix_fmt','yuv420p','-y',str(source)],check=True)
   meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(source)]));v=next(s for s in meta['streams']if s['codec_type']=='video');num,den=map(float,v['avg_frame_rate'].split('/'));fps=min(num/den,24);duration=float(meta['format']['duration']);proxy=folder/'common-proxy.avi'
   subprocess.run(['ffmpeg','-v','error','-threads','2','-i',str(source),'-an','-vf','scale=480:480:force_original_aspect_ratio=decrease:force_divisible_by=2,fps='+str(fps),'-c:v','mjpeg','-q:v','5','-threads','2','-y',str(proxy)],check=True)
   variants={}
   for label,engine in [('before',before),('after',after)]:
    samples=[]
    for repeat in range(2):
     work=folder/(label+str(repeat));work.mkdir();shutil.copy2(source,work/'source');shutil.copy2(proxy,work/'proxy.avi')
     config={'work':str(work),'data':str(root),'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'fps':fps,'duration':duration,'width':v['width'],'height':v['height'],'audio':False,'threshold':27,'min_scene':.35,'technical':label=='after','transcribe':False,'ocr':False,'language':None};(work/'config.json').write_text(json.dumps(config));samples.append(trial(engine,work))
    variants[label]={'trials':samples,'median_wall_seconds':statistics.median(s['wall_seconds']for s in samples),'max_worker_tree_rss_mib':max(s['peak_worker_tree_rss_mib']for s in samples)}
   report.append({'name':name,'source_seconds':duration,'source_sha256':hashlib.sha256(video.read_bytes()).hexdigest(),**variants})
 folder=ROOT/'diagnostics/local-scene-analyzer';(folder/'real-worker-before-after.json').write_text(json.dumps({'scope':'actual worker incl scene detection, source evidence and camera/region analysis; shared proxy creation excluded; 2 independent runs each','machine':'cloud Linux CPU, not Windows user hardware','gpu':'not used; NVIDIA utilization unavailable','cpu_measurement':'process tree polling every 20ms; very short children may be undercounted','results':report},indent=2));print(json.dumps([{r['name']:{k:r[k]['median_wall_seconds']for k in ['before','after']}}for r in report],indent=2))
if __name__=='__main__':run()

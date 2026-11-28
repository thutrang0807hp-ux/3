"""Measured before/after on unmodified real OpenCV recordings (not synthetic certification)."""
import argparse,hashlib,importlib.util,json,statistics,sys,time,threading,zipfile
from pathlib import Path
import cv2,numpy as np,psutil
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'veo-node-v46'))
from local_engine.local_scene_analyzer import analyze_scene
from local_engine.motion import measure_motion
cv2.setNumThreads(2);cv2.ocl.setUseOpenCL(False)
SOURCES={
 'walking':('https://raw.githubusercontent.com/opencv/opencv/4.x/samples/data/vtest.avi','/tmp/sceneforge-real-walking.avi','stationary background; multiple people walking'),
 'david':('https://raw.githubusercontent.com/opencv/opencv_extra/4.x/testdata/cv/tracking/david/data/david.webm','/tmp/sceneforge-real-david.webm','person and camera/image-field motion, low light'),
 'dudek':('https://raw.githubusercontent.com/opencv/opencv_extra/4.x/testdata/cv/tracking/dudek/data/dudek.webm','/tmp/sceneforge-real-dudek.webm','upper body/head motion; cluttered indoor scene'),
 'faceocc2':('https://raw.githubusercontent.com/opencv/opencv_extra/4.x/testdata/cv/tracking/faceocc2/data/faceocc2.webm','/tmp/sceneforge-real-faceocc2.webm','head/hand and held object; partial occlusion'),
}

def measured(fn):
 proc=psutil.Process();peak=proc.memory_info().rss;stop=threading.Event()
 def watch():
  nonlocal peak
  while not stop.wait(.01):peak=max(peak,proc.memory_info().rss)
 watcher=threading.Thread(target=watch);watcher.start();wall=time.perf_counter();cpu=time.process_time()
 try:r=fn()
 finally:wall=time.perf_counter()-wall;cpu=time.process_time()-cpu;stop.set();watcher.join()
 return r,{'wall_seconds':round(wall,4),'cpu_seconds':round(cpu,4),'process_peak_rss_mib':round(peak/1024**2,2),'average_cpu_percent_of_one_core':round(cpu/max(wall,1e-9)*100,1),'gpu_utilization':None,'gpu_note':'CPU code; OpenCL disabled. No NVIDIA device telemetry on this cloud machine.'}


def run(seconds=8):
 results=[];outputs={}
 for name,(url,file,annotation)in SOURCES.items():
  path=Path(file)
  if not path.exists():raise RuntimeError('Download the documented real video first: '+url)
  cap=cv2.VideoCapture(str(path));fps=cap.get(cv2.CAP_PROP_FPS);frames=[]
  for _ in range(round(seconds*fps)):
   ok,frame=cap.read()
   if not ok:break
   h,w=frame.shape[:2];factor=min(1,480/max(w,h));frames.append(cv2.resize(frame,(round(w*factor),round(h*factor))))
  cap.release();end=len(frames)/fps
  def read(t):return frames[min(len(frames)-1,max(0,round(t*fps)))].copy()
  before,before_stats=measured(lambda:measure_motion(read,0,end,fps))
  after,after_stats=measured(lambda:analyze_scene(read,0,end,fps))
  assert after['CONFIDENCE']['semantic_action']==0 and after['HUMAN_POSE']['state']=='not_available_in_phase_1'
  assert all(x<y for x,y in zip(after['sampling']['times'],after['sampling']['times'][1:]))
  assert all(0<=r['start']<r['end']<=end for r in after['ACTION_TIMELINE'])
  assert len(after['ACTION_TIMELINE'])>1 and len(after['OBJECT_MOTION']['tracks'])>0,(name,after)
  if name=='walking':assert sum(s['reliable']and np.hypot(s.get('dx',0),s.get('dy',0))<.025 for s in after['CAMERA_MOTION']['samples'])/len(after['CAMERA_MOTION']['samples'])>.9,'stationary real background confused with pedestrians'
  rows={'name':name,'url':url,'source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'interval':[0,end],'fps':fps,'manual_observation':annotation,'before':{'stats':before_stats,'camera':before,'timeline_phases':0,'tracked_regions':0},'after':{'stats':after_stats,'camera':after['legacy_camera'],'timeline_phases':len(after['ACTION_TIMELINE']),'tracked_regions':len(after['OBJECT_MOTION']['tracks']),'sample_count':len(after['sampling']['times'])},'quality_scope':'coarse manually inspected scene category, timestamp/unknown invariants; no ground-truth joint/action recognition score'}
  results.append(rows);outputs[name]=after
 folder=ROOT/'diagnostics/local-scene-analyzer';folder.mkdir(exist_ok=True)
 (folder/'real-video-benchmark.json').write_text(json.dumps({'version':1,'opencv':cv2.__version__,'threads':2,'machine':'cloud Linux CPU, not user Windows/NVIDIA hardware','real_recordings':results,'not_certified':['product-only rotation','opening/closing a cap','exact pose and hand joints','all nine requested real-video categories','Windows hardware CPU/RAM/GPU performance']},indent=2))
 (folder/'real-scene-results.json').write_text(json.dumps(outputs,indent=2))
 print(json.dumps([{r['name']:{'before_s':r['before']['stats']['wall_seconds'],'after_s':r['after']['stats']['wall_seconds'],'phases':r['after']['timeline_phases'],'regions':r['after']['tracked_regions']}}for r in results],indent=2))
if __name__=='__main__':run()

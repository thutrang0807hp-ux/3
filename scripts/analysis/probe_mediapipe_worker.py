"""Phase-2 experiment only: run in an isolated interpreter, not the app venv.
No download, provider call, app import or project write. Accept local official
.task models, measure CPU inference, retain raw estimated landmarks for review.
Detection coverage is never reported as anatomical/action accuracy.
"""
import argparse,hashlib,json,math,os,sys,tempfile,time,zipfile
from pathlib import Path
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[key]='2'
os.environ.setdefault('MPLCONFIGDIR',str(Path(tempfile.gettempdir())/'sceneforge-mediapipe-mpl'))


def model_info(path):
 p=Path(path)
 if not p.is_file():raise ValueError('Model chưa có trên máy: '+str(p))
 if not 0<p.stat().st_size<=25*1024**2:raise ValueError('Model thử nghiệm phải nằm trong 25 MiB.')
 if not zipfile.is_zipfile(p):raise ValueError('Model phải là bundle .task thật, không phải trang HTML hoặc LFS pointer.')
 with zipfile.ZipFile(p)as z:
  if z.testzip()is not None or not any(n.endswith('.tflite')for n in z.namelist()):raise ValueError('Bundle model thiếu TFLite hoặc bị hỏng.')
 return {'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}


def number(value):
 try:n=float(value)
 except(TypeError,ValueError):return None
 return round(n,6)if math.isfinite(n)else None


def landmarks(points):
 return [{key:number(getattr(point,key,None))for key in ('x','y','z','visibility','presence')}for point in points]


def observations(role,result):
 groups=result.hand_landmarks if role=='hand'else result.pose_landmarks
 expected=21 if role=='hand'else 33;out=[]
 for index,points in enumerate(groups):
  row={'candidate_index':index,'landmarks':landmarks(points),'expected_landmark_count':expected,'complete':len(points)==expected,'identity':None,'semantic_action':None,'provenance':'mediapipe_model_estimate_not_confirmed_ground_truth'}
  if role=='hand':
   classes=result.handedness[index]if index<len(result.handedness)else[]
   row['handedness_estimates']=[{'label':c.category_name,'score':number(c.score)}for c in classes]
   row['person_binding']=None
  out.append(row)
 return out


def peak_rss_mib():
 try:
  import resource
  value=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
  return round(value/(1024**2 if sys.platform=='darwin'else 1024),2)
 except ImportError:
  try:
   import ctypes
   from ctypes import wintypes
   class Memory(ctypes.Structure):
    _fields_=[('cb',wintypes.DWORD),('PageFaultCount',wintypes.DWORD)]+[(n,ctypes.c_size_t)for n in ('PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage','QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage')]
   counters=Memory();counters.cb=ctypes.sizeof(counters)
   process=ctypes.windll.kernel32.GetCurrentProcess;process.restype=wintypes.HANDLE
   if ctypes.windll.psapi.GetProcessMemoryInfo(process(),ctypes.byref(counters),counters.cb):return round(counters.PeakWorkingSetSize/1024**2,2)
  except(Exception):pass
 return None


def main():
 p=argparse.ArgumentParser();p.add_argument('--video');p.add_argument('--hand-model');p.add_argument('--pose-model');p.add_argument('--output',required=True);p.add_argument('--max-seconds',type=float,default=8);p.add_argument('--sample-hz',type=float,default=6);args=p.parse_args()
 if not 0<args.max_seconds<=40 or not 0<args.sample_hz<=12:p.error('Giới hạn thử: 0–40 giây, 0–12 Hz.')
 models={role:(path,model_info(path))for role,path in [('hand',args.hand_model),('pose',args.pose_model)]if path}
 if models and not args.video:p.error('Model cần video thử thật.')
 if args.video and not Path(args.video).is_file():p.error('Video chưa có trên máy.')
 started=time.perf_counter();cpu_started=time.process_time()
 import cv2,mediapipe as mp,numpy as np
 from mediapipe.tasks.python import vision
 report={'schema_version':2,'experiment_only':True,'integrated_into_app':False,'provider_requests':0,'mediapipe':mp.__version__,'opencv':cv2.__version__,'numpy':np.__version__,'import_seconds':round(time.perf_counter()-started,3),'runs':[],'quality_certified':False,'delegate':'CPU','opencl':False,'opencv_threads':2,'inference_thread_limit':'OpenCV/BLAS limited; MediaPipe internal thread count not independently verified','unknown_fields':['semantic_action','grip_contact','product_operation','person_identity','cross_frame_identity','hand_to_person_binding'],'gpu_utilization_measured':False};cv2.setNumThreads(2);cv2.ocl.setUseOpenCL(False)
 for role,(model,info)in models.items():
  base=mp.tasks.BaseOptions(model_asset_path=model,delegate=mp.tasks.BaseOptions.Delegate.CPU)
  options=vision.HandLandmarkerOptions(base_options=base,running_mode=vision.RunningMode.VIDEO,num_hands=2)if role=='hand'else vision.PoseLandmarkerOptions(base_options=base,running_mode=vision.RunningMode.VIDEO,num_poses=1)
  factory=vision.HandLandmarker if role=='hand'else vision.PoseLandmarker;cap=cv2.VideoCapture(args.video);fps=cap.get(cv2.CAP_PROP_FPS)
  if not cap.isOpened()or not math.isfinite(fps)or fps<=0:raise ValueError('Không đọc được FPS/video thật.')
  rows=[];elapsed=[];index=0;next_at=0.;last_timestamp=-1;run_started=time.perf_counter()
  try:
   with factory.create_from_options(options)as engine:
    while index/fps<args.max_seconds:
     ok,frame=cap.read()
     if not ok:break
     at=index/fps
     if at+1e-6>=next_at:
      # Frame-index timestamps assume CFR. Original VFR needs separate review.
      timestamp=max(last_timestamp+1,round(at*1000));last_timestamp=timestamp;next_at+=1/args.sample_hz
      image=mp.Image(image_format=mp.ImageFormat.SRGB,data=cv2.cvtColor(frame,cv2.COLOR_BGR2RGB));tick=time.perf_counter();result=engine.detect_for_video(image,timestamp);elapsed.append(time.perf_counter()-tick)
      rows.append({'at':round(at,6),'timestamp_ms':timestamp,'observations':observations(role,result)});print(json.dumps({'phase':'probe','role':role,'at':round(at,3)}),file=sys.stderr,flush=True)
     index+=1
  finally:cap.release()
  detected=sum(bool(r['observations'])for r in rows)
  report['runs'].append({'role':role,'model':info,'samples':len(rows),'detected_samples':detected,'coverage':detected/max(1,len(rows)),'coverage_is_accuracy':False,'inference_seconds':round(sum(elapsed),4),'mean_inference_seconds':round(sum(elapsed)/max(1,len(rows)),4),'run_wall_seconds':round(time.perf_counter()-run_started,4),'timestamp_basis':'decoded_frame_index_over_fps_CFR_assumption','observations':rows})
 report.update(wall_seconds=round(time.perf_counter()-started,4),cpu_seconds=round(time.process_time()-cpu_started,4),peak_process_rss_mib=peak_rss_mib(),model_inference_tested=bool(report['runs']),model_quality_note='Raw model estimates retained for human/annotated review; coverage is not accuracy and no integration decision is automatic.')
 output=Path(args.output);output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(report,indent=2,allow_nan=False));print(json.dumps({k:v for k,v in report.items()if k!='runs'},indent=2))

if __name__=='__main__':main()

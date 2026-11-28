"""Stage-2 experiment ONLY. Run in a separate environment, never the app venv.
Models must be provided as local files. No automatic download or app integration.
"""
import argparse,json,os,time,tempfile
from pathlib import Path
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[key]='2'
os.environ.setdefault('MPLCONFIGDIR',str(Path(tempfile.gettempdir())/'sceneforge-mediapipe-mpl'))

def main():
 p=argparse.ArgumentParser();p.add_argument('--video');p.add_argument('--hand-model');p.add_argument('--pose-model');p.add_argument('--output',required=True);args=p.parse_args();start=time.perf_counter()
 import cv2,mediapipe as mp,numpy as np
 from mediapipe.tasks.python import vision
 report={'experiment_only':True,'integrated_into_app':False,'mediapipe':mp.__version__,'opencv':cv2.__version__,'numpy':np.__version__,'import_seconds':round(time.perf_counter()-start,3),'runs':[],'quality_certified':False};cv2.setNumThreads(2);cv2.ocl.setUseOpenCL(False)
 if args.video:
  for role,model in [('hand',args.hand_model),('pose',args.pose_model)]:
   if not model:continue
   if not Path(model).is_file():raise FileNotFoundError('Provide a local model; no download: '+model)
   base=mp.tasks.BaseOptions(model_asset_path=model,delegate=mp.tasks.BaseOptions.Delegate.CPU)
   options=vision.HandLandmarkerOptions(base_options=base,running_mode=vision.RunningMode.VIDEO,num_hands=2)if role=='hand'else vision.PoseLandmarkerOptions(base_options=base,running_mode=vision.RunningMode.VIDEO,num_poses=1)
   factory=vision.HandLandmarker if role=='hand'else vision.PoseLandmarker;cap=cv2.VideoCapture(args.video);fps=cap.get(cv2.CAP_PROP_FPS);samples=0;detections=0;elapsed=[];index=0
   with factory.create_from_options(options)as engine:
    while index<fps*40:
     ok,frame=cap.read()
     if not ok:break
     if index%max(1,round(fps/6))==0:
      tick=time.perf_counter();result=engine.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB,data=cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)),round(index/fps*1000));elapsed.append(time.perf_counter()-tick);samples+=1;detections+=bool(result.hand_landmarks if role=='hand'else result.pose_landmarks)
     index+=1
   cap.release();report['runs'].append({'role':role,'samples':samples,'detected_samples':detections,'inference_seconds':sum(elapsed),'mean_seconds':sum(elapsed)/max(1,samples),'note':'Detection counts are not accuracy; compare against annotated real clips before deciding integration.'})
 Path(args.output).write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=='__main__':main()

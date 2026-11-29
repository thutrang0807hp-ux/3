"""Offline experiment: square crop fallback only on samples with no hand.
Coordinates map back to the untouched source frame. Never infer action/identity.
Not imported by the application and not an automatic integration decision.
"""
import argparse,json,os,time
from pathlib import Path
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[key]='2'
from probe_mediapipe_worker import observations,peak_rss_mib

def square_regions(width,height):
 size=min(width,height)
 return [(0,0,size,size),(width-size,height-size,size,size)]if width!=height else []

def main():
 p=argparse.ArgumentParser();p.add_argument('--video',required=True);p.add_argument('--baseline',required=True);p.add_argument('--model',required=True);p.add_argument('--output',required=True);args=p.parse_args()
 import cv2,mediapipe as mp
 from mediapipe.tasks.python import vision
 cv2.setNumThreads(2);cv2.ocl.setUseOpenCL(False);started=time.perf_counter();cpu=time.process_time()
 baseline=json.loads(Path(args.baseline).read_text());rows=next(r for r in baseline['runs']if r['role']=='hand')['observations'];cap=cv2.VideoCapture(args.video);fps=cap.get(cv2.CAP_PROP_FPS)
 if not cap.isOpened()or fps<=0:raise ValueError('Video/FPS unavailable')
 options=vision.HandLandmarkerOptions(base_options=mp.tasks.BaseOptions(model_asset_path=args.model,delegate=mp.tasks.BaseOptions.Delegate.CPU),running_mode=vision.RunningMode.IMAGE,num_hands=2)
 output=[];calls=0;inference=0.;frame_index=0
 try:
  with vision.HandLandmarker.create_from_options(options)as engine:
   for sample in rows:
    target=round(sample['at']*fps);frame=None
    while frame_index<=target:
     ok,frame=cap.read();frame_index+=1
     if not ok:raise ValueError('Video ended before a baseline sample')
    h,w=frame.shape[:2];found=[]
    if not sample['observations']:
     for x,y,cw,ch in square_regions(w,h):
      rgb=cv2.cvtColor(frame[y:y+ch,x:x+cw],cv2.COLOR_BGR2RGB);image=mp.Image(image_format=mp.ImageFormat.SRGB,data=rgb);tick=time.perf_counter();result=engine.detect(image);inference+=time.perf_counter()-tick;calls+=1
      for item in observations('hand',result):
       item['crop_xywh']=[x/w,y/h,cw/w,ch/h];item['provenance']='mediapipe_crop_fallback_estimate_not_ground_truth'
       for point in item['landmarks']:
        point['x']=(x+point['x']*cw)/w;point['y']=(y+point['y']*ch)/h;point['z']=point['z']*cw/w if point['z']is not None else None
       found.append(item)
    output.append({**sample,'fallback_observations':found});print('crop sample '+str(sample['at']),flush=True)
 finally:cap.release()
 before=sum(bool(s['observations'])for s in rows);after=sum(bool(s['observations']or s['fallback_observations'])for s in output)
 report={'experiment_only':True,'integrated_into_app':False,'quality_certified':False,'samples':len(rows),'baseline_detected_samples':before,'with_fallback_detected_samples':after,'crop_calls':calls,'inference_seconds':round(inference,4),'wall_seconds_excluding_import':round(time.perf_counter()-started,4),'cpu_seconds_excluding_import':round(time.process_time()-cpu,4),'peak_process_rss_mib':peak_rss_mib(),'coverage_is_accuracy':False,'duplicate_crops_not_fused':True,'observations':output}
 Path(args.output).write_text(json.dumps(report,indent=2,allow_nan=False));print(json.dumps({k:v for k,v in report.items()if k!='observations'}))
if __name__=='__main__':main()

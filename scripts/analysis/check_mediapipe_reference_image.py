"""Run actual Hand Landmarker against the official thumb-up reference fixture.
Expected landmarks are a regression reference, not human ground-truth accuracy.
Run only under the isolated MediaPipe interpreter/environment.
"""
import argparse,json,math,os,re
from pathlib import Path
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[key]='2'
def main():
 p=argparse.ArgumentParser();p.add_argument('--model',required=True);p.add_argument('--image',required=True);p.add_argument('--expected',required=True);p.add_argument('--output',required=True);args=p.parse_args()
 import cv2,mediapipe as mp
 from mediapipe.tasks.python import vision
 cv2.setNumThreads(2);cv2.ocl.setUseOpenCL(False)
 text=Path(args.expected).read_text().split('world_landmarks')[0];text=text[text.index('landmarks {'):];expected=[]
 for block in re.findall(r'landmark\s*\{([^}]+)\}',text):
  expected.append({k:float(re.search(r'\b'+k+r':\s*([-+\deE.]+)',block).group(1))for k in ('x','y','z')})
 options=vision.HandLandmarkerOptions(base_options=mp.tasks.BaseOptions(model_asset_path=args.model,delegate=mp.tasks.BaseOptions.Delegate.CPU),running_mode=vision.RunningMode.IMAGE,num_hands=2)
 with vision.HandLandmarker.create_from_options(options)as engine:result=engine.detect(mp.Image.create_from_file(args.image))
 assert len(result.hand_landmarks)==1 and len(result.hand_landmarks[0])==len(expected)==21
 delta=[max(abs(getattr(p,k)-e[k])for k in ('x','y'))for p,e in zip(result.hand_landmarks[0],expected)]
 report={'actual_model_inference':True,'fixture':'official mediapipe-assets/thumb_up.jpg + thumb_up_landmarks.pbtxt','landmarks':21,'max_abs_xy_delta_from_reference':max(delta),'mean_abs_xy_delta_from_reference':sum(delta)/len(delta),'reference_tolerance':.03,'within_reference_tolerance':all(d<.03 for d in delta),'scope':'single static image regression, not temporal or general hand accuracy','handedness':[{'label':c.category_name,'score':c.score}for c in result.handedness[0]]}
 Path(args.output).write_text(json.dumps(report,indent=2));assert report['within_reference_tolerance'],report;print(json.dumps(report,indent=2))
if __name__=='__main__':main()

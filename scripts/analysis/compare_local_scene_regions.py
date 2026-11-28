"""Report actual overlap limitations against public tracking annotations; never manufacture a pass."""
import json,re,statistics
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[2];folder=ROOT/'diagnostics/local-scene-analyzer';data=json.loads((folder/'real-scene-results.json').read_text());scores=[]
for name in ['david','dudek','faceocc2']:
 gt=[list(map(float,re.split(r'[,\s]+',l.strip())))for l in Path('/tmp/sceneforge-real-'+name+'-gt.txt').read_text().splitlines()if l.strip()];cap=cv2.VideoCapture('/tmp/sceneforge-real-'+name+'.webm');w=cap.get(cv2.CAP_PROP_FRAME_WIDTH);h=cap.get(cv2.CAP_PROP_FRAME_HEIGHT);fps=cap.get(cv2.CAP_PROP_FPS);cap.release();a=data[name];hits=0;total=0;ious=[]
 for c in a['CAMERA_MOTION']['samples']:
  t=c['end'];idx=min(len(gt)-1,round(t*fps));x,y,bw,bh=gt[idx][:4];target=[x/w,y/h,bw/w,bh/h];regions=[r for track in a['OBJECT_MOTION']['tracks']for r in track['samples']if abs(r['at']-t)<.0001];total+=1
  if any(x/w<=r['center'][0]<=(x+bw)/w and y/h<=r['center'][1]<=(y+bh)/h for r in regions):hits+=1
  best=0
  for r in regions:
   rx,ry,rw,rh=r['bbox'];tx,ty,tw,th=target;inter=max(0,min(rx+rw,tx+tw)-max(rx,tx))*max(0,min(ry+rh,ty+th)-max(ry,ty));best=max(best,inter/max(1e-9,rw*rh+tw*th-inter))
  ious.append(best)
 scores.append({'source':name,'scored_samples':total,'fraction_with_any_region_center_in_annotated_target':round(hits/max(1,total),3),'mean_best_region_box_iou_with_annotated_target':round(statistics.mean(ious),3),'limitation':'candidate ROIs/feature regions are not semantic segmentation; partial occlusion and drift remain explicit; no confirmed target identity'})
report={'scope':'unmodified OpenCV tracking videos and public gt.txt annotations; first 8 seconds','scores':scores,'certified_semantic_or_full_object_tracking':False};(folder/'real-region-ground-truth-comparison.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))

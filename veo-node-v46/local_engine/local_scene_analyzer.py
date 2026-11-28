"""CPU-only scene measurements. No network, semantic model, product or action recognition.

All boxes and velocities are normalized to frame size. Source timestamps are absolute.
Phase 1 deliberately leaves anatomy, object identity, 3D pose and contact UNKNOWN.
"""
import math,time,statistics,hashlib,json,base64
import cv2,numpy as np
from .motion import estimate_pair
from .region_tracking import face_seeds,track_rois
VERSION=1


def peak_memory_bytes():
 try:
  import resource,sys
  value=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
  return int(value if sys.platform=='darwin'else value*1024)
 except ImportError:
  try:
   import ctypes
   from ctypes import wintypes
   class Counters(ctypes.Structure):
    _fields_=[('cb',wintypes.DWORD),('faults',wintypes.DWORD)]+[(name,ctypes.c_size_t)for name in ('peak_working_set','working_set','peak_paged_pool','paged_pool','peak_nonpaged_pool','nonpaged_pool','pagefile','peak_pagefile')]
   info=Counters();info.cb=ctypes.sizeof(info);kernel=ctypes.windll.kernel32;kernel.GetCurrentProcess.restype=ctypes.c_void_p
   return int(info.peak_working_set)if ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(kernel.GetCurrentProcess()),ctypes.byref(info),info.cb)else None
  except (AttributeError,OSError):return None


def visual(frame):
 gray=cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY);h,w=gray.shape
 tiles=[]
 for y in range(3):
  for x in range(3):
   a=gray[y*h//3:(y+1)*h//3,x*w//3:(x+1)*w//3]
   tiles.append({'cell':[x,y],'brightness':round(float(a.mean()),2),'laplacian':round(float(cv2.Laplacian(a,cv2.CV_64F).var()),2)})
 return {'brightness':round(float(gray.mean()),2),'contrast_std':round(float(gray.std()),2),'dark_fraction':round(float(np.mean(gray<40)),4),'bright_fraction':round(float(np.mean(gray>215)),4),'laplacian':round(float(cv2.Laplacian(gray,cv2.CV_64F).var()),2),'tiles':tiles}


def regions(q,residual,shape,previous,next_id,at):
 if q is None or residual is None:return [],next_id
 h,w=shape;speed=np.linalg.norm(residual,axis=1);moving=speed>.018
 if np.count_nonzero(moving)<4:return [],next_id
 mask=np.zeros((h,w),np.uint8)
 for x,y in q[moving]:cv2.circle(mask,(int(x),int(y)),max(4,round(min(h,w)*.025)),255,-1)
 count,labels,stats,_=cv2.connectedComponentsWithStats(mask);found=[];used=set()
 for label in range(1,count):
  x,y,bw,bh,area=stats[label];inside=moving&(q[:,0]>=x)&(q[:,0]<x+bw)&(q[:,1]>=y)&(q[:,1]<y+bh)
  if inside.sum()<6 or area/(w*h)>.7:continue
  bbox=[x/w,y/h,bw/w,bh/h];center=[(x+bw/2)/w,(y+bh/2)/h];match=None;distance=.18
  for old in previous:
   if old['id']in used or at-old['at']>1.:continue
   d=math.dist(center,old['center'])
   if d<distance:match=old['id'];distance=d
  if match is None:match='region-'+str(next_id);next_id+=1
  used.add(match);v=np.median(residual[inside],axis=0)
  found.append({'id':match,'at':at,'bbox':[round(float(v),4)for v in bbox],'center':[round(float(v),4)for v in center],'velocity':[round(float(v[0]),5),round(float(v[1]),5)],'speed':round(float(np.linalg.norm(v)),5),'feature_count':int(inside.sum()),'confidence':round(min(.75,.3+inside.sum()/60),3),'identity':'unknown','motion_basis':'camera_compensated','measurement':'camera-compensated 2D feature cluster'})
 return sorted(found,key=lambda r:r['feature_count'],reverse=True)[:8],next_id


def direction(x,y,threshold=.015):
 if math.hypot(x,y)<threshold:return 'stationary'
 return ('right'if x>0 else'left')if abs(x)>abs(y)*1.5 else('down'if y>0 else'up')if abs(y)>abs(x)*1.5 else('down-'if y>0 else'up-')+('right'if x>0 else'left')


def analyze_scene(read_frame,start,end,fps,progress=None,sample_sink=None):
 begin=time.monotonic();cpu=time.process_time();cv2.setNumThreads(2);cv2.ocl.setUseOpenCL(False);cv2.setRNGSeed(0)
 first=max(0,round(start*fps)/fps);last=max(first,min(end-1/fps,round((end-1/fps)*fps)/fps))
 frame=read_frame(first);middle=(start+end)/2;middle_error=abs(first-middle)
 if sample_sink is not None:sample_sink.update(initial=(first,frame.copy()),middle=(first,frame.copy()),final=(first,frame.copy()))
 gray=cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY);initial_visual=visual(frame);samples=[];times=[first];keyframes=[first];tracks={};previous=[];next_id=1;quiet=0;at=first;roi_seeds=face_seeds(gray);initial_candidates=[dict(r)for r in roi_seeds];lost_events=[];last_redetect=first;candidate_counter=len(roi_seeds);roi_history={};key_candidates=[];first_frame=frame.copy()
 while at<last-1e-6:
  if len(samples)>=7200:break
  if samples:
   latest=samples[-1];moving=max([latest['residual_speed'],latest['global_activity']]+[o['speed']for o in latest['regions']]);rate=12 if moving>.12 or latest.get('visual_change')else 6 if moving>.018 or not latest['camera']['reliable']else 2 if quiet>=3 else 6
  else:rate=6
  t=min(last,max(at+1/fps,round((at+1/min(rate,fps))*fps)/fps));current=read_frame(t);g=cv2.cvtColor(current,cv2.COLOR_BGR2GRAY);dt=t-at
  if sample_sink is not None:
   if abs(t-middle)<middle_error:sample_sink['middle']=(t,current.copy());middle_error=abs(t-middle)
   sample_sink['final']=(t,current.copy())
  if at-last_redetect>=1. and not any(r['id'].startswith('candidate-')for r in roi_seeds):
   last_redetect=at
   for candidate in face_seeds(gray):
    candidate_counter+=1;candidate['id']='candidate-'+str(candidate_counter);roi_seeds=([candidate]+roi_seeds)[:4]
  camera,p,q,residual=estimate_pair(gray,g,dt,exclude=[r['bbox']for r in roi_seeds])
  rois,lost=track_rois(gray,g,roi_seeds,dt,camera,t);lost_events.extend(lost)
  for roi in rois:
   history=roi_history.setdefault(roi['id'],[]);history.append((roi['apparent_rotation_degrees_per_second'],roi['apparent_scale_log_per_second']));del history[:-3]
   roi['apparent_rotation_degrees_per_second']=round(statistics.median(v[0]for v in history),3)if len(history)==3 and all(v[0]*history[0][0]>0 for v in history)else 0.
   roi['apparent_scale_log_per_second']=round(statistics.median(v[1]for v in history),5)if len(history)==3 and all(v[1]*history[0][1]>0 for v in history)else 0.
  # Without a trustworthy background transform we do not claim independent object motion.
  objects,next_id=regions(q,residual,g.shape,[r for r in previous if r['id'].startswith('region-')],next_id,t)if camera['reliable']else([],next_id)
  objects=rois+[r for r in objects if not any(o['bbox'][0]<=r['center'][0]<=o['bbox'][0]+o['bbox'][2]and o['bbox'][1]<=r['center'][1]<=o['bbox'][1]+o['bbox'][3]for o in rois)];objects=objects[:8];roi_seeds=(rois+[r for r in objects if r['id']not in {o['id']for o in rois}and r['feature_count']>=8])[:4]
  residual_speed=float(np.median(np.linalg.norm(residual,axis=1)))if residual is not None else 0.
  global_speed=math.hypot(camera.get('dx',0),camera.get('dy',0));global_activity=max(global_speed,abs(camera.get('scale_rate',0)),abs(camera.get('rotation_rate',0))/90);peak=max([max(r['speed'],abs(r.get('apparent_rotation_degrees_per_second',0))/90,abs(r.get('apparent_scale_log_per_second',0)))for r in objects]+[residual_speed,global_activity]);quiet=quiet+1 if peak<.018 and camera['reliable']else 0
  cdir=direction(camera.get('dx',0),camera.get('dy',0))if camera['reliable']else'unknown';state='moving'if peak>.018 else'stationary'if camera['reliable']else'unknown'
  previous_brightness=float(gray.mean());brightness=float(g.mean());small=cv2.resize(g,(160,max(2,round(g.shape[0]*160/g.shape[1]))));sharpness=float(cv2.Laplacian(small,cv2.CV_64F).var());visual_change=abs(brightness-previous_brightness)>12
  row={'visual':{'brightness_0_255':round(brightness,2),'contrast_std':round(float(g.std()),2),'laplacian_proxy':round(sharpness,2)},'visual_change':visual_change,'start':round(at,6),'end':round(t,6),'camera':camera,'camera_direction':cdir,'global_speed':round(global_speed,5),'global_activity':round(global_activity,5),'residual_speed':round(residual_speed,5),'regions':objects,'state':state}
  if samples and(row['state']!=samples[-1]['state']or cdir!=samples[-1]['camera_direction']or visual_change):
   keyframes.append(t);score=abs(peak-max(samples[-1]['global_activity'],samples[-1]['residual_speed']))+abs(brightness-previous_brightness)/255+.05*(row['state']!=samples[-1]['state'])
   if score>.04 and all(abs(t-old[1])>=.2 for old in key_candidates)and(len(key_candidates)<6 or score>min(old[0]for old in key_candidates)):
    key_candidates.append((score,t,current.copy()));key_candidates=sorted(key_candidates,key=lambda item:item[0],reverse=True)[:6]
  samples.append(row);times.append(t)
  for r in objects:tracks.setdefault(r['id'],[]).append(r)
  previous=objects+[old for old in previous if old['id']not in {r['id']for r in objects}and t-old['at']<=1.];previous=previous[:32];gray=g;frame=current;at=t
  if progress and len(samples)%12==0:progress(min(.99,(t-first)/max(.001,last-first)))
 final_visual=visual(frame);keyframes.append(last);keys=sorted(set(round(t,6)for t in keyframes));selected_keys=keys if len(keys)<=32 else[keys[round(i)]for i in np.linspace(0,len(keys)-1,32)]
 phases=[]
 for r in samples:
  object_direction=tuple(sorted(set(direction(*o['velocity'])for o in r['regions'][:3])));motion_basis=tuple(sorted(set(o.get('motion_basis','camera_compensated')for o in r['regions'])))
  object_rotation=tuple(sorted(set('clockwise'if o['apparent_rotation_degrees_per_second']>0 else'counterclockwise'for o in r['regions']if abs(o.get('apparent_rotation_degrees_per_second',0))>5)))
  object_scale=tuple(sorted(set('expanding'if o['apparent_scale_log_per_second']>0 else'shrinking'for o in r['regions']if abs(o.get('apparent_scale_log_per_second',0))>.06)))
  scale_direction=('expanding'if r['camera'].get('scale_rate',0)>.035 else'shrinking'if r['camera'].get('scale_rate',0)<-.035 else'roughly unchanged')if r['camera']['reliable']else'unknown'
  rotation_direction=('clockwise'if r['camera'].get('rotation_rate',0)>2 else'counterclockwise'if r['camera'].get('rotation_rate',0)<-2 else'no resolved rotation')if r['camera']['reliable']else'unknown'
  key=(r['state'],r['camera_direction'],object_direction,scale_direction,rotation_direction,motion_basis,object_rotation,object_scale)
  speed=max(r['global_speed'],max([o['speed']for o in r['regions']]+[0]))
  if phases and phases[-1]['_key']==key:
   p=phases[-1];p['end']=r['end'];p['_speeds'].append(speed);p['confidence']=min(p['confidence'],r['camera']['confidence']);p['region_ids']=sorted(set(p['region_ids'])|{o['id']for o in r['regions']})
  else:phases.append({'_key':key,'start':r['start'],'end':r['end'],'state':r['state'],'background_direction':r['camera_direction'],'region_directions':list(object_direction),'region_motion_basis':list(motion_basis),'region_apparent_rotation':list(object_rotation),'region_apparent_scale':list(object_scale),'apparent_scale':scale_direction,'apparent_rotation':rotation_direction,'region_ids':[o['id']for o in r['regions']],'_speeds':[speed],'confidence':r['camera']['confidence']})
 for i,p in enumerate(phases):
  speed=statistics.median(p.pop('_speeds'));p.pop('_key');p['speed_frame_fraction_per_second']=round(speed,5);old=phases[i-1]['speed_frame_fraction_per_second']if i else speed
  p['speed_change']='accelerating'if speed>max(.025,old*1.4)else'decelerating'if speed<old*.6 else'roughly steady';p['evidence']='2D measurements; action meaning unknown'
 good=[r['camera']for r in samples if r['camera']['reliable']];confidence=round(len(good)/max(1,len(samples))*.8,3)
 dx=statistics.median(c['dx']for c in good)if good else 0.;dy=statistics.median(c['dy']for c in good)if good else 0.;scale=statistics.median(c['scale_rate']for c in good)if good else 0.;rotation=statistics.median(c['rotation_rate']for c in good)if good else 0.
 reliable=len(good)>=2 and len(good)>=len(samples)*.5;kind='uncertain'if not reliable else'zoom'if abs(scale)>.035 else'pan'if math.hypot(dx,dy)>.025 else'rotation'if abs(rotation)>2 else'static'
 legacy={'kind':kind,'labels':['apparent 2D '+kind]if reliable else['không đo chắc'],'reliable':reliable,'translation_per_second':[round(dx,5),round(dy,5)],'scale_per_second':round(scale,5),'rotation_degrees_per_second':round(rotation,4),'jitter':round(float(np.std([c['dx']for c in good])),5)if good else 0.,'valid_pairs':len(good),'note':'Spatial LK/RANSAC; physical camera movement and optical zoom cannot be distinguished from 2D flow.'}
 previews=[]
 for _,timestamp,image in sorted([(float('inf'),first,first_frame),*key_candidates,(float('inf'),last,frame)],key=lambda item:item[1]):
  h,w=image.shape[:2];factor=min(1,256/max(w,h));thumbnail=cv2.resize(image,(max(2,round(w*factor)),max(2,round(h*factor))));ok,encoded=cv2.imencode('.jpg',thumbnail,[cv2.IMWRITE_JPEG_QUALITY,65])
  if ok and not any(abs(old['at']-timestamp)<.0001 for old in previews):previews.append({'at':round(timestamp,6),'width':thumbnail.shape[1],'height':thumbnail.shape[0],'image':'data:image/jpeg;base64,'+base64.b64encode(encoded).decode(),'source':'proxy preview only; never a replacement R1'})
 paths=[{'id':k,'classification':'tracked region; identity unknown','samples':v,'usable_for_prompt':bool(len(v)>=3 and v[-1]['at']-v[0]['at']>=.3 and statistics.median(r['confidence']for r in v)>=.55),'identity_confidence':0.}for k,v in tracks.items()if len(v)>=2]
 boxes=[o['bbox']for r in samples for o in r['regions']];occupancy=[b[2]*b[3]for b in boxes]
 def state(r):return {'at':first if r is None else r['end'],'visible_regions':[{'id':o['id'],'bbox':o['bbox'],'status':'unconfirmed candidate'}for o in initial_candidates]if r is None else[{'id':o['id'],'bbox':o['bbox']}for o in r['regions']],'pose':None,'action_phase':None,'evidence':'2D region observations only'}
 result={'version':VERSION,'engine':'OpenCV LK + spatial RANSAC + residual region tracking','source_interval':{'start':start,'end':end},'SHOT_COMPOSITION':{'shot_type':None,'detected_candidates':initial_candidates,'subject_identity':None,'visible_body_regions':None,'moving_region_occupancy_median':round(statistics.median(occupancy),4)if occupancy else None,'initial_region_boxes':samples[0]['regions']if samples else[],'final_region_boxes':samples[-1]['regions']if samples else[],'classification':'measured regions are not confirmed subjects'},'CAMERA_MOTION':{'model':'2D global similarity','physical_camera_action':None,'confidence':confidence,'samples':[{'start':r['start'],'end':r['end'],**r['camera']}for r in samples]},'HUMAN_POSE':{'state':'not_available_in_phase_1','landmarks':[]},'HAND_TRACKING':{'state':'not_available_in_phase_1','landmarks':[]},'OBJECT_MOTION':{'tracks':paths,'lost_events':lost_events,'identity':'unknown','camera_separation':'residual only when background fit is reliable'},'ACTION_TIMELINE':phases,'VISUAL_PROPERTIES':{'samples':[{'at':r['end'],**r['visual']}for r in samples],'initial':initial_visual,'final':final_visual,'brightness_change':round(final_visual['brightness']-initial_visual['brightness'],2),'focus_change':'unknown; sharpness also changes with texture and motion'},'INITIAL_STATE':state(None),'FINAL_STATE':state(samples[-1]if samples else None),'CONFIDENCE':{'global_motion':confidence,'semantic_action':0.,'anatomy':0.},'PROVENANCE':{'measured':['sample timestamps on CFR proxy','brightness','contrast','sharpness','normalized feature positions'],'inferred':['2D global motion model','residual region association','movement state and speed change'],'semantic_recognition':False,'thresholds_calibrated':False},'UNKNOWN_FIELDS':['shot_type','person_identity','visible_body_regions','human_pose','hand_joints','contact','object_identity','physical_camera_translation','optical_zoom','3d_rotation','semantic_action'],'sampling':{'mode':'adaptive 2/6/12 Hz','times':[round(t,6)for t in times],'keyframes':selected_keys,'keyframe_previews':previews,'proxy_only':True,'timestamp_precision_seconds':round(1/fps,6),'timestamp_basis':'CFR proxy frame indices; source VFR timing requires review'},'resources':{'wall_seconds':round(time.monotonic()-begin,4),'cpu_seconds':round(time.process_time()-cpu,4),'threads':2,'peak_process_rss_bytes':peak_memory_bytes(),'gpu_utilization':None,'gpu':'CPU only; OpenCL disabled; device telemetry not sampled'},'legacy_camera':legacy}

 result['fingerprint']=hashlib.sha256(json.dumps([result['CAMERA_MOTION'],result['OBJECT_MOTION'],result['ACTION_TIMELINE']],sort_keys=True,separators=(',',':')).encode()).hexdigest()
 return result

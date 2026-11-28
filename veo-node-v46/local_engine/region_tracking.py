"""Bounded ROI LK tracking. Existing Haar candidates or measured motion seed ROIs.
No identity recognition. Lost tracking is explicit; no guessed continuation.
"""
import math
import cv2,numpy as np


def face_seeds(gray):
 detector=cv2.CascadeClassifier(cv2.data.haarcascades+'haarcascade_frontalface_default.xml')
 if detector.empty():return []
 h,w=gray.shape;boxes=detector.detectMultiScale(cv2.equalizeHist(gray),scaleFactor=1.1,minNeighbors=5,minSize=(24,24))
 return [{'id':'candidate-'+str(i+1),'bbox':[x/w,y/h,bw/w,bh/h],'center':[(x+bw/2)/w,(y+bh/2)/h],'confidence':.5,'candidate':'existing Haar face candidate; identity unconfirmed'}for i,(x,y,bw,bh)in enumerate(boxes[:4])]


def track_rois(previous,current,seeds,dt,camera,at):
 h,w=previous.shape;found=[];lost=[]
 for seed in seeds[:4]:
  x,y,bw,bh=seed['bbox'];mask=np.zeros((h,w),np.uint8);x0=max(0,int(x*w));y0=max(0,int(y*h));x1=min(w,int((x+bw)*w));y1=min(h,int((y+bh)*h));mask[y0:y1,x0:x1]=255
  p=cv2.goodFeaturesToTrack(previous,maxCorners=64,qualityLevel=.015,minDistance=3,mask=mask)
  if p is None or len(p)<8:lost.append({'id':seed['id'],'at':at,'reason':'insufficient local features'});continue
  q,status,_=cv2.calcOpticalFlowPyrLK(previous,current,p,None)
  if q is not None and status is not None:
   ok=(status.ravel()==1)&np.isfinite(q).all(axis=(1,2));p=p[ok];q=q[ok]
  back,backstatus,_=cv2.calcOpticalFlowPyrLK(current,previous,q,None)if q is not None and len(q)>=8 else(None,None,None)
  if q is None or back is None:lost.append({'id':seed['id'],'at':at,'reason':'no stable optical flow'});continue
  valid=(backstatus.ravel()==1)&(np.linalg.norm((p-back).reshape(-1,2),axis=1)<1.5);p=p[valid].reshape(-1,2);q=q[valid].reshape(-1,2)
  if len(p)<8:lost.append({'id':seed['id'],'at':at,'reason':'forward/backward tracking failed'});continue
  matrix,inliers=cv2.estimateAffinePartial2D(p,q,method=cv2.RANSAC,ransacReprojThreshold=2,maxIters=1000,confidence=.99)
  if matrix is None or inliers is None or inliers.mean()<.6:lost.append({'id':seed['id'],'at':at,'reason':'local model inconsistent / possible occlusion'});continue
  scale=math.hypot(matrix[0,0],matrix[0,1]);angle=math.degrees(math.atan2(matrix[1,0],matrix[0,0]))
  if not .75<scale<1.33:lost.append({'id':seed['id'],'at':at,'reason':'unsupported abrupt region scale change'});continue
  center=np.array([(x+bw/2)*w,(y+bh/2)*h]);newcenter=matrix[:,:2]@center+matrix[:,2];nw=bw*scale;nh=bh*scale;nx=newcenter[0]/w-nw/2;ny=newcenter[1]/h-nh/2
  if nx+nw<0 or ny+nh<0 or nx>1 or ny>1:lost.append({'id':seed['id'],'at':at,'reason':'tracked region left frame'});continue
  nx=max(0,nx);ny=max(0,ny);nw=min(1-nx,nw);nh=min(1-ny,nh);velocity=(newcenter-center)/np.array([w,h])/dt;relative=bool(camera['reliable']and camera.get('transform'))
  if relative:
   global_matrix=np.asarray(camera['transform']);global_delta=global_matrix[:,:2]@center+global_matrix[:,2]-center;velocity-=global_delta/np.array([w,h])/dt
   scale/=max(1e-6,math.hypot(global_matrix[0,0],global_matrix[0,1]));angle-=math.degrees(math.atan2(global_matrix[1,0],global_matrix[0,0]))
  found.append({'id':seed['id'],'at':at,'bbox':[round(float(v),4)for v in [nx,ny,nw,nh]],'center':[round(float(newcenter[0]/w),4),round(float(newcenter[1]/h),4)],'velocity':[round(float(v),5)for v in velocity],'speed':round(float(np.linalg.norm(velocity)),5),'feature_count':len(p),'confidence':round(min(.85,float(inliers.mean())*len(p)/30),3),'identity':'unknown','candidate':seed.get('candidate','motion ROI; identity unknown'),'measurement':'ROI LK with forward/backward checks','motion_basis':'camera_compensated'if relative else'screen_space','apparent_scale_log_per_second':round(math.log(max(1e-6,scale))/dt,5),'apparent_rotation_degrees_per_second':round(angle/dt,3)})
 return found,lost

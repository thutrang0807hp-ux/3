"""Mathematical edge cases only; not substitutes for real recording quality tests."""
import json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'veo-node-v46'))
from local_engine.local_scene_analyzer import analyze_scene
from local_engine.region_tracking import track_rois
# Low texture must remain unknown, never confidently static or a named action.
blank=np.full((180,320,3),128,np.uint8);r=analyze_scene(lambda t:blank.copy(),0,2,24)
assert not r['legacy_camera']['reliable'] and r['CONFIDENCE']['semantic_action']==0
assert r['SHOT_COMPOSITION']['shot_type']is None and r['HUMAN_POSE']['landmarks']==[] and r['HAND_TRACKING']['landmarks']==[]
json.dumps(r,allow_nan=False)
# An extremely short interval keeps timestamps bounded and has no fabricated trajectory.
short=analyze_scene(lambda t:blank.copy(),0,.04,24);assert all(0<=t<=.04 for t in short['sampling']['times']);json.dumps(short,allow_nan=False)
# Textured static frames: adaptive sampling, deterministic cache key, first/final keyframe.
rng=np.random.default_rng(42);texture=rng.integers(0,256,(180,320,3),dtype=np.uint8);static=analyze_scene(lambda t:texture.copy(),0,3,24);again=analyze_scene(lambda t:texture.copy(),0,3,24)
assert static['legacy_camera']['kind']=='static' and static['fingerprint']==again['fingerprint']
assert len(static['sampling']['times'])<3*6 and static['sampling']['keyframes'][0]==static['sampling']['times'][0] and static['sampling']['keyframes'][-1]==static['sampling']['times'][-1]
assert all(x<y for x,y in zip(static['sampling']['times'],static['sampling']['times'][1:]))
# Complete local occlusion must expose loss, not guess a continuing hand/object path.
prev=cv2.cvtColor(texture,cv2.COLOR_BGR2GRAY);current=np.full(prev.shape,128,np.uint8);tracked,lost=track_rois(prev,current,[{'id':'test','bbox':[.2,.2,.5,.5]}],.1,{'reliable':False},.1)
assert not tracked and lost and lost[0]['id']=='test'
print('PASS blank/short scenes remain unknown; timestamps, deterministic cache, adaptive static sampling and complete occlusion loss. Synthetic unit checks only.')

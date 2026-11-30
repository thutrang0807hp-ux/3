"""Cancellation race tests with blocked source/job calls; no real Flow or credits."""
import importlib.util,threading,tempfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('lab',ROOT/'tools/motion-test-v22/server.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def wait_until(fn):
 deadline=time.monotonic()+5
 while not fn():
  if time.monotonic()>deadline:raise AssertionError('worker did not stop')
  time.sleep(.01)
for stage in ('source','job','running'):
 with tempfile.TemporaryDirectory()as d:
  lab=m.Lab(Path(d));entered=threading.Event();release=threading.Event();jobs=[];stops=[]
  selection={'available':True,'account_id':'account','token':'token'}
  class Bridge:
   def call(self,path,body=None,headers=None,binary=False):
    if path=='/local-api/flow/simple/status':return {'selection':selection,'active_request':None,'unresolved':[]}
    if path.endswith('/sources'):
     if stage=='source':entered.set();assert release.wait(5)
     return {'id':'src'}
    if path.endswith('/clips'):return {'id':'cut'}
    if '/clips/cut' in path:return b'cut'
    if path.endswith('/jobs'):
     jobs.append(body)
     if stage=='job':entered.set();assert release.wait(5)
     if stage=='running':entered.set()
     return {'state':'running'}
    if '/jobs/'in path:return {'state':'running'}
    raise AssertionError(path)
  lab.bridge=Bridge()
  def stop(row):
   stops.append(row['request_id'])
   # Simulate a not-yet-arrived submit: worker must stop again after POST returns.
   if stage=='job'and not release.is_set():raise ValueError('job not arrived')
   return {'state':'unknown','message':'Stopped in app; provider outcome unverified'}
  lab.control_stop=stop
  source=lab.upload(b'video','source.mp4','video/mp4');ref=lab.upload(b'img','ref.png','image/png')
  row=lab.create({'confirm':True,'source':source['id'],'start':0,'end':1,'references':[{'asset':ref['id'],'role':'product'}],'prompt':'one message','mode':'Motion1','model':'omni-1.2-flash','account':'account'})
  assert entered.wait(3);lab.stop(row['id']);release.set();wait_until(lambda:lab.active is None)
  saved=lab.get(row['id']);assert saved['cancel_requested']
  if stage=='source':assert saved['state']=='cancelled'and not jobs and not stops
  else:assert saved['state']=='unknown'and len(jobs)==1 and stops
  prior=len(stops);lab.stop(row['id']);assert len(stops)==prior
print('PASS cancellation before dispatch, during POST, and running; no later generation, unknown preserved, terminal stop idempotent')
# A stopped unknown run may have an orphaned active slot in companion. Explicit
# allow-new must reconcile only that same run; a different live run remains blocked.
with tempfile.TemporaryDirectory()as d:
 lab=m.Lab(Path(d));key='11111111-1111-4111-8111-111111111111';(lab.root/'runs'/key).mkdir()
 row={'id':key,'request_id':'flow-stopped','room_id':'motion-test-'+key,'created':time.time(),'mode':'Motion1','state':'unknown','cancel_requested':True}
 lab.save(row);remote={'active':'flow-stopped'};stops=[]
 class QueueBridge:
  def call(self,path,body=None):
   if path=='/local-api/flow/simple/status':return {'active_request':remote['active'],'selection':{'token':'token'},'unresolved':[]}
   if path.endswith('/allow-new'):return {'state':'unknown','saved_video_review':{'allow_new_generation':True}}
   raise AssertionError(path)
 lab.bridge=QueueBridge()
 def cleanup(row):stops.append(row['request_id']);remote['active']=None;return {'state':'unknown'}
 lab.control_stop=cleanup;ack={'confirm_new_request':True,'acknowledge_possible_prior_charge':True}
 lab.allow_new(key,ack);assert remote['active']is None and stops==['flow-stopped']
 remote['active']='flow-other';before=len(stops)
 try:lab.allow_new(key,ack)
 except ValueError:pass
 else:raise AssertionError('different active run bypassed')
 assert len(stops)==before
print('PASS explicit new-request reconciliation targets stopped run only; other active run blocked')

"""Scoped Agent motion-recreation adapter, using pinned GFlow upload/gates/download.
Loaded only for explicitly requested Agent jobs; original edit path stays available.
"""
import asyncio,os,time
from pathlib import Path

async def read_selected_agent_model(page,option_selector,*,timeout_s=8):
 """Read a visible selected option using checked state, allowing the pane to settle."""
 deadline=time.monotonic()+timeout_s
 while True:
  rows=await page.locator(option_selector).evaluate_all(r"""nodes=>nodes.filter(n=>n.getClientRects().length).map(n=>{
   const selected=n.classList.contains('radio-option-selected')||n.getAttribute('aria-checked')==='true'
    ||!!n.querySelector('input:checked, [role="radio"][aria-checked="true"]')
    ||[...n.querySelectorAll('mat-icon')].some(i=>i.textContent.trim()==='radio_button_checked');
   const label=n.querySelector('.radio-option-label');
   const copy=n.cloneNode(true);copy.querySelectorAll('mat-icon,input').forEach(i=>i.remove());
   const lines=(label?.innerText||copy.textContent||'').split('\n').map(t=>t.trim()).filter(Boolean);
   return {selected,text:lines[0]||''};
  })""")
  selected=[r['text']for r in rows if r['selected']and r['text']]
  if len(selected)==1:return selected[0]
  if time.monotonic()>=deadline:return ''
  await asyncio.sleep(.2)

async def apply_agent_framing(page,agent,composer,aspect):
 """Set only aspect/x1. Never read, select, or restore a model."""
 lig={'9:16':'crop_9_16','16:9':'crop_16_9'}.get(aspect)
 if lig is None:raise ValueError('Tỷ lệ Agent không hợp lệ')
 if await composer._is_unified(page):
  with agent._SaveWatch(page)as saves:
   try:
    await composer._open_defaults(page,'video')
    changed=await composer._set_aspect_and_count(page,lig,1)
    expected=1 if aspect=='9:16'else 0
    if await composer._checked_index(page,0,groups=agent.DEFAULTS_TOGGLE_GROUP)!=expected or await composer._checked_index(page,1,groups=agent.DEFAULTS_TOGGLE_GROUP)!=0:
     raise ValueError('Chưa xác nhận được tỷ lệ/x1 trên Flow; chưa gửi tạo.')
    await composer._leave_unified(page)
    await saves.settled('setting Agent aspect and x1 only',clicked=changed)
   except BaseException:
    try:await composer._leave_unified(page)
    except Exception:pass
    raise
 else:
  await composer._open_pane(page)
  try:
   base=agent._GROUP_BASE['video']
   await composer._check_radio(page,base,lig,'aspect')
   await composer._check_radio(page,base+1,0,'count')
   await composer._save(page)
  except BaseException:
   await composer._discard_pane(page);raise

async def run_agent_motion(page,request,*,project_id,save,poll_timeout_s,download,on_started,on_checkpoint=None):
 from gflow_cli.api.transports import migrated_video_edit as edit
 from gflow_cli.api.transports import agent_only_composer as agent
 from gflow_cli.api.transports.migrated_composer import MigratedComposer,VIDEO_MODEL_MENU_MATCHERS,ASPECT_LIGATURE
 from gflow_cli.api.transports._mc_common import AGENT_MODE_CHIP,AGENT_MODE_CHIP_ANY
 from gflow_cli.api.video import VideoResult,VideoStatus,VideoStarted
 from gflow_cli.errors import UiSelectorDriftError,nothing_submitted
 from gflow_cli._sceneforge_upload_wait import PROMPT_TEXT_JS,event,foreground
 import json
 observed={}
 analysis_file=os.environ.get('SCENEFORGE_MOTION_ANALYSIS_PROMPT_FILE')
 analysis_prompt=Path(analysis_file).read_text(encoding='utf8').strip()if analysis_file else ''
 analysis_reply=None;analysis_path=None
 class PromptRequest:
  def __init__(self,base,prompt):self.base=base;self.prompt=prompt
  def __getattr__(self,name):return getattr(self.base,name)


 async def capture(phase):
  root=os.environ.get('SCENEFORGE_MOTION_UPLOAD_DIAGNOSTICS')
  if not root:return
  try:
   folder=Path(root);await page.screenshot(path=str(folder/'agent-state.png'),timeout=5000)
   text=await page.locator('body').inner_text(timeout=2000)
   (folder/'agent-state.json').write_text(json.dumps({'phase':phase,'at':time.time(),'visible_text':text[-12000:],'attachment_observations':observed},ensure_ascii=False),encoding='utf8')
  except Exception:pass

 # Use the SDK's exact, separate source-video and reference-image selectors.
 # A nearest contenteditable wrapper is not necessarily the owner of the chip strip.
 chip_js=r"""nodes=>nodes.map(n=>{
  // Track the actual chip node across mode/settings transitions. Thumbnail URLs
  // are presentation data and can change while this very same attachment survives.
  const registry=window.__sfMotionChipNodes||(window.__sfMotionChipNodes={nodes:new WeakMap(),next:0});
  if(!registry.nodes.has(n))registry.nodes.set(n,++registry.next);
  const copy=n.cloneNode(true);copy.querySelectorAll('mat-icon').forEach(i=>i.remove());
  const canon=src=>{try{const u=new URL(src,location.href);return u.origin+u.pathname.replace(/=s[0-9]+[^/]*$/,'')}catch{return src}};
  return {node:registry.nodes.get(n),ids:[n,...n.querySelectorAll('[data-media-id]')].map(x=>x.getAttribute('data-media-id')).filter(Boolean),
   images:[...n.querySelectorAll('img')].map(i=>canon(i.getAttribute('src')||'')).filter(Boolean),
   text:(copy.textContent||'').replace(/\s+/g,' ').trim()};
 })"""
 async def classic_manifest():
  return {'source':await page.locator(edit.VIDEO_CHIP_SELECTOR).evaluate_all(chip_js),
          'references':await page.locator(edit.MAIN_MENTION_CHIP_SELECTOR).evaluate_all(chip_js)}
 async def agent_manifest(selector):
  field=page.locator(selector)
  root=await field.evaluate("e=>{const root=e.closest('flow-creative-agent-prompt-box')||e.closest('flow-prompt-box');if(!root)return false;document.querySelectorAll('[data-sf-motion-agent-root]').forEach(n=>n.removeAttribute('data-sf-motion-agent-root'));root.setAttribute('data-sf-motion-agent-root','active');return true;}")
  if not root:return {'source':[],'references':[]}
  owner=page.locator('[data-sf-motion-agent-root="active"]')
  return {'source':await owner.locator("button.chip-container:has(mat-icon:text-is('videocam'))").evaluate_all(chip_js),
          'references':await owner.locator('.mention-chip').evaluate_all(chip_js)}
 def enough(manifest):return len(manifest['source'])==1 and len(manifest['references'])==len(request.reference_images)
 async def wait_manifest(read,label):
  deadline=time.monotonic()+10
  while True:
   manifest=await read();observed[label]={'source':len(manifest['source']),'references':len(manifest['references']),'expected_references':len(request.reference_images),'manifest':manifest}
   if enough(manifest):return manifest
   if time.monotonic()>=deadline:return manifest
   await asyncio.sleep(.25)
 def same_chip(a,b):
  if a['ids']and b['ids']:return bool(set(a['ids'])&set(b['ids']))
  if a.get('node')is not None and a.get('node')==b.get('node'):return True
  return bool(set(a['images'])&set(b['images']))or bool(a['text']and a['text']==b['text'])
 def same_manifest(a,b):
  return all(len(a[k])==len(b[k])and all(same_chip(x,y)for x,y in zip(a[k],b[k]))for k in ('source','references'))

 async def editor_selector():
  editors=page.locator('flow-creative-agent-prompt-box div.ProseMirror:visible, flow-creative-agent-prompt-box [contenteditable="true"]:visible')
  # Union selectors return each node only once. Prefer panel editor the SDK uses.
  if not await editors.count():editors=page.locator('div.ProseMirror:visible')
  if not await editors.count():raise UiSelectorDriftError(detail='Agent không có ô prompt đang hiển thị; chưa gửi tạo.')
  field=editors.last
  await page.locator('[data-sf-motion-agent]').evaluate_all("nodes=>nodes.forEach(n=>n.removeAttribute('data-sf-motion-agent'))")
  await field.evaluate("e=>e.setAttribute('data-sf-motion-agent','active')")
  return '[data-sf-motion-agent="active"]'

 # This CLI owns one page/job. Restore SDK selectors on every exit.
 original_gate_selectors={key:getattr(agent,key)for key in ('LIVE_GATE','APPROVE_ROW','REJECT_ROW')}
 visible_row="div[role='radio'].option-row:not(.read-only):visible"
 # Hidden mirrors and outer wrappers must not count as another credit request.
 agent.LIVE_GATE=f"flow-permission-message:visible:has({visible_row}):not(:has(flow-permission-message {visible_row}))"
 agent.APPROVE_ROW=original_gate_selectors['APPROVE_ROW']+':visible'
 agent.REJECT_ROW=original_gate_selectors['REJECT_ROW']+':visible'

 # Inspect only visible provider messages/tiles, never arbitrary page text or prompts.
 # Baseline by DOM identity + text prevents an old failed tile from ending a new run.
 failure_js=r"""baseline=>{
  const nodes=[...document.querySelectorAll('flow-chat-bubble, flow-video-tile, [role="alert"]')];
  const text=n=>(n.innerText||'').replace(/\s+/g,' ').trim();
  if(baseline){window.__sfMotionFailureBaseline=new WeakMap(nodes.map(n=>[n,text(n)]));return [];}
  const before=window.__sfMotionFailureBaseline;
  return nodes.filter(n=>n.getClientRects().length&&(!before||before.get(n)!==text(n)))
   .map(n=>({kind:n.tagName.toLowerCase(),text:text(n)}))
   .filter(n=>/something went wrong[.!]?\s*please try again|(?:video|generation|render|task) (?:has )?failed|failed to (?:generate|create|render)(?: the| a)? video|(?:không thể (?:tạo|kết xuất) video|không tạo được video|tạo video thất bại)/i.test(n.text)
    ||n.kind==='flow-video-tile'&&/^failed(?:[.!]|$)/i.test(n.text));
 }"""
 class BoundAgent(agent.AgentOnlyComposer):
  async def _unified_model(self,p):
   value=await read_selected_agent_model(p,agent.MODEL_OPTION)
   if not value:
    observed['model_options']=await p.locator(agent.MODEL_OPTION).evaluate_all("nodes=>nodes.map(n=>({visible:!!n.getClientRects().length,text:n.innerText,html:n.outerHTML.slice(0,3000)}))")
    # Capture while the defaults pane is still open, before SDK leaves it on error.
    root=os.environ.get('SCENEFORGE_MOTION_UPLOAD_DIAGNOSTICS')
    if root:
     try:
      await p.screenshot(path=str(Path(root)/'model-settings.png'),timeout=5000)
      (Path(root)/'model-settings.json').write_text(json.dumps(observed['model_options'],ensure_ascii=False),encoding='utf8')
     except Exception:pass
   return value
  async def _gate_turn(self,p,run):
   errors=await p.evaluate(failure_js,False)
   if errors:
    observed['provider_failure']=errors
    await capture('provider_failure')
    raise agent.FlowAgentUiError(detail='Flow báo lỗi sau khi gửi: '+errors[0]['text'][:1500]+'. Đã dừng chờ; không tự tạo lại. Chi phí chưa xác minh.',retryable=False,remediation_hint='Kiểm tra lỗi và số dư trên Flow trước khi tạo lượt mới.')
   return await super()._gate_turn(p,run)
  async def _approve_gate(self,p,baseline_gates):
   gate=p.locator(agent.LIVE_GATE).nth(baseline_gates)
   title=await gate.locator(agent.GATE_TITLE).first.inner_text()
   credits=agent.gate_quoted_credits(title)
   observed['credit_gate']={'title':title,'credits':credits,'visible_live_gates':await p.locator(agent.LIVE_GATE).count()}
   await capture('credit_confirmation')
   if agent.gate_quotes_more(title,1)is not False or not isinstance(credits,int)or not 0<credits<=15:
    raise UiSelectorDriftError(detail=f'Chỉ tự duyệt đúng 1 video, tối đa 15 credit; đề nghị hiện tại: {title}. Chưa bấm Approve.')
   # The SDK clicks only Approve, then verifies it became read-only.
   # Its existing one-approval-per-run guard still blocks a genuine second request.
   await super()._approve_gate(p,baseline_gates)
  async def _submit(self,p,directive):
   # Upstream _submit Ctrl+A/Delete would remove our material chips. Preserve them.
   with nothing_submitted():
    selector=await editor_selector()
    manifest=await wait_manifest(lambda:agent_manifest(selector),'agent')if analysis_reply is None else await agent_manifest(selector)
    followup=analysis_reply is not None
    if followup:
     from urllib.parse import urlsplit
     replies=await p.locator(agent.LAST_REPLY).all_inner_texts()
     if urlsplit(p.url).path!=analysis_path or not any(' '.join(t.split())==' '.join(analysis_reply.split())for t in replies):
      raise UiSelectorDriftError(detail='Không còn phân tích motion trong cùng cuộc trò chuyện; chưa gửi tạo.')
    if not enough(manifest)and not(followup and not manifest['source']and not manifest['references']):
     raise UiSelectorDriftError(detail='Agent không giữ đủ clip nguồn và ảnh tham chiếu sau chuyển chế độ; chưa gửi, không chuyển sang chỉ prompt.')
    if (manifest['source']or manifest['references'])and not same_manifest(manifest,bound):
     # Flow may replace chip markup while switching modes. Let it settle before
     # treating a transient thumbnail/label mismatch as a changed attachment.
     deadline=time.monotonic()+10
     while not same_manifest(manifest,bound)and time.monotonic()<deadline:
      await asyncio.sleep(.25)
      manifest=await agent_manifest(selector)
     observed['agent_settled']=manifest
     if not enough(manifest)or not same_manifest(manifest,bound):
      raise UiSelectorDriftError(detail='Không xác minh được clip/ảnh sau chuyển Agent; chưa gửi tạo. Đã lưu đối chiếu nguyên liệu để kiểm tra.')
    held=await p.evaluate(PROMPT_TEXT_JS,[selector,'.mention-chip, button.chip-container'])
    field=p.locator(selector);await field.click()
    if not str(held or'').strip():
     await p.keyboard.press('ControlOrMeta+End');await p.keyboard.insert_text(directive)
    held=await p.evaluate(PROMPT_TEXT_JS,[selector,'.mention-chip, button.chip-container'])
    if ' '.join(str(held or'').split())!=' '.join(directive.split()):
     raise UiSelectorDriftError(detail='Prompt trong Agent không khớp prompt đã duyệt; chưa gửi tạo.')
    # One active draft and one send; never click the classic generation arrow.
    submit=p.locator('flow-creative-agent-prompt-box '+agent.SUBMIT+':visible').last
    if not await submit.count():submit=p.locator(agent.SUBMIT+':visible').last
    await submit.wait_for(state='visible',timeout=10000)
    deadline=time.monotonic()+30
    while not await submit.is_enabled():
     if time.monotonic()>=deadline:raise UiSelectorDriftError(detail='Nút gửi Agent vẫn bị khóa sau 30 giây; chưa gửi tạo.')
     await asyncio.sleep(.25)
    await capture('before_agent_send')
   if not analysis_prompt or analysis_reply is not None:event('motion.agent_sending')
   await p.evaluate(failure_js,True)
   await submit.click(timeout=5000)

 snapshot=None;composer=BoundAgent();phase='prepare'
 try:
  with nothing_submitted():
   await edit.validate_edit_inputs(request)
   if request.source_video is None:raise UiSelectorDriftError(detail='Agent motion cần clip nguồn cục bộ; chưa gửi.')
   event('migrated_video_edit.dispatch',project_id=project_id)
   # Reuse original toolbar upload, one-time consent handling, @ picker and model settings.
   # This prepares/validates the bound draft but never presses the disabled classic arrow.
   classic=MigratedComposer()
   async with edit.holding_early_submits(page,rpcs=edit._EDIT_HELD_RPCS,noun='motion ingredients'):
    await edit._prepare_local_edit(classic,page,PromptRequest(request,analysis_prompt)if analysis_prompt else request,project_id=project_id)
   bound=await wait_manifest(classic_manifest,'classic')
   if not enough(bound):
    raise UiSelectorDriftError(detail=f"Chưa gắn đủ nguyên liệu trong ô nhập: {len(bound['source'])} clip và {len(bound['references'])}/{len(request.reference_images)} ảnh; chưa gửi Agent.")
   # Backend snapshots this ordered file->role map before invoking the CLI.
   # Add the observed chip identity by the same index; never guess roles from pixels.
   try:
    mapping=json.loads((Path(os.environ['SCENEFORGE_MOTION_UPLOAD_DIAGNOSTICS'])/'reference-map.json').read_text())
    if len(mapping)==len(request.reference_images)and all(row['name']==path.name for row,path in zip(mapping,request.reference_images)):
     observed['reference_bindings']=[{'reference':'R'+str(i+1),'role':row['role'],'file':row['name'],'chip':bound['references'][i]}for i,row in enumerate(mapping)]
   except (OSError,ValueError,KeyError,TypeError):pass
   phase='enable_agent'
   if not await page.locator(AGENT_MODE_CHIP).count():
    toggle=page.locator(AGENT_MODE_CHIP_ANY).filter(visible=True).first
    if not await toggle.count():raise UiSelectorDriftError(detail='Không tìm thấy công tắc Agent của Flow; chưa gửi tạo.')
    await toggle.click(timeout=5000)
    await page.locator(AGENT_MODE_CHIP).first.wait_for(state='attached',timeout=10000)
   await foreground(page)
   event('motion.agent_ready')
   # User-selected Flow Agent defaults are authoritative. Do not open/read/write
   # the model pane or restore a snapshot: the SDK generation/gate path works
   # independently of apply_defaults. The one-video/15-credit cap remains.
   aspect=os.environ.get('SCENEFORGE_MOTION_AGENT_ASPECT')
   if aspect:
    phase='agent_framing'
    await apply_agent_framing(page,agent,composer,aspect)
    observed['agent_settings_policy']={'model':'unchanged','aspect':aspect,'count':1}
   else:observed['agent_settings_policy']='use_existing_flow_defaults'

  if analysis_prompt:
   from urllib.parse import urlsplit
   phase='motion_analysis'
   await composer._open_chat(page)
   gates=await composer._gate_baseline(page)
   baseline,_=await composer._video_baseline(page)
   old_replies=await page.locator(agent.LAST_REPLY).all_inner_texts()
   old_texts={' '.join(t.split())for t in old_replies}
   event('motion.analysis_sending')
   async with edit.holding_early_submits(page,rpcs=edit._EDIT_HELD_RPCS,noun='motion analysis, no generation'):
    await composer._submit(page,analysis_prompt)
    event('motion.analysis_wait')
    deadline=time.monotonic()+120;last=None;stable=0
    while True:
     if await page.locator(agent.LIVE_GATE).count()>gates:
      raise UiSelectorDriftError(detail='Agent đề nghị tạo ngay ở lượt phân tích; chưa phê duyệt và chưa gửi lượt tạo thứ hai.')
     state=await page.evaluate(agent._VIDEO_JS)
     if state['pending']or any(mid not in baseline for mid in agent._video_uuids(state)):
      raise UiSelectorDriftError(detail='Agent phát sinh video trong lượt chỉ phân tích; dừng theo dõi để kiểm tra, không gửi thêm.')
     replies=await page.locator(agent.LAST_REPLY).all_inner_texts()
     text=replies[-1].strip()if replies else ''
     clean=' '.join(text.split())
     busy=await page.locator(agent.IN_FLIGHT).filter(visible=True).count()
     if len(clean)>=30 and clean not in old_texts and clean!=' '.join(analysis_prompt.split())and not busy:
      stable=stable+1 if text==last else 1;last=text
      if stable>=3:
       analysis_reply=text;analysis_path=urlsplit(page.url).path;break
     else:stable=0;last=None
     if time.monotonic()>=deadline:raise UiSelectorDriftError(detail='Chưa nhận xong phân tích hành động sau 120 giây; chưa gửi yêu cầu tạo video.')
     await asyncio.sleep(.5)
   folder=Path(os.environ['SCENEFORGE_MOTION_UPLOAD_DIAGNOSTICS'])
   (folder/'motion-analysis.txt').write_text(analysis_reply,encoding='utf8')
   event('motion.analysis_ready')
  phase='agent_turn'
  def started(media_id):
   event('migrated.submit_observed',media_id=media_id,project_id=project_id,status=6)
   if on_started:return on_started(VideoStarted(media_id=media_id,project_id=project_id))
  (media,)=await composer.generate(page,request.prompt,kind='video',count=1,budget_s=poll_timeout_s,max_credits=request.max_credits,on_first_media=started,read_listing=lambda budget_s:agent.read_project_listing(page,project_id,budget_s=budget_s))
  phase='download'
  event('migrated.result',done=True)
  path=await agent.download_video(page,media.src,media.uuid,save)if download else None
  event('migrated.download')
  return VideoResult(status=VideoStatus(media_id=media.uuid,status='MEDIA_GENERATION_STATUS_SUCCESSFUL'),local_path=path,project_id=project_id,quoted_credits=getattr(composer,'quoted_credits',None))
 except BaseException:
  await capture(phase);raise
 finally:
  try:
   if snapshot is not None:await agent._restore_quietly(composer,page,snapshot)
  finally:
   for key,value in original_gate_selectors.items():setattr(agent,key,value)

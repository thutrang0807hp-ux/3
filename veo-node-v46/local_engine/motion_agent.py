"""Scoped Agent motion-recreation adapter, using pinned GFlow upload/gates/download.
Loaded only for explicitly requested Agent jobs; original edit path stays available.
"""
import asyncio,os,time
from pathlib import Path

async def run_agent_motion(page,request,*,project_id,save,poll_timeout_s,download,on_started,on_checkpoint=None):
 from gflow_cli.api.transports import migrated_video_edit as edit
 from gflow_cli.api.transports import agent_only_composer as agent
 from gflow_cli.api.transports.migrated_composer import MigratedComposer,VIDEO_MODEL_MENU_MATCHERS,ASPECT_LIGATURE
 from gflow_cli.api.transports._mc_common import AGENT_MODE_CHIP,AGENT_MODE_CHIP_ANY
 from gflow_cli.api.video import VideoResult,VideoStatus,VideoStarted
 from gflow_cli.errors import UiSelectorDriftError,nothing_submitted
 from gflow_cli._sceneforge_upload_wait import PROMPT_TEXT_JS,event,foreground
 import json

 async def capture(phase):
  root=os.environ.get('SCENEFORGE_MOTION_UPLOAD_DIAGNOSTICS')
  if not root:return
  try:
   folder=Path(root);await page.screenshot(path=str(folder/'agent-state.png'),timeout=5000)
   text=await page.locator('body').inner_text(timeout=2000)
   (folder/'agent-state.json').write_text(json.dumps({'phase':phase,'at':time.time(),'visible_text':text[-12000:]},ensure_ascii=False),encoding='utf8')
  except Exception:pass

 # Count outer attachment nodes, not nested chip markup twice. This invariant is
 # checked before AND after switching/opening Agent, so missing media never becomes T2V.
 manifest_js=r'''selector=>{
  const editor=document.querySelector(selector);
  const root=editor?.closest('flow-creative-agent-prompt-box, flow-prompt-box')||editor?.parentElement;
  if(!root)return null;
  const nodes=[...root.querySelectorAll('.mention-chip, button.chip-container')];
  const outer=nodes.filter(n=>!nodes.some(p=>p!==n&&p.contains(n)));
  return outer.map(n=>({text:(n.textContent||'').replace(/\s+/g,' ').trim(),images:[...n.querySelectorAll('img')].map(i=>i.getAttribute('src')||'')}));
 }'''

 async def editor_selector():
  editors=page.locator('flow-creative-agent-prompt-box div.ProseMirror:visible, flow-creative-agent-prompt-box [contenteditable="true"]:visible')
  # Union selectors return each node only once. Prefer panel editor the SDK uses.
  if not await editors.count():editors=page.locator('div.ProseMirror:visible')
  if not await editors.count():raise UiSelectorDriftError(detail='Agent không có ô prompt đang hiển thị; chưa gửi tạo.')
  field=editors.last
  await field.evaluate("e=>e.setAttribute('data-sf-motion-agent','active')")
  return '[data-sf-motion-agent="active"]'

 class BoundAgent(agent.AgentOnlyComposer):
  async def _submit(self,p,directive):
   # Upstream _submit Ctrl+A/Delete would remove our material chips. Preserve them.
   with nothing_submitted():
    selector=await editor_selector()
    manifest=await p.evaluate(manifest_js,selector)
    if not manifest or len(manifest)!=len(request.reference_images)+1:
     raise UiSelectorDriftError(detail='Agent không giữ đủ clip nguồn và ảnh tham chiếu sau chuyển chế độ; chưa gửi, không chuyển sang chỉ prompt.')
    if manifest!=bound:
     raise UiSelectorDriftError(detail='Nguyên liệu gắn vào Agent khác trước chuyển chế độ; chưa gửi tạo.')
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
   event('motion.agent_sending')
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
    await edit._prepare_local_edit(classic,page,request,project_id=project_id)
   bound=await page.evaluate(manifest_js,edit.MAIN_COMPOSER_SELECTOR)
   if not bound or len(bound)!=len(request.reference_images)+1:
    raise UiSelectorDriftError(detail='Chưa gắn đủ clip nguồn và ảnh theo đúng lượt; chưa gửi Agent.')
   phase='enable_agent'
   if not await page.locator(AGENT_MODE_CHIP).count():
    toggle=page.locator(AGENT_MODE_CHIP_ANY).filter(visible=True).first
    if not await toggle.count():raise UiSelectorDriftError(detail='Không tìm thấy công tắc Agent của Flow; chưa gửi tạo.')
    await toggle.click(timeout=5000)
    await page.locator(AGENT_MODE_CHIP).first.wait_for(state='attached',timeout=10000)
   await foreground(page)
   event('motion.agent_ready')
   matcher=VIDEO_MODEL_MENU_MATCHERS.get(request.model)
   if matcher is None:raise UiSelectorDriftError(detail='Agent chưa có matcher cho model đang chọn; chưa gửi tạo.')
   snapshot=await composer.apply_defaults(page,section='video',aspect_ligature=ASPECT_LIGATURE[request.aspect],count=1,model=matcher,confirm='always')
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
  if snapshot is not None:await agent._restore_quietly(composer,page,snapshot)

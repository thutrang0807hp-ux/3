"""Scoped Motion SDK overlay: wait or explicitly confirm narrowly recognized upload-rights dialogs.
Copied into the private SDK runtime as gflow_cli._sceneforge_upload_wait.
"""
import asyncio,json,os,re,sys,time
from pathlib import Path

def event(name,**fields):
 print(json.dumps({'level':'info','event':name,**fields}),file=sys.stderr,flush=True)

async def foreground(page):
 if os.environ.get('GFLOW_CLI_BROWSER_VISIBILITY')=='headless':return
 try:
  session=await page.context.new_cdp_session(page)
  try:
   window=await session.send('Browser.getWindowForTarget')
   await session.send('Browser.setWindowBounds',{'windowId':window['windowId'],'bounds':{'windowState':'normal'}})
  finally:await session.detach()
 except Exception:pass
 try:await page.bring_to_front()
 except Exception:pass

async def snapshot(page):
 root=os.environ.get('SCENEFORGE_MOTION_UPLOAD_DIAGNOSTICS')
 if not root:return
 try:
  folder=Path(root);folder.mkdir(parents=True,exist_ok=True)
  await page.screenshot(path=str(folder/'upload-dialog.png'),timeout=5000)
  dialogs=await page.locator("[role='dialog']:visible").all_inner_texts()
  (folder/'upload-dialog.json').write_text(json.dumps({'at':time.time(),'dialogs':[s[:4000]for s in dialogs[:4]]},ensure_ascii=False),encoding='utf8')
 except Exception:pass

UPLOAD_TITLE=re.compile(r'^Rights to use this (?:video|image)$',re.I)
async def upload_rights_dialog(page):
 # The observed Flow modal may be nested in another dialog or lack role=dialog.
 titles=page.get_by_text(UPLOAD_TITLE).filter(visible=True)
 if await titles.count()==1:
  container=titles.first.locator('xpath=ancestor::*[.//button][1]')
  if await container.count()==1:return container
 dialogs=page.locator("[role='dialog']:visible")
 return dialogs.first if await dialogs.count()==1 else None

async def confirm_known_upload_terms(page):
 if os.environ.get('SCENEFORGE_MOTION_CONFIRM_UPLOAD_TERMS')!='1':return False
 dialog=await upload_rights_dialog(page)
 if dialog is None:return False
 text=(await dialog.inner_text()).lower()
 rights=any(t in text for t in ('rights to use','have the rights','own the rights','necessary rights','quyền sử dụng','có quyền','permission to upload'))
 upload=any(t in text for t in ('upload','video','image','tải lên','hình ảnh'))
 if not rights or not upload:return False
 # Exact observed persistent consent wins over the adjacent one-time I agree.
 persistent=dialog.get_by_role('button',name=re.compile(r'^I agree,?\s*do not show again$',re.I))
 if await persistent.count()==1:buttons=persistent
 else:buttons=dialog.get_by_role('button',name=re.compile(r'^(?:I agree|I confirm|Agree|Accept|Confirm|Tôi đồng ý|Đồng ý|Xác nhận)$',re.I))
 if await buttons.count()!=1 or not await buttons.first.is_enabled():return False
 await buttons.first.click(timeout=3000)
 event('motion.upload_terms_confirmed');return True

async def wait_for_upload(page,reply,timeout_s,dialogs_before,sent,noun,*,human_timeout_s=180,poll_s=.5):
 loop=asyncio.get_running_loop();deadline=loop.time()+timeout_s;human_deadline=None;notified=False
 while True:
  if reply.done():return reply.result()
  now=loop.time()
  if now>=deadline:raise TimeoutError()
  try:return await asyncio.wait_for(asyncio.shield(reply),timeout=min(poll_s,deadline-now))
  except TimeoutError:pass
  try:opened=await page.locator("[role='dialog']").count()>dialogs_before or await page.get_by_text(UPLOAD_TITLE).filter(visible=True).count()==1
  except Exception:opened=False
  if opened and not sent():
   if not notified:
    notified=True;human_deadline=loop.time()+human_timeout_s;deadline=max(deadline,human_deadline)
    await foreground(page);await snapshot(page)
    try:confirmed=await confirm_known_upload_terms(page)
    except Exception:confirmed=False
    if confirmed:
     deadline=max(deadline,loop.time()+timeout_s);continue
    event('motion.upload_dialog_wait',noun=noun,wait_seconds=human_timeout_s)
   if loop.time()>=human_deadline:
    event('motion.upload_dialog_timeout',noun=noun);raise TimeoutError()
  elif notified:
   # Same chooser, same response listener, no repeat upload or submit.
   event('motion.upload_dialog_closed',noun=noun)
   notified=False;deadline=max(deadline,loop.time()+timeout_s)

# Flow renders pasted newlines as <br> / block nodes. textContent joins their
# words and makes the SDK falsely reject an otherwise exact multiline prompt.
PROMPT_TEXT_JS = r"""([sel, chips]) => {
 const box=document.querySelector(sel);
 if(!box)return null;
 const copy=box.cloneNode(true);
 copy.querySelectorAll(chips).forEach(n=>n.remove());
 const blocks=new Set(['DIV','P','LI','UL','OL','SECTION','H1','H2','H3','PRE','BLOCKQUOTE']);
 function text(node){
  if(node.nodeType===Node.TEXT_NODE)return node.nodeValue;
  if(node.nodeType!==Node.ELEMENT_NODE)return '';
  if(node.tagName==='BR')return '\n';
  const value=Array.from(node.childNodes,text).join('');
  return blocks.has(node.tagName)?'\n'+value+'\n':value;
 }
 return Array.from(copy.childNodes,text).join('');
}"""

async def submit_diagnostics(page,submit):
 notes=[]
 try:
  for text in await page.locator('[role="alert"]:visible, mat-error:visible, .mat-mdc-form-field-error:visible, [aria-invalid="true"]:visible').all_inner_texts():
   text=' '.join(text.split())
   if text and text not in notes:notes.append(text[:500])
 except Exception:pass
 root=os.environ.get('SCENEFORGE_MOTION_UPLOAD_DIAGNOSTICS')
 if root:
  try:
   folder=Path(root);folder.mkdir(parents=True,exist_ok=True)
   await page.screenshot(path=str(folder/'submit-disabled.png'),timeout=5000)
   (folder/'submit-disabled.json').write_text(json.dumps({'at':time.time(),'visible_validation':notes[:6],'disabled':await submit.get_attribute('disabled'),'aria_disabled':await submit.get_attribute('aria-disabled')},ensure_ascii=False),encoding='utf8')
  except Exception:pass
 return ' | '.join(notes[:3])or'Flow không hiển thị lý do xác thực đọc được; đã lưu ảnh trạng thái nút, chưa bấm tạo.'

SUBMIT_WAIT_METHOD = '''    async def _await_submit_enabled(self, page, submit, *, disabled, missing=None):
        from gflow_cli._sceneforge_upload_wait import event, submit_diagnostics
        with nothing_submitted():
            if missing is not None and not await submit.count():
                await _raise_if_out_of_credits(page)
                raise UiSelectorDriftError(detail=missing)
            enable_deadline = time.monotonic() + SUBMIT_ENABLE_BUDGET_S
            notify_at = time.monotonic() + 5
            notified = False
            while not await submit.is_enabled():
                if not notified and time.monotonic() >= notify_at:
                    notified = True
                    event('motion.submit_wait')
                if time.monotonic() >= enable_deadline:
                    await _raise_if_out_of_credits(page)
                    reason = await submit_diagnostics(page, submit)
                    raise UiSelectorDriftError(detail=disabled + ' ' + reason)
                await asyncio.sleep(SUBMIT_ENABLE_POLL_S)

'''

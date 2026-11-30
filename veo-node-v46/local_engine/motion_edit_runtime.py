"""Isolated GFlow video-edit runtime with a scoped human upload-dialog wait overlay."""
import hashlib,json,os,shutil,tempfile,threading,zipfile
from pathlib import Path,PurePosixPath
_LOCK=threading.Lock()
def runtime(data):
 from .flow_gflow_runtime import ensure_runtime
 vendor=Path(__file__).resolve().parents[1]/'vendor'
 metadata=json.loads((vendor/'motion-edit/source.json').read_text())
 wheel=vendor/'motion-edit'/metadata['wheel']
 if hashlib.sha256(wheel.read_bytes()).hexdigest()!=metadata['sha256']:raise RuntimeError('Runtime Motion Studio sai checksum; chưa gửi Flow.')
 helper=Path(__file__).with_name('motion_upload_wait.py').read_bytes()
 agent_helper=Path(__file__).with_name('motion_agent.py').read_bytes()
 metadata={**metadata,'upload_wait_patch':hashlib.sha256(helper+agent_helper).hexdigest()}
 base=ensure_runtime(data,archive=vendor/'gflow-original.zip').parent
 target=Path(data)/'flow-edit-engine'/(metadata['sha256'][:16]+'-upload-'+metadata['upload_wait_patch'][:10])
 with _LOCK:
  stamp=target/'motion-runtime.json'
  if stamp.is_file() and json.loads(stamp.read_text())==metadata and (target/'python.exe').is_file():return target
  target.parent.mkdir(parents=True,exist_ok=True)
  with tempfile.TemporaryDirectory(prefix='motion-runtime-',dir=target.parent)as folder:
   stage=Path(folder)/'runtime'
   shutil.copytree(base,stage,ignore=shutil.ignore_patterns('gflow_cli','gflow_cli-*.dist-info','__pycache__'))
   site=stage/'Lib/site-packages'
   # The pinned portable runtime ships Playwright 1.61 and MCP 2, also required by 0.108.
   if not list(site.glob('playwright-1.61.*.dist-info')) or not list(site.glob('mcp-2.*.dist-info')):raise RuntimeError('Runtime gốc không khớp phụ thuộc video-edit; chưa gửi Flow.')
   with zipfile.ZipFile(wheel)as bundle:
    for item in bundle.infolist():
     name=PurePosixPath(item.filename)
     if name.is_absolute()or '..'in name.parts or '\\'in item.filename or not name.parts or name.parts[0]not in ('gflow_cli','gflow_cli-0.108.0.dist-info'):raise RuntimeError('Gói video-edit có đường dẫn không hợp lệ.')
     path=site.joinpath(*name.parts)
     if item.is_dir():path.mkdir(parents=True,exist_ok=True)
     else:path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(bundle.read(item))
   common=site/'gflow_cli/api/transports/_mc_common.py'
   code=common.read_text(encoding='utf8')
   old='answer = await asyncio.wait_for(reply, timeout=timeout_s)'
   if code.count(old)!=1:raise RuntimeError('SDK upload không khớp bản đã kiểm tra; chưa gửi Flow.')
   code=code.replace(old,'from gflow_cli._sceneforge_upload_wait import wait_for_upload\n            answer = await wait_for_upload(page, reply, timeout_s, dialogs_before, lambda: sent, noun)')
   if code.count('SUBMIT_ENABLE_BUDGET_S = 5.0')!=1:raise RuntimeError('SDK submit budget không khớp; chưa gửi Flow.')
   code=code.replace('SUBMIT_ENABLE_BUDGET_S = 5.0','SUBMIT_ENABLE_BUDGET_S = 120.0')
   common.write_text(code,encoding='utf8');(site/'gflow_cli/_sceneforge_upload_wait.py').write_bytes(helper)
   from .motion_upload_wait import PROMPT_TEXT_JS
   edit=site/'gflow_cli/api/transports/migrated_video_edit.py'
   code=edit.read_text(encoding='utf8')
   start=code.index('_PROMPT_TEXT_JS = r"""');end=code.index('\n_CHIP_SELECTORS',start)
   code=code[:start]+'_PROMPT_TEXT_JS = '+repr(PROMPT_TEXT_JS)+'\n'+code[end:]
   hook='    await validate_edit_inputs(request)'
   pos=code.index(hook,code.index('async def run_video_edit('))
   code=code[:pos]+'''    import os
    if os.environ.get('SCENEFORGE_MOTION_AGENT') == '1':
        from gflow_cli._sceneforge_motion_agent import run_agent_motion
        return await run_agent_motion(page, request, project_id=project_id, save=save, poll_timeout_s=poll_timeout_s, download=download, on_started=on_started, on_checkpoint=on_checkpoint)
'''+code[pos:]
   edit.write_text(code,encoding='utf8');(site/'gflow_cli/_sceneforge_motion_agent.py').write_bytes(agent_helper)
   from .motion_upload_wait import SUBMIT_WAIT_METHOD
   submit=site/'gflow_cli/api/transports/_mc_submit_observe.py'
   code=submit.read_text(encoding='utf8');start=code.index('    async def _await_submit_enabled(');end=code.index('    async def _pre_submit_gate(',start)
   submit.write_text(code[:start]+SUBMIT_WAIT_METHOD+code[end:],encoding='utf8')
   (stage/'motion-runtime.json').write_text(json.dumps(metadata))
   if target.exists():raise RuntimeError('Runtime Motion Studio chưa hoàn tất; giữ nguyên để kiểm tra.')
   os.replace(stage,target)
 return target

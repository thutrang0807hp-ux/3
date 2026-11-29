"""Isolated original GFlow video-edit runtime; never upgrades the sample-video SDK."""
import hashlib,json,os,shutil,tempfile,threading,zipfile
from pathlib import Path,PurePosixPath
_LOCK=threading.Lock()
def runtime(data):
 from .flow_gflow_runtime import ensure_runtime
 vendor=Path(__file__).resolve().parents[1]/'vendor'
 metadata=json.loads((vendor/'motion-edit/source.json').read_text())
 wheel=vendor/'motion-edit'/metadata['wheel']
 if hashlib.sha256(wheel.read_bytes()).hexdigest()!=metadata['sha256']:raise RuntimeError('Runtime Motion Studio sai checksum; chưa gửi Flow.')
 base=ensure_runtime(data,archive=vendor/'gflow-original.zip').parent
 target=Path(data)/'flow-edit-engine'/metadata['sha256'][:16]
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
   (stage/'motion-runtime.json').write_text(json.dumps(metadata))
   if target.exists():raise RuntimeError('Runtime Motion Studio chưa hoàn tất; giữ nguyên để kiểm tra.')
   os.replace(stage,target)
 return target

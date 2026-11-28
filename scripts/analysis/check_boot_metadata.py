"""Actual SQLite boot metadata must not enumerate assets or backup directories."""
import asyncio,importlib,sys,tempfile,time,zipfile,json
from pathlib import Path
from unittest.mock import patch
import httpx
from fastapi import FastAPI
ROOT=Path(__file__).resolve().parents[2]
async def main():
 with tempfile.TemporaryDirectory()as td:
  root=Path(td);pkg=root/'boot_runtime';pkg.mkdir();(pkg/'__init__.py').write_text('')
  with zipfile.ZipFile(ROOT/'downloads/v46-flow-cli-direct/SceneForge-v46.50-Full-Source.zip')as z:
   for name in ('library.py','library_lock.py','schema.py','storage_jobs.py','instance.py'):(pkg/name).write_bytes(z.read('SceneForge-v46.50/local_engine/'+name))
  for name in ('storage_lifecycle.py','library_api.py'):(pkg/name).write_bytes((ROOT/'veo-node-v46/local_engine'/name).read_bytes())
  sys.path.insert(0,td);mod=importlib.import_module('boot_runtime.library_api');app=FastAPI();data=root/'data';data.mkdir();lib=mod.install_library(app,data)
  rows=[{'db':'sceneforge-app-shell','store':'rooms','key':'saved','value':{'id':'saved','name':'unchanged'}}];snap=lib.commit(rows,0)
  with lib.db()as db:before=db.execute('SELECT db,store,key,data FROM record').fetchall()
  async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://test')as client:
   # Fail hard if startup accidentally uses the costly full status routine.
   with patch.object(lib,'status',side_effect=AssertionError('media scan at startup')),patch.object(lib,'read_asset_path',side_effect=AssertionError('media path stat at startup')),patch.object(lib,'backups',side_effect=AssertionError('backup scan at startup')):
    at=time.perf_counter();r=await client.get('/local-api/library/status?startup=1');elapsed=time.perf_counter()-at
    assert r.status_code==200,r.text;assert r.json()['revision']==snap['revision']and r.json()['startup_metadata_only']
   full=await client.get('/local-api/library/status');assert full.status_code==200 and 'assetBytes'in full.json()and 'missingAssets'in full.json()
   saved=(await client.get('/local-api/library/snapshot')).json();assert saved['records']==rows
  with lib.db()as db:assert db.execute('SELECT db,store,key,data FROM record').fetchall()==before
  report={'boot_metadata_seconds':round(elapsed,4),'startup_media_and_backup_scan_calls':0,'normal_status_preserved':True,'sqlite_records_unchanged':True,'windows_tested':False}
  out=ROOT/'diagnostics/startup-v200';out.mkdir(exist_ok=True);(out/'metadata-test.json').write_text(json.dumps(report,indent=2));print('PASS',report)
asyncio.run(main())

"""Build an independent lab EXE using the existing generic ZIP/PowerShell launcher.
Its payload runs start.ps1, NOT the SceneForge updater. No app destination/migration.
"""
import hashlib,io,json,struct,sys,zipfile
from pathlib import Path
import dnfile
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
OUT=ROOT/'downloads/motion-test-v2415';NAME='SceneForge-Motion-Test-V2.4.15-Single-Message.exe'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 entries={n:(HERE/n).read_bytes()for n in ['server.py','app.js','index.html','template-v22.txt','README.md','START-MOTION-TEST.cmd']}
 script=b'\xef\xbb\xbf'+(HERE/'start.ps1').read_bytes();entries['start.ps1']=script;entries['apply_update.ps1']=script
 assert b'Copy-Item'not in script and b'provision.py'not in script and b'apply_update'not in script
 manifest={'name':'Motion Studio Test V2.4.15 Single Message','standalone':True,'requires_running_sceneforge':True,'uses_existing_python_read_only':True,'modifies_main_app_files':False,'live_flow_tested':False,'windows_launcher_tested':False,'files':[{'path':n,'sha256':sha(b),'bytes':len(b)}for n,b in entries.items()]}
 entries['package.json']=json.dumps(manifest,ensure_ascii=False,indent=2).encode()
 buffer=io.BytesIO()
 with zipfile.ZipFile(buffer,'w',zipfile.ZIP_DEFLATED)as z:
  for n,b in entries.items():z.writestr(zipfile.ZipInfo(n,(2026,11,30,0,0,0)),b,compress_type=zipfile.ZIP_DEFLATED)
 payload=buffer.getvalue();template=ROOT/'downloads/v46/SceneForge-Update-20261101-v46.exe';original=template.read_bytes()
 assert sha(original)==json.loads(template.with_name('patch-build.json').read_text())['sha256']
 pe=dnfile.dnPE(data=original);resources=list(pe.net.mdtables.ManifestResource)
 assert len(resources)==1 and str(resources[0].Name)=='SceneForgePatch.zip'and not pe.OPTIONAL_HEADER.DATA_DIRECTORY[4].Size
 offset=pe.get_offset_from_rva(pe.net.struct.ResourcesRva)+resources[0].Offset;capacity=struct.unpack_from('<I',original,offset)[0];assert len(payload)<=capacity
 data=bytearray(original);data[offset:offset+4+capacity]=struct.pack('<I',len(payload))+payload+bytes(capacity-len(payload))
 assert data[:offset]==original[:offset]and data[offset+4+capacity:]==original[offset+4+capacity:]
 verified=dnfile.dnPE(data=bytes(data));assert next(r.data for r in verified.net.resources if str(r.name)=='SceneForgePatch.zip')==payload
 with zipfile.ZipFile(io.BytesIO(payload))as z:
  assert z.testzip()is None
  for item in manifest['files']:assert sha(z.read(item['path']))==item['sha256']
 OUT.mkdir(exist_ok=True)
 for name,b in [(NAME,bytes(data)),('SceneForge-Motion-Test-V2.4.15-Single-Message.zip',payload)]:
  p=OUT/name
  if p.exists():assert p.read_bytes()==b,'Do not overwrite a published build'
  p.write_bytes(b);p.with_suffix(p.suffix+'.sha256').write_text(sha(b)+'  '+name+'\n')
 (OUT/'build.json').write_text(json.dumps({**manifest,'exe_sha256':sha(data),'zip_sha256':sha(payload),'launcher_code_unchanged':True},indent=2)+'\n')
 print(json.dumps({'exe':NAME,'sha256':sha(data),'zip_sha256':sha(payload),'files':len(entries),'main_app_modified':False}))
if __name__=='__main__':main()

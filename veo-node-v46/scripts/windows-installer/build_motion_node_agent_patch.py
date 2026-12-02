"""Preserve shipped .229 payload; integrate proven Agent pipeline into Motion node.
The .206 release did not commit its source changes. Never rebuild it from stale files.
Requires dnfile, build-time only. Does not run either Windows executable.
"""
import hashlib,io,json,struct,zipfile
from pathlib import Path
import dnfile
ROOT=Path(__file__).resolve().parents[3]
VERSION='2026.12.02.46230'
NAME='SceneForge-Update-20261202-v46.230-Motion-Node-Agent.exe'
def sha(data):return hashlib.sha256(data).hexdigest()
def align(value,boundary):return (value+boundary-1)//boundary*boundary

def main():
 baseline=ROOT/'downloads/v46.229/SceneForge-Update-20261202-v46.229-Motion-Credit-15.exe'
 base=baseline.read_bytes();assert sha(base)==baseline.with_suffix('.exe.sha256').read_text().split()[0]
 basepe=dnfile.dnPE(data=base)
 archive=zipfile.ZipFile(io.BytesIO(next(r.data for r in basepe.net.resources if r.name=='SceneForgePatch.zip')))
 manifest=json.loads(archive.read('patch-manifest.json'));assert manifest['version']=='2026.12.02.46229'
 entries={item.filename:archive.read(item) for item in archive.infolist()}
 for item in manifest['files']:
  data=entries['files/'+item['path']];assert len(data)==item['bytes'] and sha(data)==item['sha256']
 workflow_key='app/dist/web-demo/workflow.html'
 old_workflow=archive.read('files/'+workflow_key).decode('utf8')
 marker='<script id="motion-studio-v129">';start=old_workflow.index(marker)+len(marker);end=old_workflow.index('</script>',start)
 expected=old_workflow[:start]+(ROOT/'scripts/ui/motion_studio.js').read_text()+old_workflow[end:]
 assert expected==(ROOT/'workflow.html').read_text(),'Only the existing Motion module may change in workflow'
 overlays={'app/local_engine/motion_flow.py':ROOT/'veo-node-v46/local_engine/motion_flow.py',workflow_key:ROOT/'workflow.html'}
 manifest['version']=VERSION;indexed={item['path']:item for item in manifest['files']}
 for target,path in overlays.items():
  raw=path.read_bytes();entries['files/'+target]=raw;indexed[target]={'path':target,'bytes':len(raw),'sha256':sha(raw)}
 manifest['files']=list(indexed.values())
 for item in manifest['files']:
  if item['path']not in overlays:assert entries['files/'+item['path']]==archive.read('files/'+item['path'])
 entries['patch-manifest.json']=json.dumps(manifest,ensure_ascii=False,indent=2).encode()
 installer=archive.read('apply_update.ps1').decode('utf-8-sig')
 installer=installer.replace('.229','.230')
 start=installer.index('$label.Text=');end=installer.index(';$label.SetBounds',start)
 installer=installer[:start]+'$label.Text="Cập nhật .230: tích hợp luồng Agent đã kiểm thử vào node Video Motion.`r`nPrompt English, khung hình, chạy nền, tối đa 15 credit và Dừng/Hủy."'+installer[end:]
 entries['apply_update.ps1']=b'\xef\xbb\xbf'+installer.encode()
 buffer=io.BytesIO()
 with zipfile.ZipFile(buffer,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as out:
  for name,data in entries.items():out.writestr(zipfile.ZipInfo(name,(2026,11,30,0,0,0)),data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
 payload=buffer.getvalue()
 template=ROOT/'downloads/v46/SceneForge-Update-20261101-v46.exe';original=template.read_bytes()
 assert sha(original)==json.loads(template.with_name('patch-build.json').read_text())['sha256']
 pe=dnfile.dnPE(data=original);last=pe.sections[-1]
 assert last.PointerToRawData+last.SizeOfRawData==len(original)
 assert not pe.OPTIONAL_HEADER.DATA_DIRECTORY[4].Size
 assert len(list(pe.net.mdtables.ManifestResource))==1
 offset=align(len(original),pe.OPTIONAL_HEADER.FileAlignment);rva=last.VirtualAddress+offset-last.PointerToRawData
 blob=struct.pack('<I',len(payload))+payload;data=bytearray(original)+bytes(offset-len(original))+blob
 data.extend(bytes(align(len(data),pe.OPTIONAL_HEADER.FileAlignment)-len(data)));changes=[]
 def put(owner,field,value):
  pos=owner.get_field_absolute_offset(field);changes.append((pos,4));struct.pack_into('<I',data,pos,value)
 raw=len(data)-last.PointerToRawData;virtual=offset+len(blob)-last.PointerToRawData
 put(last,'SizeOfRawData',raw);put(last,'Misc_VirtualSize',virtual);put(last,'Characteristics',(last.Characteristics|0x40000040)&~0x02000000)
 put(pe.OPTIONAL_HEADER,'SizeOfImage',align(last.VirtualAddress+virtual,pe.OPTIONAL_HEADER.SectionAlignment))
 put(pe.OPTIONAL_HEADER,'SizeOfInitializedData',pe.OPTIONAL_HEADER.SizeOfInitializedData+raw-last.SizeOfRawData)
 put(pe.net.struct,'ResourcesRva',rva);put(pe.net.struct,'ResourcesSize',len(blob))
 comparison=bytearray(data[:len(original)])
 for pos,size in changes:comparison[pos:pos+size]=original[pos:pos+size]
 assert bytes(comparison)==original
 verified=dnfile.dnPE(data=bytes(data));embedded=next(r.data for r in verified.net.resources if r.name=='SceneForgePatch.zip');assert embedded==payload
 with zipfile.ZipFile(io.BytesIO(embedded))as check:
  assert check.testzip() is None
  for item in manifest['files']:assert sha(check.read('files/'+item['path']))==item['sha256']
 output=ROOT/'downloads/v46.230';output.mkdir(exist_ok=True);exe=output/NAME
 report={'version':VERSION,'file':NAME,'bytes':len(data),'sha256':sha(data),'baseline_version':'2026.12.02.46229','baseline_sha256':sha(base),'changed_files':list(overlays), 'other_baseline_files_preserved':True,'embedded_files_verified':True,'launcher_code_unchanged':True,'minimum_patch':manifest['minimum_patch'],'files':manifest['files'],'lazy_reference_preview':True,'direct_scene_references':True,'frame_approval_required':False,'legacy_kit_not_used':True,'agent_motion_supported':True,'live_flow_edit_tested':False,'same_sample_outer_node_controls':True,'five_compact_columns':True,'explicit_bulk_approval':True,'sequential_missing_clip_queue':True,'cancel_future_sends':True,'same_sample_inspector_css_and_controls':True,'full_default_prompt_on_open':True,'manual_edited_prompt_exact':True,'automatic_edit_backend_preserved':True,'windows_installer_tested':False}
 if exe.exists():assert exe.read_bytes()==bytes(data),'Do not overwrite a published release with different bytes'
 exe.write_bytes(data);exe.with_suffix('.exe.sha256').write_text(report['sha256']+'  '+NAME+'\n')
 (output/'patch-build.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k!='files'}))
if __name__=='__main__':main()

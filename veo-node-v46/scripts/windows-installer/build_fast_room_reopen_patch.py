"""Preserve shipped .231 payload; avoid redundant restored-room I/O.
The .206 release did not commit its source changes. Never rebuild it from stale files.
Requires dnfile, build-time only. Does not run either Windows executable.
"""
import hashlib,io,json,struct,zipfile
from pathlib import Path
import dnfile
ROOT=Path(__file__).resolve().parents[3]
VERSION='2026.12.02.46232'
NAME='SceneForge-Update-20261202-v46.232-Fast-Room-Reopen.exe'
def sha(data):return hashlib.sha256(data).hexdigest()
def align(value,boundary):return (value+boundary-1)//boundary*boundary

def main():
 baseline=ROOT/'downloads/v46.231/SceneForge-Update-20261202-v46.231-Motion-Assembly-Timeline.exe'
 base=baseline.read_bytes();assert sha(base)==baseline.with_suffix('.exe.sha256').read_text().split()[0]
 basepe=dnfile.dnPE(data=base)
 archive=zipfile.ZipFile(io.BytesIO(next(r.data for r in basepe.net.resources if r.name=='SceneForgePatch.zip')))
 manifest=json.loads(archive.read('patch-manifest.json'));assert manifest['version']=='2026.12.02.46231'
 entries={item.filename:archive.read(item) for item in archive.infolist()}
 for item in manifest['files']:
  data=entries['files/'+item['path']];assert len(data)==item['bytes'] and sha(data)==item['sha256']
 workflow_key='app/dist/web-demo/workflow.html'
 old_workflow=archive.read('files/'+workflow_key).decode('utf8')
 new_workflow=(ROOT/'workflow.html').read_text()
 for marker in ['<script id="motion-studio-v129">','<script id="frame-studio-node">']:
  def script(html):
   start=html.index(marker)+len(marker);return html[start:html.index('</script>',start)]
  assert script(old_workflow)==script(new_workflow),'Generation/prompt module must remain unchanged'
 assert new_workflow.split('/* assembly-timeline-v231:start */\n',1)[1].split('/* assembly-timeline-v231:end */',1)[0]==(ROOT/'scripts/ui/assembly_timeline.js').read_text()
 index_key='app/dist/web-demo/index.html'
 shipped_index=entries['files/'+index_key].decode('utf8')
 new_index=(ROOT/'index.html').read_text()
 marker='<script id="room-reopen-v232">';begin=new_index.index(marker);finish=new_index.index('</script>',begin)+len('</script>')
 assert new_index[:begin]+new_index[finish:]==shipped_index,'Preserve all shipped shell behavior outside reopen optimization'
 overlays={workflow_key:ROOT/'workflow.html',index_key:ROOT/'index.html'}
 manifest['version']=VERSION;indexed={item['path']:item for item in manifest['files']}
 for target,path in overlays.items():
  raw=path.read_bytes();entries['files/'+target]=raw;indexed[target]={'path':target,'bytes':len(raw),'sha256':sha(raw)}
 manifest['files']=list(indexed.values())
 for item in manifest['files']:
  if item['path']not in overlays:assert entries['files/'+item['path']]==archive.read('files/'+item['path'])
 entries['patch-manifest.json']=json.dumps(manifest,ensure_ascii=False,indent=2).encode()
 installer=archive.read('apply_update.ps1').decode('utf-8-sig')
 installer=installer.replace('.231','.232')
 start=installer.index('$label.Text=');end=installer.index(';$label.SetBounds',start)
 installer=installer[:start]+'$label.Text="Cập nhật .232: giảm chờ khi mở lại phòng đã làm.`r`nKhông đọc lại nguồn hoặc ghi lại cả kho video khi dữ liệu không đổi. Giữ timeline .231."'+installer[end:]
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
 output=ROOT/'downloads/v46.232';output.mkdir(exist_ok=True);exe=output/NAME
 report={'version':VERSION,'file':NAME,'bytes':len(data),'sha256':sha(data),'baseline_version':'2026.12.02.46231','baseline_sha256':sha(base),'changed_files':list(overlays),'other_baseline_files_preserved':True,'embedded_files_verified':True,'launcher_code_unchanged':True,'minimum_patch':manifest['minimum_patch'],'files':manifest['files'],'generation_and_prompt_modules_unchanged':True,'clean_restored_room_no_write_tested':True,'warm_room_no_source_reread_tested':True,'dirty_edits_flush_tested':True,'published_shell_preserved':True,'partial_motion_clips_supported':True,'independent_voice_and_captions':True,'pointer_trim_and_reorder_tested':True,'track_and_clip_audio_levels_tested':True,'shortage_blocks_export':True,'real_720p_export_tested':True,'legacy_merge_order_tested':True,'windows_installer_tested':False,'legacy_final_export_test_has_baseline_failure':True}
 if exe.exists():assert exe.read_bytes()==bytes(data),'Do not overwrite a published release with different bytes'
 exe.write_bytes(data);exe.with_suffix('.exe.sha256').write_text(report['sha256']+'  '+NAME+'\n')
 (output/'patch-build.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k!='files'}))
if __name__=='__main__':main()

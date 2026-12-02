"""Reconstruct a complete, verified portable app from released Windows payloads."""
import argparse, hashlib, io, json, shutil, zipfile
from pathlib import Path, PurePosixPath
import dnfile
ROOT=Path(__file__).resolve().parents[2]
VERSION='2026.12.02.46230'
BASE_SHA='858fae3ee43bc08811e28339f4a84d0cd33ec645c206b1f62ff586d3f76eb6da'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def embedded(p):
    pe=dnfile.dnPE(str(p))
    return next(r.data for r in pe.net.resources if r.name=='SceneForgePatch.zip')
def safe(n):
    p=PurePosixPath(n)
    if p.is_absolute() or '..' in p.parts or '\\' in n or ':' in n:raise ValueError(n)
    return p

def build(base,chrome,out):
    assert sha(base)==BASE_SHA,'Wrong full base'
    stage=out/'SceneForge';stage.mkdir(parents=True,exist_ok=False)
    with zipfile.ZipFile(base) as z:
        assert z.testzip() is None
        for info in z.infolist():
            safe(info.filename)
            if not info.is_dir():
                p=stage/info.filename;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(info))
    fresh=ROOT/'downloads/windows-fresh-129/SceneForge-Setup-Online-20261114-v46.129.exe'
    fresh_report=json.loads(fresh.with_name('build-report.json').read_text())
    assert sha(fresh)==fresh_report['sha256']
    def overlay(exe,manifest_name):
        with zipfile.ZipFile(io.BytesIO(embedded(exe))) as z:
            assert z.testzip() is None
            manifest=json.loads(z.read(manifest_name))
            for item in manifest['files']:
                n=item['path'];safe(n);b=z.read('files/'+n)
                assert hashlib.sha256(b).hexdigest()==item['sha256'],n
                p=stage/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
    overlay(fresh,'fresh-manifest.json')
    # Recover every unique released dependency, ordered by version, not just
    # files changed in the most recent patch.
    latest={}
    for meta in ROOT.glob('downloads/*/patch-build.json'):
        row=json.loads(meta.read_text())
        try:v=tuple(map(int,row['version'].split('.')))
        except (KeyError,ValueError):continue
        if v>tuple(map(int,VERSION.split('.'))):continue
        if not isinstance(row.get('files'),list):continue
        for item in row['files']:
            if isinstance(item,dict) and 'path' in item:
                n=item['path']
                if n not in latest or v>latest[n][0]:latest[n]=(v,item,meta.parent/row['file'],row['sha256'])
    grouped={}
    for n,(_,item,exe,digest) in latest.items():
        p=stage/n
        if not p.exists() or sha(p)!=item['sha256']:
            grouped.setdefault((exe,digest),[]).append(item)
    for (exe,digest),items in grouped.items():
        assert sha(exe)==digest,str(exe)
        with zipfile.ZipFile(io.BytesIO(embedded(exe))) as z:
            for item in items:
                n=item['path'];safe(n);b=z.read('files/'+n)
                assert hashlib.sha256(b).hexdigest()==item['sha256'],n
                p=stage/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
    for n,(_,item,_,_) in latest.items():assert sha(stage/n)==item['sha256'],n
    shutil.copytree(chrome,stage/'browser')
    here=Path(__file__).parent
    shutil.copy2(here/'start.py',stage/'portable_start.py')
    (stage/'START-SceneForge.cmd').write_bytes((here/'START-SceneForge.cmd').read_bytes().replace(b'\r\n',b'\n').replace(b'\n',b'\r\n'))
    shutil.copy2(here/'README.txt',stage/'READ-ME-FIRST.txt')
    (stage/'app-build.json').write_text(json.dumps({'version':VERSION,'package':'portable'}))
    for name in ('install-settings.json','installation.json'):
        p=stage/name
        if p.exists():p.unlink()
    assert not (stage/'Data').exists(),'Must not package user data'
    for name in ('runtime/python.exe','runtime/pythonw.exe','tools/ffmpeg.exe','tools/ffprobe.exe','browser/Chrome-bin/chrome.exe','SceneForge.exe','app/windows_bootstrap.py'):
        assert (stage/name).is_file(),name
    compiled=0
    for p in (stage/'app').rglob('*.py'):
        compile(p.read_bytes(),str(p),'exec');compiled+=1
    compile((stage/'portable_start.py').read_bytes(),'portable_start.py','exec')
    pack(stage,out,len(latest),compiled)

def pack(stage,out,released_count,compiled):
    files=[{'path':p.relative_to(stage).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(stage.rglob('*')) if p.is_file()]
    manifest={'version':VERSION,'files':files,'base_sha256':BASE_SHA,'released_files_verified':released_count}
    (stage/'portable-manifest.json').write_text(json.dumps(manifest,indent=2))
    archive=out/'SceneForge-Portable-v46.230-Windows-x64.zip'
    print('Writing ZIP...',flush=True)
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in sorted(stage.rglob('*')):
            if p.is_file():z.write(p,p.relative_to(out).as_posix())
    print('Checking ZIP CRC and exact packaged file hashes...',flush=True)
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for item in files:assert hashlib.sha256(z.read('SceneForge/'+item['path'])).hexdigest()==item['sha256'],item['path']
    report={'version':VERSION,'file':archive.name,'sha256':sha(archive),'bytes':archive.stat().st_size,
            'expanded_bytes':sum(x['bytes'] for x in files),'files':len(files),'python_modules_compiled':compiled,
            'released_files_verified':released_count,'zip_crc_and_all_hashes_verified':True,
            'windows_execution_tested':False,'live_google_generation_tested':False,'user_data_included':False}
    archive.with_suffix('.zip.sha256').write_text(report['sha256']+'  '+archive.name+'\n')
    (out/'build-report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report),flush=True)
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--base',type=Path,required=True);ap.add_argument('--chrome',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();build(a.base,a.chrome,a.out)

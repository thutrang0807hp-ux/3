"""Portable-only bootstrap; leaves the published application modules unchanged."""
import argparse, ctypes, hashlib, http.cookiejar, json, os, platform, subprocess, sys, time, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'Data'
VERSION = '2026.12.02.46230'
FLAGS = getattr(subprocess, 'CREATE_NO_WINDOW', 0)

def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')

def environment():
    env = dict(os.environ)
    browser = str(ROOT / 'browser/Chrome-bin/chrome.exe')
    env.update(SCENEFORGE_BROWSER=browser, CHROME_BINARY=browser,
               BROWSER_EXECUTABLE_PATH=browser, SCENEFORGE_NO_BROWSER='1', SCENEFORGE_DESKTOP='1',
               PYTHONUTF8='1', PYTHONIOENCODING='utf-8')
    return env

def prepare():
    if sys.platform != 'win32' or platform.machine().lower() not in ('amd64', 'x86_64'):
        raise RuntimeError('Requires Windows 10/11 x64.')
    DATA.mkdir(exist_ok=True)
    stamp = DATA / 'portable-ready.json'
    identity = {'root': str(ROOT), 'version': VERSION,
                'manifest': hashlib.sha256((ROOT/'portable-manifest.json').read_bytes()).hexdigest()}
    if stamp.exists() and json.loads(stamp.read_text()) == identity:
        return
    print('Checking full portable package...', flush=True)
    manifest = json.loads((ROOT/'portable-manifest.json').read_text())
    for item in manifest['files']:
        p = ROOT / item['path']
        if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != item['sha256']:
            raise RuntimeError('Missing or damaged file: ' + item['path'] + '. Extract the complete ZIP again.')
    settings = ROOT/'install-settings.json'
    if settings.exists() and not (DATA/'portable-owned.json').exists():
        raise RuntimeError('Existing installation settings found. Extract into a new empty folder.')
    write(DATA/'portable-owned.json', {'version': VERSION})
    write(settings, {'install_root': str(ROOT), 'data_directory': str(DATA),
                     'cache_directory': str(DATA/'Cache'), 'temp_directory': str(DATA/'Cache/Temp'),
                     'version': VERSION})
    write(ROOT/'installation.json', {'app_id': 'SceneForge', 'version': VERSION,
        'install_root': str(ROOT), 'payload_sha256': '8178af48a4db6180eb0fb3ef042b04ea21617c7380ca2e106d8e967990eb0c35'})
    print('Preparing bundled engines. First start may take several minutes...', flush=True)
    with (DATA/'portable-setup.log').open('ab') as log:
        subprocess.run([str(ROOT/'runtime/python.exe'), '-E', '-s', '-X', 'utf8',
                        str(ROOT/'app/provision.py'), '--components', 'core,gemini,flow'],
                       cwd=ROOT, env=environment(), stdout=log, stderr=log, check=True)
    write(stamp, identity)

def ready_url():
    try:
        instance = json.loads((DATA/'instance.json').read_text())
        port = instance['port']
        if type(port) is not int or not 0 < port < 65536:
            return None
        url = 'http://127.0.0.1:%d/' % port
        with urllib.request.urlopen(url+'local-api/health', timeout=1) as response:
            if json.load(response).get('service') == 'sceneforge-local':
                opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
                with opener.open(url, timeout=2) as page:
                    page.read()
                request = urllib.request.Request(url+'local-api/library/status?startup=1', headers={'X-SceneForge-Local':'1'})
                with opener.open(request, timeout=2) as status:
                    actual = Path(json.load(status)['root']).resolve()
                location = DATA/'library-location.json'
                expected = Path(json.loads(location.read_text())['root']) if location.exists() else DATA/'SceneForge'
                if actual == expected.resolve():
                    return url
    except (OSError, ValueError, KeyError):
        pass
    return None

def run():
    env = environment()
    native = ROOT/'SceneForge.exe'
    result = subprocess.run([str(native), '--check-runtime'], cwd=ROOT, env=env,
                            creationflags=FLAGS, timeout=30, capture_output=True)
    if result.returncode == 0:
        subprocess.Popen([str(native)], cwd=ROOT, env=env, creationflags=FLAGS)
        return
    # Same web application, using bundled Chrome when WebView2 is absent.
    url = ready_url()
    if not url:
        with (DATA/'portable-server.log').open('ab') as log:
            backend = subprocess.Popen([str(ROOT/'runtime/pythonw.exe'), '-E', '-s', '-X', 'utf8',
                        str(ROOT/'app/windows_bootstrap.py')], cwd=ROOT, env=env,
                        stdout=log, stderr=log, creationflags=FLAGS)
        for _ in range(240):
            url = ready_url()
            if url:
                break
            if backend.poll() is not None:
                raise RuntimeError('Backend stopped. See Data/portable-server.log.')
            time.sleep(.5)
        if not url:
            raise RuntimeError('Backend is not ready. See Data/portable-server.log; do not start another copy.')
    subprocess.Popen([env['SCENEFORGE_BROWSER'], '--user-data-dir='+str(DATA/'ui-browser'),
                      '--no-first-run', '--no-default-browser-check', '--disable-background-mode',
                      '--app='+url], cwd=ROOT, env=env, creationflags=FLAGS)

if __name__ == '__main__':
    try:
        parser=argparse.ArgumentParser();parser.add_argument('--prepare',action='store_true');args=parser.parse_args()
        prepare() if args.prepare else run()
    except Exception as exc:
        DATA.mkdir(exist_ok=True)
        with (DATA/'portable-start.log').open('a',encoding='utf-8') as log:
            log.write(time.strftime('%Y-%m-%d %H:%M:%S')+' '+repr(exc)+'\n')
        if sys.platform=='win32':
            ctypes.windll.user32.MessageBoxW(None,str(exc)+'\nSee Data/portable-setup.log and portable-start.log.', 'SceneForge Portable',16)
        else:
            print(str(exc), file=sys.stderr)
        sys.exit(1)

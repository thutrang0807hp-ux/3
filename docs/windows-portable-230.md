# SceneForge v46.230 full portable Windows package

This ZIP contains a complete fresh application, rather than an updater that depends on an older installation. The built ZIP is delivered as a workspace artifact. A GitHub release draft exists, but release asset upload is currently blocked by the build environment network policy for `uploads.github.com`; no public GitHub download is claimed.

Extract the entire `SceneForge` directory to a new writable short path and run `START-SceneForge.cmd`. The first run verifies the package, sets paths relative to the extracted location, and provisions bundled engines. Sign in to Google/Flow again. Windows 10/11 x64 and internet access for online services are required. Allow at least 5 GB free before adding personal media.

The package combines the SHA-256-verified full v2 installer, the verified full .129 overlay, and the newest released bytes for every recorded update file through .230. It includes application Python/HTML source, bundled Python, video tools, offline SDK resources and private Chrome. It does not change the published application's Flow or prompt code. Only portable preparation and launching are added.

Native desktop is preferred when WebView2 is available. Otherwise the same local application opens with bundled Chrome in app mode. The fallback backend stays running after its window closes and is reused on reopening; restart Windows before relocating an active directory. Optional voice/model setup remains separate.

The original ZIP is the recovery copy for another PC. It contains no previous personal projects, media, Google login or Windows credential keys. Use project backup/export separately; encrypted credentials cannot be assumed transferable between Windows users/machines.

Build:

```sh
PYTHONPATH=/path/to/dnfile python scripts/windows-portable/build.py \
  --base /path/to/SceneForge-Setup-Windows-x64-v2.exe \
  --chrome /path/to/extracted-official-chrome \
  --out /path/to/new-output-directory
python -m unittest discover -s scripts/windows-portable -p 'test_*.py' -v
```

The Chrome directory must contain `Chrome-bin/chrome.exe` and its complete supporting files/licenses. This build uses official Google Chrome Enterprise standalone 158.0.8127.108 extracted without installing it system-wide.

Validation covers released file hashes, Python syntax, fresh configuration, relocated paths, corrupt-file detection, preservation of foreign configuration, both launch branches, ZIP CRC and hashes of every archive member. See the release build report and SHA-256 file. **Windows execution and live Google generation have not been tested on the Linux build host.**

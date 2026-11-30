"""Pinned SDK strict comparison with Flow contenteditable DOM, no provider calls."""
import ast,asyncio,importlib.util,zipfile
from pathlib import Path
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('helper',ROOT/'veo-node-v46/local_engine/motion_upload_wait.py');helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
z=zipfile.ZipFile(ROOT/'veo-node-v46/vendor/motion-edit/gflow_cli-0.108.0-py3-none-any.whl');tree=ast.parse(z.read('gflow_cli/api/transports/migrated_video_edit.py').decode())
class Drift(Exception):
 def __init__(self,**kw):super().__init__(kw['detail'])
ns={'_PROMPT_TEXT_JS':helper.PROMPT_TEXT_JS,'_CHIP_SELECTORS':'button.chip-container','UiSelectorDriftError':Drift}
for name in ['_prompt_text','_require_prompt']:
 fn=next(n for n in tree.body if isinstance(n,ast.AsyncFunctionDef)and n.name==name);exec('from __future__ import annotations\n'+ast.unparse(fn),ns)
async def main():
 async with async_playwright()as pw:
  browser=await pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=await browser.new_page()
  prompt='[TASK]\nCreate a video\n\n[PERSON]\nGiữ người và sản phẩm.'
  for html in ['[TASK]<br>Create a video<br><br>[PERSON]<br>Giữ người và sản phẩm.','<div>[TASK]</div><div>Create a video</div><div><br></div><div>[PERSON]</div><div>Giữ người và sản phẩm.</div>','<p>[TASK]</p><p>Create a <b>video</b></p><p>[PERSON]</p><p>Giữ người và sản phẩm.</p>']:
   await page.set_content('<div id="box" contenteditable><button class="chip-container">source-clip.mp4</button>'+html+'</div>');await ns['_require_prompt'](page,'#box',prompt)
   for wrong in [prompt+' EXTRA',prompt.replace('sản phẩm','đồ khác'),prompt.replace('video','videos')]:
    try:await ns['_require_prompt'](page,'#box',wrong)
    except Drift:pass
    else:raise AssertionError('modified prompt accepted')
  await page.set_content('<div id="box">[TASK]Create a video [PERSON]Giữ người và sản phẩm.</div>')
  try:await ns['_require_prompt'](page,'#box',prompt)
  except Drift:pass
  else:raise AssertionError('real missing whitespace bypassed')
  await browser.close()
 print('PASS actual SDK strict prompt check: BR/block paragraphs/inline/chips/Vietnamese; changed/missing/extra content rejected. No Flow/Windows test.')
asyncio.run(main())

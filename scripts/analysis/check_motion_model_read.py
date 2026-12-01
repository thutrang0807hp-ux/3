"""Real Chromium, local DOM fixtures for selected Agent model; no Flow/credits."""
import asyncio,importlib.util,sys,os
from pathlib import Path
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('adapter',ROOT/'veo-node-v46/local_engine/motion_agent.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
SELECTOR='flow-generation-defaults-view flow-radio-group.model-radio-group label.radio-option'
async def main():
 async with async_playwright()as pw:
  browser=await pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);p=await browser.new_page()
  async def read(html):
   await p.set_content('<flow-generation-defaults-view><flow-radio-group class="model-radio-group">'+html+'</flow-radio-group></flow-generation-defaults-view>')
   return await m.read_selected_agent_model(p,SELECTOR,timeout_s=.5)
  assert await read('<label class="radio-option radio-option-selected"><span class="radio-option-label">Omni 1.2 Flash</span></label>')=='Omni 1.2 Flash'
  assert await read('<label class="radio-option"><input type="radio" checked>Omni 1.2 Flash</label>')=='Omni 1.2 Flash'
  assert await read('<label class="radio-option" aria-checked="true">Omni 1.2 Flash</label><label style="display:none" class="radio-option radio-option-selected">Omni 1.1 Flash</label>')=='Omni 1.2 Flash'
  assert await read('<label class="radio-option"><mat-icon>radio_button_checked</mat-icon><span>Omni 1.2 Flash</span></label>')=='Omni 1.2 Flash'
  assert await read('<label class="radio-option">Omni 1.2 Flash</label>')==''
  assert await read('<label class="radio-option" aria-checked="true">Omni 1.2 Flash</label><label class="radio-option" aria-checked="true">Veo 3.1</label>')==''
  await p.set_content('<flow-generation-defaults-view><flow-radio-group class="model-radio-group"><label class="radio-option">Omni 1.2 Flash</label></flow-radio-group></flow-generation-defaults-view>')
  await p.evaluate("setTimeout(()=>document.querySelector('label').setAttribute('aria-checked','true'),250)")
  assert await m.read_selected_agent_model(p,SELECTOR,timeout_s=2)=='Omni 1.2 Flash'
  sys.path.insert(0,os.environ.get('MOTION_TEST_SDK_SITE','/tmp/motion-cli-host'))
  from gflow_cli.api.transports import agent_only_composer as agent
  from gflow_cli.api.transports.migrated_composer import VIDEO_MODEL_MENU_MATCHERS
  from gflow_cli.api.video import VideoModel
  class Composer(agent.AgentOnlyComposer):
   async def _unified_model(self,page):return await m.read_selected_agent_model(page,agent.MODEL_OPTION)
  fixture=(ROOT/'scripts/analysis/fixtures/motion_unified_settings.html').read_text()
  # Keep the real selected radio icon, remove CSS selection class as a regression case.
  fixture=fixture.replace("' radio-option-selected'", "''")
  async def answer(route):await route.fulfill(status=200,body=")]}'\n[]")
  await p.route('**/batchexecute*',answer)
  await p.goto('about:blank')
  await p.set_content(fixture)
  composer=Composer()
  snapshot=await composer.apply_defaults(p,section='video',aspect_ligature='crop_9_16',count=1,model=VIDEO_MODEL_MENU_MATCHERS[VideoModel.OMNI_1_2_FLASH],confirm='always')
  state=await p.evaluate('state');assert state['video']=={'aspect':1,'count':0,'model':'Omni 1.2 Flash'}
  assert await p.locator('.ProseMirror').is_visible()
  await composer.restore_defaults(p,snapshot)
  state=await p.evaluate('state');assert state['video']['aspect']==0 and state['video']['model']=='Omni 1.2 Flash'
  class FramingOnly(agent.AgentOnlyComposer):
   async def _unified_model(self,*a):raise AssertionError('model read forbidden')
   async def _choose_unified_model(self,*a,**kw):raise AssertionError('model change forbidden')
  await p.goto('about:blank')
  await p.set_content(fixture)
  framing=FramingOnly()
  await m.apply_agent_framing(p,agent,framing,'9:16')
  state=await p.evaluate('state');assert state['video']=={'aspect':1,'count':0,'model':'Omni 1.2 Flash'}
  await m.apply_agent_framing(p,agent,framing,'16:9')
  state=await p.evaluate('state');assert state['video']=={'aspect':0,'count':0,'model':'Omni 1.2 Flash'}
  legacy=(ROOT/'scripts/analysis/fixtures/motion_agent.html').read_text()
  await p.goto('about:blank')
  await p.set_content(legacy)
  await m.apply_agent_framing(p,agent,framing,'9:16')
  saved=(await p.evaluate('log'))['saves'][-1];assert saved['groups'][2]==1 and saved['groups'][3]==0
  assert saved['models']['video']=='Omni 1.1 Flash'
  await browser.close()
 print('PASS selected model: original class, native checked, aria, hidden duplicate, delayed state; ambiguous/unselected rejected. No live Flow/Windows test.')
asyncio.run(main())

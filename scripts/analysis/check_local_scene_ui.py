"""Real local-result integration: IDs/dialogue preserved; timeline prompts; zero AI requests."""
import functools,http.server,threading,json,base64
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2]
class Quiet(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(ROOT)));threading.Thread(target=server.serve_forever,daemon=True).start()
try:
 result=json.loads((ROOT/'diagnostics/local-scene-analyzer/actual-cpu-job.json').read_text());source=base64.b64encode(Path('/tmp/sceneforge-local-source-real.mp4').read_bytes()).decode()
 with sync_playwright()as pw:
  browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=browser.new_page(viewport={'width':1450,'height':1050});errors=[];page.on('pageerror',lambda e:errors.append(e.stack))
  html=(ROOT/'workflow.html').read_text().replace('<script id="frame-studio-node">','<script>if(!project)project=blankProject();</script><script id="frame-studio-node">');page.route('**/workflow.html*',lambda route:route.fulfill(body=html,content_type='text/html'))
  page.goto(f'http://127.0.0.1:{server.server_port}/workflow.html?mode=reference');page.wait_for_function('window.SFLocalScene&&window.SFVeoNode')
  page.evaluate('''({result,source})=>{
   save=()=>{};storeProject=async()=>{};project=blankProject();project.id='real-local-ui';project.nodeDesign={source:'local',sourceTouched:true};const file=new File([Uint8Array.from(atob(source),c=>c.charCodeAt(0))],'real.mp4',{type:'video/mp4'});assets.set('source-original',file);project.source={asset:'source-original',duration:8,poster:result.scenes[0].thumbs[0]};
   const s=sceneRecord(0,8,0,result.scenes[0].thumbs);s.id='preserve-scene';s.motion.en.action='Invented opening of a branded cap';s.visual.en.product='OLD_PRODUCT_BRAND_MUST_NOT_RETURN';project.scenes=[s];project.script=[{id:'keep-dialogue',start:0,end:3,original:'Lời gốc',newText:'Giữ nguyên lời thoại của tôi.'}];project.analysis.aiRequest={request_id:'old-gemini-request',state:'submitted'};project.analysis.pendingAI={result:{dangerous:'must not apply in local mode'}};window.oldScript=JSON.stringify(project.script);window.localCalls=[];
   window.SceneForgePortable={fingerprintWorker:async file=>({hash:[...new Uint8Array(await crypto.subtle.digest('SHA-256',await file.arrayBuffer()))].map(x=>x.toString(16).padStart(2,'0')).join('')})};
   workflowLocalRequest=async(path,body)=>{localCalls.push(path);if(path==='analysis/local/capabilities')return{local_scene_analyzer_version:1,available:true,max_bytes:100000000,max_seconds:600,whisper:false,ocr:false};if(path==='status')return {};throw Error('Unexpected provider or request '+path);};cpuSubmitFile=async(file,options)=>{if(options.technical!==true)throw Error('Local did not request technical analysis');return {id:'fixture-cpu-real-result',technical:true,room_id:project.id,state:'done',result};};render();const n=document.querySelector('#node-analysis');view.z=1;view.x=30-n.offsetLeft;view.y=50-n.offsetTop;applyView();
  }''',{'result':result,'source':source})
  page.locator('#node-analysis [data-nd=analyze]').click();page.wait_for_function("project.analysis.localTechnical?.version===1&&!g6PipelineActive")
  outputs=page.evaluate(r'''async()=>{
   const s=project.scenes[0],p=clipParts(s)[0],text=makePrompt(s,p);if(s.id!=='preserve-scene'||JSON.stringify(project.script)!==oldScript)throw Error('IDs/dialogue modified');if(!project.analysis.pendingAI||project.analysis.aiRequest.request_id!=='old-gemini-request')throw Error('Old optional AI state erased');
   if(!text.includes('0.00')&&!/\d+\.\d{2}–\d+\.\d{2}s:/.test(text))throw Error('No timed motion sequence');if(!text.includes('Background feature')||!text.includes('camera-compensated'))throw Error('Generic prompt instead of measured sequence');if(text.includes('OLD_PRODUCT_BRAND')||text.includes('Invented opening'))throw Error('Old appearance/action leaked');if(!text.includes('Giữ nguyên lời thoại của tôi.'))throw Error('Dialogue lost');
   const image=SFUniversalFrame.render(s);if(!image.startsWith('# UNIVERSAL REFERENCE IMAGE EDIT V6.1')||!image.includes('Local source-frame context')||!image.trimEnd().endsWith('Return only the finished edited image.'))throw Error('V6.1 frame integration broken');SFUniversalFrame.validateForSend(s,image);
   const captured=await SFFrameCapture.source(s);s.frames=[{id:'approved-fixture',asset:captured.asset,image:s.thumbs[0],version:1,status:'pending'}];s.frameSelectionId='approved-fixture';s.localReviewedKey=s.localReviewKey;await SFFrameImages.approve(s);await SFPromptPipeline.rewriteVideo(s,p);await SFPromptPipeline.rewriteImage(s);if(localCalls.some(k=>/gemini|openai|ollama/i.test(k)))throw Error('Local made provider calls');
   const original=text;s.videoPromptOverrides={a:'My explicit manual video prompt.'};if(makePrompt(s,p)!=='My explicit manual video prompt.')throw Error('Manual prompt overwritten');delete s.videoPromptOverrides;project.nodeDesign.source='gemini_chat';if(SFLocalScene.enabled())throw Error('Optional provider mode removed');project.nodeDesign.source='local';
   return{sceneId:s.id,script:project.script,prompt:original,imagePrompt:image,apiCalls:localCalls,technicalSignature:s.localTechnical.signature};
  }''')
  page.locator('#node-analysis [data-nd=analyze]').click();page.wait_for_selector('#localSceneDownload');assert not errors,errors
  folder=ROOT/'diagnostics/local-scene-analyzer';(folder/'actual-local-prompts.json').write_text(json.dumps(outputs,ensure_ascii=False,indent=2));browser.close();print('PASS actual CPU result → Local UI → timestamped video/V6.1 context; IDs/script/manual prompts preserved; pending AI untouched; zero provider calls; technical JSON review.')
finally:server.shutdown()

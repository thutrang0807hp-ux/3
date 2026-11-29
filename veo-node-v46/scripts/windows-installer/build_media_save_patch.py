"""Build the v46.202 cumulative application update on v46.62 or newer.

Reuses the verified unsigned generic launcher; only replaces its embedded ZIP.
No source rewriting, external code, credentials, profiles or models in payload.
Requires dnfile (build-time only).
"""
import hashlib
import io
import json
from pathlib import Path
import struct
import zipfile

import dnfile

ROOT = Path(__file__).resolve().parents[3]
VERSION = '2026.11.29.46202'
NAME = 'SceneForge-Update-20261129-v46.202-Media-Save.exe'
BASELINE = '8178af48a4db6180eb0fb3ef042b04ea21617c7380ca2e106d8e967990eb0c35'
NAMES = ('cpu_analysis.py','cpu_worker.py','cpu_checkpoint.py','motion.py','local_scene_analyzer.py','region_tracking.py','flow_cli_progress.py','flow_native_pipeline.py','flow_ui_session.py','gemini_watermark.py','gemini_native.py','gemini_browser.py','browser_bridge.py','gemini_image_results.py','gemini_chat_worker.py','flow_web_login.py','browser_profiles.py', 'desktop_icon.py', 'export_save_as.py', 'fingerprints.py', 'flow_background_session.py', 'flow_gflow_cli.py', 'gemini_chat.py', 'google_login.py', 'local_tts.py', 'monitoring.py', 'server.py', 'storage_jobs.py', 'timeline_export.py', 'voice_previews.py', 'voice_previews_worker.py', 'voice_runtime.py', 'voice_runtime_worker.py', 'voice_worker.py', 'web_images.py', 'profile_cache.py', 'simple_flow.py', 'flow_credit.py', 'script_library.py', 'script_composer.py', 'flow_video_options.py', 'flow_settings.py', 'flow_cli_bundle.py', 'flow_omni_runtime.py', 'video_import.py', 'library_api.py', 'storage_lifecycle.py', 'product_script.py', 'motion_studio.py','frame_capture.py')


def align(value,boundary):
    return (value+boundary-1)//boundary*boundary


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    template = ROOT / 'downloads/v46/SceneForge-Update-20261101-v46.exe'
    expected = json.loads(template.with_name('patch-build.json').read_text())['sha256']
    original = template.read_bytes()
    assert sha(original) == expected, 'Template checksum mismatch'
    sources = {'app/local_engine/' + name: ROOT / 'veo-node-v46/local_engine' / name for name in NAMES}
    for name in ('manifest.json','popup.js','popup.html','worker.js','gemini-tab.js','gemini-worker.js','gemini-auto.js','sceneforge-local.js','studio-gemini-original.js','frame-studio-tab.js','README.txt'):
        sources['app/scripts/browser-extension/'+name]=ROOT/'veo-node-v46/scripts/browser-extension'/name
    sources['app/scripts/browser-extension-package.zip']=ROOT/'veo-node-v46/scripts/browser-extension-package.zip'
    for name in ('index.html','studio.html','workflow.html','photos.html','native/index.html','icons/SceneForge.ico'):
        sources['app/dist/web-demo/' + name] = ROOT / name
    sources['app/vendor/gflow_cli-0.98.0-py3-none-any.whl']=ROOT/'veo-node-v46/vendor/gflow_cli-0.98.0-py3-none-any.whl'
    sources['SceneForge.exe'] = ROOT / 'veo-node-v46/windows-desktop/SceneForge.exe'
    for name in ('universal_reference_image_edit_v5_2.md','universal_reference_image_edit_v6_0.md','universal_reference_image_edit_v6_1.md'):
        sources['app/scripts/prompts/'+name]=ROOT/'scripts/prompts'/name
    sources['app/scripts/prompt-backups/frame_universal_v60.js']=ROOT/'scripts/ui/frame_universal_v60.js'
    sources['app/scripts/prompt-backups/frame_universal_v52.js']=ROOT/'scripts/ui/frame_universal_v52.js'
    for name in ('GeminiWatermarkTool.exe','LICENSE.txt','source.json'):
        sources['app/vendor/gemini-watermark-0.3.2/'+name]=ROOT/'veo-node-v46/vendor/gemini-watermark-0.3.2'/name
    watermark_meta=json.loads((ROOT/'veo-node-v46/vendor/gemini-watermark-0.3.2/source.json').read_text())
    assert watermark_meta['archive_sha256']=='1c6734a6503ee6e34a424e8bf6c8db2db18e2afb286cb0c8622b8a1015abb6eb'
    assert sha(sources['app/vendor/gemini-watermark-0.3.2/GeminiWatermarkTool.exe'].read_bytes())==watermark_meta['binary_sha256']
    for name in ('gemini-native-node.zip','gemini-native-node.json'):
        sources['app/vendor/'+name]=ROOT/'veo-node-v46/vendor'/name
    runtime_meta=json.loads(sources['app/vendor/gemini-native-node.json'].read_text())
    assert sha(sources['app/vendor/gemini-native-node.zip'].read_bytes())==runtime_meta['sha256']
    coverage = {}
    for metadata in ROOT.glob('downloads/*/patch-build.json'):
        row = json.loads(metadata.read_text())
        try: number = int(str(row.get('version','')).split('.')[-1])
        except ValueError: continue
        if 4663 <= number <= 4696:
            for item in row.get('files',[]):
                old = coverage.get(item['path'])
                if old is None or old[0] < number: coverage[item['path']] = (number,item['sha256'])
    assert set(coverage) <= set(sources), 'Cumulative payload must cover every intermediate updated file'
    assert all(name in ('app/local_engine/cpu_analysis.py','app/local_engine/cpu_worker.py','app/local_engine/cpu_checkpoint.py','app/local_engine/motion.py','app/local_engine/local_scene_analyzer.py','app/local_engine/region_tracking.py','app/scripts/prompts/universal_reference_image_edit_v6_1.md','app/scripts/prompt-backups/frame_universal_v60.js','app/local_engine/timeline_export.py','app/vendor/gemini-native-node.zip','app/vendor/gemini-native-node.json','app/local_engine/gemini_watermark.py','app/vendor/gemini-watermark-0.3.2/GeminiWatermarkTool.exe','app/vendor/gemini-watermark-0.3.2/LICENSE.txt','app/vendor/gemini-watermark-0.3.2/source.json','app/local_engine/gemini_native.py','app/scripts/prompts/universal_reference_image_edit_v5_2.md','app/scripts/prompts/universal_reference_image_edit_v6_0.md','app/scripts/prompt-backups/frame_universal_v52.js','app/scripts/browser-extension/studio-gemini-original.js','app/scripts/browser-extension/frame-studio-tab.js','app/scripts/browser-extension/gemini-auto.js','app/scripts/browser-extension/sceneforge-local.js','app/local_engine/gemini_browser.py','app/scripts/browser-extension/popup.html','app/scripts/browser-extension/worker.js','app/scripts/browser-extension/gemini-tab.js','app/scripts/browser-extension/gemini-worker.js','app/scripts/browser-extension/gemini-auto.js','app/scripts/browser-extension/README.txt','app/scripts/browser-extension-package.zip','app/local_engine/browser_bridge.py','app/scripts/browser-extension/manifest.json','app/scripts/browser-extension/popup.js','app/local_engine/gemini_image_results.py','app/local_engine/gemini_chat_worker.py','app/local_engine/frame_capture.py','app/local_engine/monitoring.py','app/local_engine/motion_studio.py','app/local_engine/flow_gflow_cli.py','app/local_engine/library_api.py','app/local_engine/storage_lifecycle.py','app/local_engine/video_import.py','app/local_engine/flow_ui_session.py','app/local_engine/flow_background_session.py','app/local_engine/flow_native_pipeline.py','app/local_engine/simple_flow.py','app/local_engine/flow_cli_progress.py','app/local_engine/flow_gflow_cli.py','app/local_engine/product_script.py','app/local_engine/flow_video_options.py','app/local_engine/flow_settings.py','app/local_engine/flow_cli_bundle.py','app/local_engine/flow_omni_runtime.py','app/vendor/gflow_cli-0.98.0-py3-none-any.whl','app/local_engine/script_library.py','app/local_engine/script_composer.py','app/local_engine/flow_credit.py','app/local_engine/profile_cache.py','app/local_engine/simple_flow.py','app/local_engine/browser_profiles.py','app/local_engine/flow_web_login.py','app/local_engine/google_login.py','app/local_engine/gemini_chat.py','app/local_engine/flow_background_session.py','app/local_engine/server.py','SceneForge.exe','app/dist/web-demo/index.html','app/dist/web-demo/studio.html','app/dist/web-demo/workflow.html','app/dist/web-demo/photos.html','app/dist/web-demo/native/index.html') or sha(path.read_bytes()) == coverage[name][1] for name,path in sources.items()), 'Current sources differ from released latest content'
    latest_release=json.loads((ROOT/'downloads/v46-product-script/patch-build.json').read_text())
    reviewed_updates={'app/local_engine/library_api.py','app/local_engine/timeline_export.py','app/local_engine/flow_ui_session.py','app/local_engine/flow_background_session.py','app/local_engine/flow_native_pipeline.py','app/local_engine/simple_flow.py','app/local_engine/flow_cli_progress.py','app/local_engine/flow_gflow_cli.py','app/local_engine/product_script.py','SceneForge.exe','app/local_engine/flow_web_login.py','app/local_engine/google_login.py','app/local_engine/gemini_chat.py','app/local_engine/browser_profiles.py','app/local_engine/monitoring.py','app/local_engine/server.py','app/dist/web-demo/index.html','app/dist/web-demo/studio.html','app/local_engine/script_library.py','app/dist/web-demo/workflow.html','app/dist/web-demo/photos.html','app/local_engine/simple_flow.py','app/local_engine/flow_gflow_cli.py','app/local_engine/flow_settings.py','app/local_engine/flow_video_options.py','app/local_engine/flow_cli_bundle.py'}
    for item in latest_release['files']:
        assert item['path'] in sources, 'Missing newer release file: '+item['path']
        if item['path'] not in reviewed_updates:
            assert sha(sources[item['path']].read_bytes())==item['sha256'], 'Newer release content lost: '+item['path']
    for name,identifier,pages in [('veo_lifecycle.js','veo-lifecycle-v113',['workflow.html','photos.html']),('photo_veo.js','photo-veo-v113',['photos.html'])]:
        module=(ROOT/'scripts/ui'/name).read_text()
        assert all('<script id="'+identifier+'">'+module+'</script>' in (ROOT/page).read_text() for page in pages)
    for module,identifier in [('photo_script_kinds.js','photo-script-kinds-v128'),('photo_prompt_layers.js','photo-prompt-layers-v128')]:
        assert '<script id="'+identifier+'">'+(ROOT/'scripts/ui'/module).read_text()+'</script>' in (ROOT/'photos.html').read_text()
    for module,identifier,pages in [('motion_shell.js','motion-shell-v129',['index.html','studio.html']),('motion_studio.js','motion-studio-v129',['workflow.html'])]:
        assert all('<script id="'+identifier+'">'+(ROOT/'scripts/ui'/module).read_text()+'</script>' in (ROOT/page).read_text() for page in pages)
    for page in ['index.html','studio.html']:
        html=(ROOT/page).read_text()
        assert (ROOT/'scripts/ui/open_room_switch.js').read_text().rstrip() in html
        assert '<style id="branch-switch-v130">'+(ROOT/'scripts/ui/branch_switch.css').read_text()+'</style>' in html
        assert '<script id="branch-chrome-v130">'+(ROOT/'scripts/ui/branch_chrome.js').read_text()+'</script>' in html
    for page in ['workflow.html','photos.html']:
        assert '<script id="workspace-camera-v130">'+(ROOT/'scripts/ui/workspace_camera.js').read_text()+'</script>' in (ROOT/page).read_text()
    for page in ['index.html','studio.html']:
        for module,identifier in [('storage_manage_flow.js','storage-manage-flow-v131'),('batch_image_choice.js','batch-image-choice-v131')]:
            assert '<script id="'+identifier+'">'+(ROOT/'scripts/ui'/module).read_text()+'</script>' in (ROOT/page).read_text()
    assert '<script id="photo-video-source-v131">'+(ROOT/'scripts/ui/photo_video_source.js').read_text()+'</script>' in (ROOT/'photos.html').read_text()
    previous=json.loads((ROOT/'downloads/v46-gemini-response-refresh/patch-build.json').read_text())
    for item in previous['files']:
        assert item['path'] in sources
        if item['path'] not in {'app/dist/web-demo/index.html','app/dist/web-demo/studio.html','app/local_engine/library_api.py','app/local_engine/timeline_export.py','app/local_engine/flow_ui_session.py','app/local_engine/flow_background_session.py','app/local_engine/flow_native_pipeline.py','app/local_engine/simple_flow.py','app/local_engine/flow_cli_progress.py','app/local_engine/flow_gflow_cli.py','app/local_engine/product_script.py','app/dist/web-demo/index.html','app/local_engine/server.py','app/local_engine/gemini_browser.py','SceneForge.exe','app/local_engine/gemini_chat.py','app/dist/web-demo/workflow.html','app/scripts/browser-extension/manifest.json','app/scripts/browser-extension/gemini-worker.js','app/scripts/browser-extension/gemini-auto.js','app/scripts/browser-extension/README.txt','app/scripts/browser-extension-package.zip'}:
            assert sha(sources[item['path']].read_bytes())==item['sha256'],'Latest release content changed: '+item['path']
    for module,identifier in [('frame_capture.js','frame-capture-v145'),('frame_reference_status.js','frame-reference-status-v145')]:
        assert '<script id="'+identifier+'">'+(ROOT/'scripts/ui'/module).read_text()+'</script>' in (ROOT/'workflow.html').read_text()
    assert (ROOT/'scripts/ui/frame_direct_prompt.js').read_text() in (ROOT/'workflow.html').read_text()
    assert (ROOT/'scripts/ui/frame_image_flow.js').read_text() in (ROOT/'workflow.html').read_text()
    assert (ROOT/'scripts/ui/frame_inspector_compact.js').read_text() in (ROOT/'workflow.html').read_text()
    layers=(ROOT/'scripts/ui/prompt_layers.js').read_text()
    assert '<script id="prompt-layers-v120">'+layers+'</script>' in (ROOT/'workflow.html').read_text()
    reorder=(ROOT/'scripts/ui/merge_order.js').read_text()
    assert '<script id="merge-order-v117">'+reorder+'</script>' in (ROOT/'workflow.html').read_text()
    accounts=(ROOT/'scripts/ui/batch_accounts.js').read_text()
    assert all('<script id="batch-accounts-v116">'+accounts+'</script>' in (ROOT/page).read_text() for page in ['index.html','studio.html'])
    batch=(ROOT/'scripts/ui/batch_source.js').read_text()
    assert all('<script id="batch-source-v115">'+batch+'</script>' in (ROOT/page).read_text() for page in ['index.html','studio.html'])
    frame=(ROOT/'scripts/ui/frame_identity.js').read_text()
    assert '<script id="frame-identity-v112">'+frame+'</script>' in (ROOT/'workflow.html').read_text()
    guide=(ROOT/'scripts/ui/storyboard_guide.js').read_text()
    assert '<script id="storyboard-guide-v111">'+guide+'</script>' in (ROOT/'photos.html').read_text()
    ui = (ROOT / 'scripts/ui/script_composer.js').read_text()
    assert all('<script id="script-composer-v108">' + ui + '</script>' in (ROOT/name).read_text() for name in ('index.html','studio.html')), 'Embedded UI differs from reviewed source'
    assert '<script id="gemini-auto-connect">'+(ROOT/'scripts/ui/gemini_auto_connect.js').read_text()+'</script>' in (ROOT/'index.html').read_text()
    assert '<script id="frame-studio-node">'+(ROOT/'scripts/ui/frame_studio_node.js').read_text()+'</script>' in (ROOT/'workflow.html').read_text()
    stable=json.loads((ROOT/'downloads/v46-gemini-trusted-send/patch-build.json').read_text())
    for item in stable['files']:
        if item['path'] not in {'app/dist/web-demo/index.html','app/dist/web-demo/studio.html','app/local_engine/library_api.py','app/local_engine/timeline_export.py','app/local_engine/flow_ui_session.py','app/local_engine/flow_background_session.py','app/local_engine/flow_native_pipeline.py','app/local_engine/simple_flow.py','app/local_engine/flow_cli_progress.py','app/local_engine/flow_gflow_cli.py','app/local_engine/product_script.py','app/dist/web-demo/workflow.html','app/local_engine/gemini_native.py','app/local_engine/gemini_chat.py','app/vendor/gemini-native-node.zip','app/vendor/gemini-native-node.json'}:
            assert sha(sources[item['path']].read_bytes())==item['sha256'], 'Unexpected transport/backend change: '+item['path']
    assert '<script id="frame-settings-v166">'+(ROOT/'scripts/ui/frame_settings.js').read_text()+'</script>' in (ROOT/'workflow.html').read_text()
    assert '<script id="frame-universal-v51">'+(ROOT/'scripts/ui/frame_universal_v61.js').read_text()+'</script>' in (ROOT/'workflow.html').read_text()
    assert '<script id="product-script-v125">'+(ROOT/'scripts/ui/product_script.js').read_text()+'</script>' in (ROOT/'workflow.html').read_text()
    assert '<script id="local-scene-analyzer-v199">'+(ROOT/'scripts/ui/local_scene_analyzer.js').read_text()+'</script>' in (ROOT/'workflow.html').read_text()
    assert all('<script id="storage-codec-v201">'+(ROOT/'scripts/ui/storage_codec.js').read_text()+'</script>' in (ROOT/page).read_text() for page in ('index.html','studio.html'))
    prior = ROOT / 'downloads/v46-media-save/patch-build.json'
    if prior.is_file():
        pinned = json.loads(prior.read_text())
        assert pinned['version'] == VERSION, 'Unexpected release metadata'
        expected_sources = {item['path']: item['sha256'] for item in pinned['files']}
        assert all(expected_sources.get(name) == sha(path.read_bytes()) for name,path in sources.items()), \
            'Source changed since v46.202; use a NEW version, do not overwrite the published EXE'
    manifest = {'version': VERSION, 'supported_payloads': [BASELINE],
                'minimum_patch': '2026.11.04.4662',
                'files': [{'path': name, 'bytes': path.stat().st_size, 'sha256': sha(path.read_bytes())}
                          for name, path in sources.items()]}
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        archive.writestr('patch-manifest.json', json.dumps(manifest, ensure_ascii=False, indent=2))
        archive.write(Path(__file__).with_name('apply_media_save.ps1'), 'apply_update.ps1')
        for name, path in sources.items():
            archive.write(path, 'files/' + name)
    payload = buffer.getvalue()
    pe=dnfile.dnPE(data=original);last=pe.sections[-1]
    assert not pe.OPTIONAL_HEADER.DATA_DIRECTORY[4].Size
    resources=list(pe.net.mdtables.ManifestResource);assert len(resources)==1 and str(resources[0].Name)=='SceneForgePatch.zip' and resources[0].Offset==0
    assert last.PointerToRawData+last.SizeOfRawData==len(original)
    # Append readable initialized data to the final section; all prior RVAs/code remain stable.
    resource_offset=align(len(original),pe.OPTIONAL_HEADER.FileAlignment)
    resource_rva=last.VirtualAddress+resource_offset-last.PointerToRawData
    blob=struct.pack('<I',len(payload))+payload
    data=bytearray(original)+bytes(resource_offset-len(original))+blob
    data.extend(bytes(align(len(data),pe.OPTIONAL_HEADER.FileAlignment)-len(data)))
    changes=[]
    def put(owner,field,value):
     offset=owner.get_field_absolute_offset(field);changes.append((offset,4));struct.pack_into('<I',data,offset,value)
    raw_size=len(data)-last.PointerToRawData;virtual_size=resource_offset+len(blob)-last.PointerToRawData
    put(last,'SizeOfRawData',raw_size);put(last,'Misc_VirtualSize',virtual_size)
    put(last,'Characteristics',(last.Characteristics|0x40000040)&~0x02000000)
    put(pe.OPTIONAL_HEADER,'SizeOfImage',align(last.VirtualAddress+virtual_size,pe.OPTIONAL_HEADER.SectionAlignment))
    put(pe.OPTIONAL_HEADER,'SizeOfInitializedData',pe.OPTIONAL_HEADER.SizeOfInitializedData+raw_size-last.SizeOfRawData)
    put(pe.net.struct,'ResourcesRva',resource_rva);put(pe.net.struct,'ResourcesSize',len(blob))
    comparison=bytearray(data[:len(original)])
    for offset,size in changes:comparison[offset:offset+size]=original[offset:offset+size]
    assert bytes(comparison)==original,'Launcher code/metadata changed'
    verified=dnfile.dnPE(data=bytes(data));embedded=next(r.data for r in verified.net.resources if r.name=='SceneForgePatch.zip')
    assert embedded==payload
    with zipfile.ZipFile(io.BytesIO(embedded)) as archive:
        assert archive.testzip() is None
        assert json.loads(archive.read('patch-manifest.json')) == manifest
        for name, path in sources.items():
            assert archive.read('files/' + name) == path.read_bytes()
    output = ROOT / 'downloads/v46-media-save'
    output.mkdir(exist_ok=True)
    exe = output / NAME
    exe.write_bytes(data)
    digest = sha(data)
    exe.with_suffix('.exe.sha256').write_text(digest + '  ' + NAME + '\n')
    report = {'cross_realm_native_blob_brand_check':True,'iframe_unchanged_media_byte_reads_avoided':True,'same_name_size_date_replacement_tested':True,'media_upload_confirmation_timeout':True,'save_label_does_not_imply_close':True,'storage_metadata_worker':True,'cooperative_metadata_traversal':True,'dirty_keys_journal_validated':True,'unchanged_video_reupload_regression_tested':True,'exact_duplicate_analysis_compaction':True,'serialized_draft_preparation_tested':True,'startup_pending_checkpoint_deferred':True,'user_windows_lag_confirmed_fixed':False,'boot_metadata_only_status':True,'boot_media_enumeration_removed':True,'boot_read_timeout_visible':True,'storage_reconciliation_regression_tested':True,'optional_storage_list_startup_guard':True,'reported_user_hang_reproduced':False,'phase1_local_scene_analyzer':True,'local_analysis_zero_provider':True,'legacy_cpu_path_preserved':True,'existing_scene_ids_intervals_preserved':True,'mediapipe_integrated':False,'new_models_added':False,'actual_real_video_benchmarked':True,'all_requested_categories_certified':False,'actual_windows_hardware_benchmarked':False,'strict_r1_source_frame':True,'complete_v61_template_37_blocks':True,'actual_prompt_and_image_order_audit':True,'v60_source_preserved':True,'v61_real_source_frame_fixture_tested':True,'v61_role_combinations_tested':True,'automatic_scene_reframing_removed':True,'automatic_video_extension_to_full_voice':True,'hold_selected_tail_frame':False,'remaining_source_motion_before_extension':True,'insufficient_motion_blocks_frozen_export':True,'moving_tail_pixel_tested':True,'full_voice_normal_speed_real_mp4_tested':True,'export_room_ownership_preserved':True,'entire_script_tts_without_asr_filter':True,'reject_partial_tts_result':True,'explicit_voice_trim_confirmation':True,'fit_full_voice_tempo_button':True,'tts_actual_caption_timing':True,'tts_caption_speed_adjustment':True,'manual_subtitles_preserved':True,'editor_handoff_acknowledged':True,'handoff_errors_visible_at_merge_node':True,'original_cli_owns_browser_project_upload_generate_download':True,'create_to_cli_to_scene_fixture_tested':True,'ui_layout_unchanged':True,'cli_preflight_no_legacy_rpc':True,'cli_local_receipt_no_native_warmup':True,'headed_owned_profile_preflight':True,'wiz_email_required':False,'visible_identity_mismatch_rejected':True,'selected_profile_preserved':True,'time_weighted_clip_speech_allocation':True,'mandatory_clip_speech_confirmation':False,'source_script_unchanged':True,'approximate_word_timing':True,'local_default_video_prompt':True,'optional_video_writer':True,'approved_frame_new_script_motion_fixture_tested':True,'flow_create_without_gemini_fixture_tested':True,'live_flow_video_tested':False,'original_node_cdp_connector':True,'original_send_download_functions_verbatim':True,'node':'22.23.5','playwright_core':'1.62.1','upstream_commit':'af0c748','bulk_frame_review':True,'partial_bulk_review_report':True,'explicit_frame_review_without_ocr':True,'selected_original_frame_handoff':True,'whole_script_before_timing_distribution':True,'continuous_product_script_review':True,'reference_switch_without_receive':True,'ordered_multi_reference':True,'production_five_reference_fixture_tested':True,'native_parallel_and_sequential_fixture_tested':True,'upstream_receive_cleanup_preserved':True,'whole_upstream_workspace_used':True,'working_repo_upload_extended':True,'native_stage_trace':True,'original_timeout_detail_preserved':True,'diagnostic_release_only':False,'trusted_browser_submit':True,'submit_ack_checked':False,'text_only_image_response_reported':False,'image_mode_menu_checked':False,'upstream_receiver_preserved':True,'custom_upload_preview_fixture_tested':True,'offline_gemini_watermark':True,'original_frame_retained':True,'watermark_tool_version':'0.3.2','watermark_tool_windows_executed':False,'gemini_native_headless':True,'extension_optional':True,'native_profile_login_tested':True,'unrelated_browser_closed_during_job_tested':True,'native_receive_without_resend_tested':True,'native_windows_run':False,'live_google_signin_tested':False,'v60_all_role_combinations_tested':True,'v60_actual_node_payload_tested':True,'v52_source_preserved':True,'shared_body_references':True,'nail_reference_byte_packing_tested':True,'close_to_tray':True,'explicit_full_exit':True,'webview_retained_when_hidden':True,'background_throttling_disabled':True,'native_lifecycle_methods_tested':True,'native_windows_run':False,'prompt_template':'UNIVERSAL REFERENCE IMAGE EDIT V6.1','prompt_template_sha256':sha((ROOT/'scripts/prompts/universal_reference_image_edit_v6_1.md').read_bytes()),'version':VERSION,'file':NAME,'bytes':len(data),'sha256':digest,
              'files':manifest['files'],'minimum_patch':manifest['minimum_patch'],
              'embedded_files_verified':True,'launcher_code_unchanged':True,
              'baseline_source_commit':'5b43cca','cumulative_from':'2026.11.04.4662',
              'covers_patch_numbers':[63,96],'all_intermediate_file_updates_covered':True,
              'file_count':len(sources),'model_and_account_data_not_in_payload':True,
              'unified_batch_image_choice':True,'photo_node_flow_muse_choice':True,'settings_local_cleanup':True,'committed_cleanup_snapshot_adoption':True,'smooth_branch_handoff':True,'single_departure_flush':True,'per_room_session_camera':True,'no_permanent_frame_cache':True,'motion_studio_local_preparation':True,'automatic_flow_video_edit':False,'live_motion_edit_tested':False,'automatic_shared_product_references':True,'reopen_inspector_while_waiting':True,'bounded_local_ai_wait':True,'exact_provider_image_url_first':True,'signed_query_resize_blocked':True,'authenticated_original_image_rpc_supported':True,'gemini_code_free_auto_connect':True,'gemini_account_auto_refresh':True,'gemini_browser_transport':True,'gemini_browser_no_sdk_or_cookie_export':True,'original_frame_node_preserved':True,'gemini_extension_login_default':True,'gemini_pair_separate_by_default':True,'latest_receive_attempt_persisted':True,'receive_error_not_masked_by_old_403':True,'one_visible_frame_primary_action':True,'collapsed_frame_advanced_tools':True,'assembly_startup_dependency_guard':True,'unified_frame_entry_points':True,'no_legacy_frame_sender':True,'shared_frame_writer_slot':True,'single_frame_busy_gate':True,'same_request_image_receive':True,'encrypted_per_request_image_pointer':True,'bounded_same_image_download_fallback':True,'durable_frame_signature_v2':True,'legacy_image_import_requires_review':True,'cleared_active_errors_preserved_in_history':True,'unified_whole_node_retry_scope':True,'safe_worker_error_phase_type_status':True,'proved_pre_dispatch_failures_not_unknown':True,'provider_generation_success_claimed':False,'explicit_single_scene_retry':True,'isolated_image_conversation_scope':True,'preserve_abandoned_receipts':True,'receive_completed_scene_image':True,'keep_frame_inspector_open_on_generation':True,'accurate_image_error_label_and_request_id':True,'reference_only_product_name_policy':True,'product_brief_name_removed_from_image_writer':True,'direct_frame_without_text_request':True,'optional_ai_prompt_optimization':True,'pending_writer_history_preserved':True,'persisted_scene_error':True,'local_frame_capture_fallback':True,'native_fallback_tested_with_real_mp4':True,'live_frame_generation_tested':False,'installed_version_shown':True,'downgrade_blocked':True,
              'explicit_taskbar_identity':True,'local_ctrl_wheel_zoom':True,'shared_storyboard_art_direction':True,'sample_frame_identity_anchor':True,'photo_veo_shared_lifecycle':True,'responsive_flow_settings_dialog':True,'batch_real_source_default':True,'batch_shared_settings_accounts':True,'merge_clip_drag_order':True,'assembly_preview_order_button':True,'photo_flow_native_dispatch':True,'no_added_model':True,'startup_count_only_presence':True,'vietnamese_script_workbench':True,'three_variants_single_request':True,'photo_script_node_unchanged':True,'real_gemini_generation_tested':False,'selected_flow_credit_toolbar':True,'read_only_visible_balance_refresh':True,'real_flow_account_checked':False,'compact_manual_save_progress':True,'immutable_workflow_media_reuse':True,'stable_generation_hash_promotion':True,'closed_profile_cache_cleanup':True,'cookie_fingerprint_preserved':True,'website_storage_removed_when_idle':True,'retention_mode':'cookie-fingerprint','cache_args_all_launches':True,'windows_cleanup_run':False,'save_in_workspace_toolbar':True,'manual_durable_save':True,'ctrl_s_in_frames':True,'no_repeat_checkpoint_after_clean_save':True,'native_loading_card':True,'native_windows_run':False,'static_loading_card':True,'native_bounded_sha256':True,'native_binary_compare':True,'incremental_dirty_key_reads':True,'visible_close_error':True,'manual_flow_login_before_capture':True,'saved_account_auth_verification':True,'rejected_pages_not_promoted':True,'manual_google_login_before_capture':True,'gemini_auto_capture_after_native_close':True,'live_google_signin_tested':False,'windows_installer_tested':False}
    (output / 'patch-build.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report))


if __name__ == '__main__':
    main()

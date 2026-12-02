# Motion assembly timeline .231

The Motion assembly preview now uses available approved generated clips at their generated durations. Six finished clips can cover narration from twenty source scenes; missing source-scene slots are not inserted. The independent assembly order, exclusions, head/tail trims, track gain/mute and per-clip gain are saved in `project.merge.assemblyTimeline`. The original scenes, media, script and Agent prompt modules are preserved.

The visual track is arranged contiguously. A selected separate narration track supplies the output duration; otherwise caption end times, then available visual duration, supply the target. Speech/captions retain their own timestamps when pictures are reordered or trimmed. Extra pictures are shown as surplus and excluded from output. Insufficient pictures show the missing seconds and block export until more clips are selected/generated or retained source material is restored. No automatic slowing, freezing or repetition is added.

The dialog contains the player, selected clip controls and a four-track timeline. Drag a clip between two others, or use the list arrows / Alt+Left/Right. Drag either clip edge or edit its start/end to trim within the original media. Track speakers mute/unmute and remember the previous nonzero level. The per-clip slider multiplies the clip-sound track level; narration and background music have independent controls. Caption visibility uses an eye toggle. Preview and final renderer receive the same retained intervals and gains.

This release changes only `app/dist/web-demo/workflow.html` in the verified .230 cumulative payload. Other backend files, the Agent/generation modules and Windows launcher are byte-for-byte preserved. The existing non-Motion assembly remains in place.

Validation:

- `check_motion_assembly_timeline.py`: real Chromium drag reorder; numeric and pointer head/tail trim; restored source length; mute/unmute memory; per-track and per-clip levels; caption toggle; missing-duration guard/recovery; close/reopen persistence; reorder from the node without retiming narration; actual 720p H264/AAC output, continuous 14.5-second voice over multiple clips from a 6/20 fixture.
- `check_motion_node_agent_prompt.py`: unchanged exact prompt, reference roles, settings and generation behavior.
- `check_merge_order.py`: existing non-Motion drag/keyboard order, saved captions, voice offsets and undo.
- All embedded JS compiles; installer payload CRC/hashes and unchanged baseline files verified.
- The older `check_final_assembly_export_ui.py` fails its 5.117-second assertion on both untouched HEAD and this change. This baseline failure is recorded rather than presented as a passing suite.
- The Windows installer has not been executed on this Linux build machine; live Google generation is unnecessary for an assembly-only UI change and was not run.

Build: `PYTHONPATH=/path/to/dnfile python veo-node-v46/scripts/windows-installer/build_motion_assembly_timeline_patch.py`.

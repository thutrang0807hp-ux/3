# Motion Studio · separate branch

Name agreed with user: **Motion Studio**. Current status: .208 adds automatic source-video editing through the original GFlow 0.108 `video edit` CLI, shared Flow account/ledger/gate and automatic result import. Current script words are bound into the edit prompt. See motion-auto-flow-20261130.md for limits, tests and live-verification status. The original .129 manual handoff remains available.

Keep sample-video recreation and photo-to-video intact. Reuse scene analysis, shared Settings accounts, durable receipts, version import, merge/export and media storage rather than duplicating those implementations.

Proposed sequence: source video → scene analysis → role-specific references → approved character/wardrobe/product reference set → source-clip editing → merge/export. Reference-set views may include front, side or back only where supplied or explicitly generated/reviewed; generated unseen sides are estimates, not verified 360-degree product truth. Keep product images separate from character/wardrobe images and preserve their attachment roles.

Each scene requires a cut source clip and selected reference image bytes, a bilingual edit instruction, a clear replace/retain scope, and ownership tied to room, scene and request. Stage clips locally, verify actual uploaded attachment roles before submit, persist intent before sending and never resend an ambiguous job automatically. No Wan or Depth model is required for this design.

Historical blocker through .207: the SceneForge GFlow 0.98 adapter took a single start image and did not expose source-video editing. Upstream 0.108 now provides local-video editing with up to five reference images; .208 uses it in an isolated runtime. The official Omni API examples document video editing, but API credentials/billing cannot be substituted silently for browser-session Flow credits. Confirm and implement the actual browser Flow editing transport before exposing a working Generate button.

Existing app does not have access to the user's live Flow session in this workspace. No claim about TobyFlow internals or exact motion fidelity is made.

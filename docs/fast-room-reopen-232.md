# .232: avoid redundant media I/O when reopening saved rooms

Saved workflow startup previously scheduled a complete project save even without an edit. The shell then read the source file again and the seeded-room handshake saved/rebuilt the project a second time. Leaving an unchanged room also unconditionally wrote its project/media record. A room with many generated videos therefore repeated work unrelated to opening it.

Restored startup now records its clean saved version. A lightweight `getOpenState` identifies the already-loaded room without cloning scene history. For that exact seeded non-photo room, the shell omits the redundant source read; cold/unseeded/template opens retain their original path. An unchanged handshake publishes the room summary without rebuilding the canvas or saving media. Renames/product metadata changes still save; departures flush dirty edits and propagate save failures.

No asset, scene, clip or timeline is removed. No new lazy-media placeholder or storage schema is introduced. This targets redundant work; it does not guarantee instant cold loads on all disks or repair a damaged database.

The shell is recovered from the verified published .231 payload before applying the small reopen module. An assertion ensures every other shipped shell byte is preserved, including previously published Motion intake fixes absent from the older source checkout. Generation/prompt modules and the .231 timeline remain unchanged.

Validation: Chromium fixture with 31 stored media blobs (~38 MB) reloads with zero project writes, retains all assets, performs no canvas rebuild for an unchanged handshake, saves metadata edits and flushes dirty changes. Shell fixture performs zero source-file reads for an exact loaded room and retains reads for cold/wrong/unseeded rooms. `check_navigation_loading.py` covers tab switching, late frame completion, targeted room reads and opening scene details without a canvas rebuild. Embedded scripts compile and packaged payload CRC/SHA-256 are checked. Windows execution and live Google generation are not tested on this Linux host.

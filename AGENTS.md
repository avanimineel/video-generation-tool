# DaVinci Resolve Companion — Multi-Agent Guidelines

Welcome to the **DaVinci Resolve AI Editing Companion** project directory.

## Core Operational Directives

1. **Light Theme Design System**:
   * Maintain the clean, modern light-theme UI tokens across all React components (`bg-white`, `border-neutral-200`, `text-neutral-900`, neutral hover states).
   * Ensure sidebar columns retain their collapsible behavior and toggle state.

2. **Media Search Priority Order**:
   * Media provider orchestration strictly follows:
     1. **Pexels**
     2. **Pixabay**
     3. **Wikimedia Commons** (only as a fallback when commercial stock sources return 0 items)
   * Never re-order Wikimedia ahead of Pexels or Pixabay.

3. **Subtitles & Acoustic Syllable Sync**:
   * All caption segments must be acoustically aligned with audio bursts.
   * Hindi-to-English translations must be coherent, context-aware, and natural. Avoid fragmented chops or literal non-idiomatic translations.
   * Karaoke word highlights require per-word timing arrays in `captions.json`.
   * **Caption transcription (required context):** Read `.agents/skills/caption-transcription/SKILL.md` and the always-on rule `.cursor/rules/caption-transcription.mdc` before changing Whisper, translation, NLLB, Join sentences, Redo captions, or Save mapping. Hindi uses Gemini when a key exists; NLLB is the fallback. The same video reuses its saved captions. An accepted line is also stored for a later training run. Model weights are not changed inside the caption pass.

4. **Shot Direction, Cast, and Overlay**:
   * Read `.agents/skills/shot-direction/SKILL.md`, `.agents/skills/story-looks/SKILL.md`, `.cursor/rules/shot-direction.mdc`, and `.cursor/rules/story-looks.mdc` before changing look stills, animation, the character bible, or overlay placement. Each of the 13 looks has an on-demand **1-Pager Look Bible** at `.agents/skills/story-looks/references/<look_id>.md` (also exposed via MCP as `pipeline://looks/<look_id>/one-pager` and `get_look_spec(..., include_one_pager=true)`), with **zero-click Notion auto-pull before every video run, live `Director Notes` prompt injection, and two-way sync for all 13 Look Cards + 4 Core Studio Skills** via `knowledge_sync.py`, `/api/knowledge/*`, Studio Keys UI, and MCP tools `update_look_one_pager` & `sync_notion_look_bibles`.
   * Choose look offers thirteen looks: paper cut, flat vector, kinetic captions, whiteboard, stock documentary, 3D clay, anime, comic, collage, infographic, cinematic, watercolor, and Y2K scrapbook (mixed-media cutouts, torn zine scraps, tape, stickers, and choppy 10 fps `y2k_zine` Remotion stop-motion). Each picture look uses the same story, mapped cast, still, and animation. Only the drawing style changes. The still, the animation, the cast picture, and the stock review all send `look_brief` for the selected look: locked palette, turnaround, light, camera, reject check, and motion.
   * The animation prompt carries at least the same story, mapped cast, and On this line detail as the still prompt. Who, Does, Move, and When create the animation.
   * Names that mean the same people share one look and one age. Daughters keep the girls' drawn age when the story gave it.
   * **Universal 4-Gate Vision QA & Prompt Hygiene (ALL 13 Looks):** `picture_reject_reason()` checks `letters`, `grid`, `wrong_look`, AND `wrong_subject` (`subject`, `action`, `spoken`) so degraded free-Flux generic headshots are rejected and queued into `nano_banana_queue.json` for Nano Banana (Ultra) rescue. `build_visual_lock` enforces text-free prop designs, `direct_scene_prompt` enforces action-first medium/full framing with props, and `make_scene` invalidates stale prompts via `prompt_look` whenever the look changes.
   * **Face-Safe 4-Mode Overlay Placement**: Every scene overlay must respect `speaker_head_band` and Reels/Shorts/TikTok safe zones (`y: 8%–79%`, `x: 6%–84%`) across preview (`VideoViewer` + `LookEffect`) and FFmpeg export (`paint_look_effect`). In `split_50_50` mode, always reframe the speaker video into the bottom `50%` using `split_speaker_focus_y(head_band)` so the top scene never covers the speaker's head/eyes. In `floating_card` mode, strictly clear `head_top` (above) or `head_bottom` (below). Never paint a non-cutaway overlay over the speaker's face.

5. **Resilient AI Visuals, Ultra Claude Routing, Nano Banana Fallback & Quota Handling**:
   * **Future Implementation Roadmap (VEED.io Parity & 9-Agent MCP Plan):** Saved in `docs/roadmap/VEED_PARITY_PRD_AND_MCP_PLAN.md` (and exposed over MCP as `pipeline://roadmap/veed-parity`). Reference it by Phase (`Phase 1`..`Phase 4`) or Requirement ID (`FR-01`..`FR-12`) to start any future wave.
   * **Canonical Fallback Policy & Shared MCP Server (`fallback_policy.py` / `mcp_server.py`):** All 13 Story Looks, the 6-stage Fallback & Universal Last-Resort Override Matrix (`STILL_EXHAUSTED_FALLBACK`: `stock_styled` for `y2k_scrapbook`/`collage`/`cinematic`, `look_card` for all other generated looks, or `speaker_punch`), 4-Gate Vision QA, Face-Safe Overlay Planner, Remotion Motion Cards, and Nano Banana queue tools are exposed to ANY AI agent over both **Stdio MCP** (`mcp/video_pipeline_mcp.py`, configs in `.mcp.json`, `.cursor/mcp.json`, `.agents/mcp_config.json`) and **Streamable HTTP MCP** (`POST /mcp` on `:8003`).
   * **Ultra Claude Creative Routing (`editorial_planner.agy_json` / `ultra_json`):** Creative text/JSON stages automatically route through the authenticated local Antigravity CLI (`agy`) under Google AI Ultra: `claude-opus-5-5-medium` for `story_plan`, `claude-sonnet-5-5-medium` for `build_visual_lock` & `direct_scene_prompt`, `claude-sonnet-5-5-low` for Remotion `write_motion`, and `claude-sonnet-5-5-high` for Studio film design/remix. A per-family circuit breaker automatically fails over to Ultra's separate Gemini pool (`gemini-4-neon-medium`) and then direct HTTP `gemini_json` (`gemini-2.5-flash`). Vision QA stays on direct HTTP `gemini_json`. Never pass `GEMINI_API_KEY` into `agy` subprocesses (BYOK disables third-party Claude models).
   * Cloud image diffusion models (`gemini-3.1-flash-image`) may encounter `429 RESOURCE_EXHAUSTED` on Free Tier keys, and free Flux can slow down or fail vision QA.
   * When free Flux slows down, fails, or is rejected by vision QA, the pipeline automatically attempts Nano Banana API rescue (`nano_banana_still`) and exports any remaining unfinished/rejected scenes to `backend/projects/<project_id>/nano_banana_queue.json` (and `GET /api/projects/{project_id}/nano-banana-queue`). Read `.agents/skills/nano-banana-finish/SKILL.md` to finish queued scenes with Nano Banana (Ultra) + Remotion animations cleanly.
   * In `google_ai.py`, always maintain the procedural graphic generator fallback (`create_procedural_graphic`) using PIL TrueType fonts. Never allow unhandled exceptions or 500 error banners to surface to the user.

6. **Sandbox & Network Rules**:
   * When launching backend servers, unit tests, or scripts that make external network requests (Pexels, Pixabay, Google AI API, or DNS lookups), always run with `BypassSandbox: true` to avoid macOS `[Errno 8] nodename nor servname provided, or not known`.

7. **FFmpeg & Export Standards**:
   * Use hardware-accelerated Apple VideoToolbox (`h264_videotoolbox`) whenever available on macOS.
   * All visible timeline elements (subtitles, 50/50 vertical split B-roll, AI graphics, dynamic cards) must be properly composited into the exported MP4.

## Quick Commands

* **Start both Backend and Frontend**: `./start_companion.sh`
* **Start Backend**: `cd backend && python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8002 --reload`
* **Start Frontend**: `cd frontend && npm run dev`
* **Build Frontend**: `cd frontend && npm run build`
* **Test Media Search**: `python3 backend/tests/test_media_acquisition.py`
* **Test captions**: `.venv/bin/python -m pytest backend/tests/test_translation_mapping.py backend/tests/test_local_translation.py backend/tests/test_auto_produce_mode.py backend/tests/test_caption_mappings.py backend/tests/test_automatic_caption_policy.py backend/tests/test_project_domain.py -q`

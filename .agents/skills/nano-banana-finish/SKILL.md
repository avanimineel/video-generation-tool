---
name: nano-banana-finish
description: >-
  Complete any remaining unfinished or rejected story scenes using Nano Banana (Ultra)
  stills and Remotion look-styled animations, then place them with face-safe layouts.
  Use whenever free Flux slows down, hits rate limits, or fails vision QA on a story.
---

# Nano Banana Story Finish Pipeline

This skill completes any unfinished or rejected scenes on a project's active story using Antigravity's built-in **`image-generator` (Nano Banana)** + the app's **Remotion** renderer and **face-safe 4-mode overlay** placement.

## Automatic Pipeline Fallback & Last-Resort Matrix

1. **Inside `look_models._still()` (Automatic — Zero Manual Prompting):**
   `Gemini Image API (429 breaker) -> Cloudflare Flux-2-dev (429 breaker) -> Headless Ultra Nano Banana (_agy_nano_banana_still via agy, 503 breaker, BEFORE free Flux) -> Free Pollinations Flux (strictly gated by 4-Gate Vision QA) -> Last-Resort Override`.
2. **Last-Resort Override (`STILL_EXHAUSTED_FALLBACK`):**
   If Gemini, Cloudflare, Ultra Nano Banana (`503`), and Free Flux all fail, `compare_tracks.make_picture()` automatically applies `stock_styled` (for `y2k_scrapbook`, `collage`, `cinematic`) or `look_card` (`render_look_fallback_still()` + Remotion, `still_model="fallback_card"`), while keeping those beats listed in `nano_banana_queue.json` so they can be upgraded to full AI stills anytime capacity returns (via this skill or via the `video-generation-pipeline` MCP tools `get_nano_banana_queue`, `generate_nano_banana_still`, `apply_scene_stills`).

## When to Run
- A story run finishes with `needs_attention` or missing scenes because free Flux slowed down, timed out, or got rejected by vision QA.
- A `backend/projects/<project_id>/nano_banana_queue.json` manifest exists (automatically written at the end of `produce_scenes()`).
- The user asks to finish remaining stills or animations with Nano Banana (Ultra).

## Step-by-Step Procedure

1. **Inspect the pending queue** (read `nano_banana_queue.json` or run `pending_nano_banana_scenes(state)`):
   ```bash
   cd /data/developer/oonex/video-generation-tool && PYTHONPATH=backend .venv/bin/python -c "
   import json
   from app.services.project_manager import project_manager
   from app.services.nano_banana_pipeline import pending_nano_banana_scenes, export_nano_banana_queue
   state = project_manager.get_project('<PROJECT_ID>')
   export_nano_banana_queue(state)
   print(json.dumps(pending_nano_banana_scenes(state), indent=2))
   "
   ```
2. **Generate missing stills with `image-generator` (Nano Banana):**
   - For each scene where `needs_still` is `true`, invoke the built-in `image-generator` subagent **1–2 scenes at a time** (avoid firing 5+ concurrent Nano Banana requests to prevent HTTP `503` capacity spikes).
   - Always pass:
     - the scene's `reference_image` (if non-empty) so the character, medium, and palette match existing scenes on the story,
     - the exact `look` and `style_dna`,
     - the scene's concise positive `prompt`,
     - explicit `9:16` vertical aspect ratio and **STRICTLY NO text, NO letters, NO numbers, NO watermarks**.
   - Visually inspect each returned image via `read_file` to verify clean look consistency and zero stray text.
3. **Attach stills, render Remotion animations, and apply face-safe overlays:**
   ```bash
   cd /data/developer/oonex/video-generation-tool && PYTHONPATH=backend .venv/bin/python -c "
   from app.services.project_manager import project_manager
   from app.services.nano_banana_pipeline import apply_nano_banana_results
   state = project_manager.get_project('<PROJECT_ID>')
   res = apply_nano_banana_results(state, { <INDEX>: '<GENERATED_IMAGE_PATH>', ... }, render_moves=True)
   project_manager.save_project(state)
   print(res)
   "
   ```
   - `apply_nano_banana_results()` automatically:
     - copies each Nano Banana still into the story's versioned asset stem,
     - clears any rejected preview warning,
     - renders full-frame `1080×1920` look-styled **Remotion** animations (`make_move`) for every scene missing an animation,
     - places all scenes with **face-safe 4-mode industry overlay layouts** (`place_made_scenes`, including true face-centered `split_50_50`),
     - stamps the story version status (`complete`) and clears `nano_banana_queue.json`.
4. **Verify live via API:** Confirm `GET http://127.0.0.1:8003/api/projects/<PROJECT_ID>` reports `remaining == 0`, `status == "complete"`, and `HTTP 200` on every scene's `move_url`.

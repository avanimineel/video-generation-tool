# Look Bible: Stock Documentary (`stock` / `stock_scene`)

## 1. Identity & Best-Fit Use Cases
- **Core Idea:** Real, un-restyle documentary photographs and footage sourced strictly in studio priority order (**Pexels → Pixabay → Wikimedia Commons**), scored by Vision QA for contextual action match.
- **Best For:** Real estate, finance/markets, sports, news commentary, business case studies, travel, and evidence-backed documentary shorts.
- **Avoid For:** Abstract fictional characters or surreal visual metaphors that don't exist in real photography.

## 2. Best Web Implementation References
- **Study-Only Benchmarks:** Vox documentary archival B-roll pacing, Johnny Harris contextual evidence cuts, modern "Hormozi 2.0" gritty documentary inserts.
- **Keepable License Sources (Strict Priority Order):** 1. **Pexels** → 2. **Pixabay** → 3. **Wikimedia Commons** (strictly last; never reorder Wikimedia ahead of Pexels/Pixabay; never scrape into a training set).

## 3. Visual Recipe
- **Locked Palette:** Natural documentary color of the real photograph/clip — no cartoon restyle.
- **100%-Positive Style DNA:** `Candid natural documentary photograph of real people and everyday objects, authentic natural daylight, clear focus on the action, clean 9:16 vertical composition.`
- **Query & Framing Rules:** Use concise `<= 85`-char concrete photographic queries (2–5 real-world nouns/actions, e.g., `"city skyline timelapse"`, `"cash register receipt hands"`). Crop cleanly to 9:16 centered on `focusX/focusY`.

## 4. Motion & Audio Recipe (Remotion + SFX)
- **Remotion Preset:** `cadenceFps: 30` · `reveal: "fade"` · `frameStyle: "clean"` · `bg: "#111111"` · `tiltDeg: 0.0`.
- **One Move Per Shot:** Slow documentary Ken Burns push/pan (`1.0 → 1.07`) matching `On this line` direction (`panX`/`panY`), ease-out then hold.
- **SFX Pairing:** Subtle camera shutter, low film whoosh, or ambient room-tone crossfade.

## 5. Overlay Placement & Safe-Zone Behavior
- **Tokens:** `border: "#FFFFFF"`, `radius: 16`, `prefer_full: true`.
- **Default Rhythm:** Full-bleed `full_cutaway` on opening hooks and proof moments, alternating with `split_50_50` and `floating_card` so speaker credibility stays anchored.

## 6. 4-Gate Vision QA Rubric
- **Pass ✅:** Crisp real photograph or clip clearly showing the concrete real-world object, location, or action spoken on that line; zero watermarks.
- **Reject ❌:** Generated cartoons/illustrations, stock watermarked previews, unrelated generic corporate handshakes, or images that miss the spoken action.

## 7. Fallback & Last-Resort Behavior
- **Search Chain:** Pexels → Pixabay → Wikimedia Commons → Google Gemini Image API / Ultra Nano Banana (only if all 3 stock libraries return 0 usable items).
- **Last-Resort Default (`STILL_EXHAUSTED_FALLBACK=look_card`):** Minimal dark documentary slate `#111111` title card with clean white rule, animated with `fade`, queued in `nano_banana_queue.json`.

## 8. Quick Decision Scorecard
| Audience Vibe | Visual Energy | AI Reliability | Fallback Resilience | Best Platforms |
| --- | --- | --- | --- | --- |
| Credible · Grounded · Real | Steady (30 fps) | Very High (Pexels + Pixabay APIs) | Very High | YouTube · LinkedIn · Reels · Shorts |

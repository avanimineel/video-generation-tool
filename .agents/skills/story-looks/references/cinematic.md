# Look Bible: Cinematic (`cinematic` / `cinematic_scene`)

## 1. Identity & Best-Fit Use Cases
- **Core Idea:** Photorealistic 35mm cinema still with warm golden key lighting, deep slate-navy shadows, shallow depth of field, and atmospheric vignette framing.
- **Best For:** Luxury/brand storytelling, high-stakes business & founder stories, dramatic real-estate/lifestyle hooks, emotional testimonials, "Hormozi 2.0" premium B-roll.
- **Avoid For:** Quirky comedy, lighthearted cartoons, or whiteboard step-by-step math tutorials.

## 2. Best Web Implementation References
- **Study-Only Benchmarks** *(study lighting/framing ONLY — NEVER upload stills to generative models)*: ShotDeck (chiaroscuro warm-key / cool-shadow ratios), FilmGrab (35mm lens depth & eye-level staging).
- **Keepable License Sources:** Pexels & Wikimedia Commons high-resolution natural-light photography (also powers `stock_styled` cinematic grading fallback).

## 3. Visual Recipe
- **Locked Palette (60 / 30 / 10):** 60% Deep Shadow Navy `#1C2430` · 30% Warm Key Gold `#C4A574` + Natural Photoreal Skin · 10% Soft Highlight Cream `#E8E2D6`.
- **100%-Positive Style DNA:** `Cinematic film still with rich warm key lighting (#C4A574), deep navy shadows (#1C2430), shallow depth of field, eye-level 35mm lens composition, expressive natural atmosphere, 9:16 vertical.`
- **Turnaround & Framing:** Photoreal human characters keep consistent age, face, and wardrobe across scenes. Eye-level or slight low-angle 35mm medium shot showing atmospheric environment & hands — never a flat studio passport headshot.

## 4. Motion & Audio Recipe (Remotion + SFX)
- **Remotion Preset:** `cadenceFps: 24` (true cinema cadence) · `reveal: "fade"` · `frameStyle: "vignette"` (radial film vignette) · `bg: "#1C2430"` · `tiltDeg: 0.0`.
- **One Move Per Shot:** Slow, deliberate cinema dolly push (`1.0 → 1.07`) with subtle `panX`/`panY` drift; never jittery or cartoonish.
- **SFX Pairing:** Deep subtle sub-riser, soft atmospheric whoosh, or warm piano/pad swell.

## 5. Overlay Placement & Safe-Zone Behavior
- **Tokens:** `border: "#C4A574"`, `radius: 14`, `prefer_full: true`.
- **Default Rhythm:** `full_cutaway` on opening hook and atmospheric story beats, alternating with `split_50_50` and `floating_card` (gold `#C4A574` border) for speaker continuity.

## 6. 4-Gate Vision QA Rubric
- **Pass ✅:** Photoreal 35mm film aesthetic, warm key / deep shadow lighting, shallow depth of field, depicts the exact story action/setting, zero text or watermarks.
- **Reject ❌:** Cartoons, anime, flat vectors, paper cutouts, oversaturated neon graphics, multi-panel grids, generic stock smiles staring at camera, or visible captions.

## 7. Fallback & Last-Resort Behavior
- **Still Chain:** Gemini Image API → Cloudflare Flux-2-dev → Headless Ultra Nano Banana → Free Flux (4-Gate QA).
- **Last-Resort Default (`STILL_EXHAUSTED_FALLBACK=stock_styled`):** Automatically fetches a high-res Pexels/Pixabay real photo (`photo_only=True`, concise `<= 85`-char query) and applies `stylize_stock_for_look(..., look="cinematic")` (35mm contrast/desaturated warm film grade) → animated at 24 fps with `vignette` fade! Falls back to dark `#1C2430` / `#C4A574` title `look_card` if stock returns 0 hits.

## 8. Quick Decision Scorecard
| Audience Vibe | Visual Energy | AI Reliability | Fallback Resilience | Best Platforms |
| --- | --- | --- | --- | --- |
| Premium · Moody · Film-Grade | Smooth-Controlled (24 fps) | High | Very High (`stock_styled` 35mm grade) | YouTube · Reels · LinkedIn · Brand Films |

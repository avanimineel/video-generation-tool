# Look Bible: Y2K Scrapbook (`y2k_scrapbook` / `y2k_scrapbook_scene`)

## 1. Identity & Best-Fit Use Cases
- **Core Idea:** Energetic early-2000s mixed-media zine collage combining glossy photographic/magazine cutouts with crisp white die-cut sticker borders, ripped neon paper scraps, translucent masking tape, holographic chrome 4-point stars, and choppy 10 fps stop-motion energy.
- **Best For:** Lifestyle & house-rules stories, fashion/pop-culture, creator vlogs, Gen-Z/millennial hooks, comedy lists, energetic educational reels, fitness & sports edits.
- **Avoid For:** Somber medical/legal notices, ultra-corporate enterprise decks, or slow minimalist meditation content.

## 2. Best Web Implementation References
- **Study-Only Benchmarks:** Viral Instagram Reels / TikTok Y2K mixed-media collage editors (8–12 fps `Posterize Time` stop-motion cutouts, white die-cut sticker outlines, ripped magazine edges, scotch/chrome tape corners, halftone xerox textures, neon ransom-strip callouts). *(Behance/Dribbble/Pinterest are study-only — never upload stills to AI training.)*
- **Keepable License Sources:** Wikimedia Commons & Openverse vintage halftone scans, graph-paper ephemera, and cut-paper textures; Pexels/Pixabay real photos transformed automatically via `stylize_stock_for_look(..., look="y2k_scrapbook")`.

## 3. Visual Recipe
- **Locked Palette (60 / 30 / 10):** 60% Textured Off-White Graph Paper `#F3EFE6` + Die-Cut Sticker White `#FFFFFF` · 25% Marker Ink `#141418` + Holographic Chrome Silver `#D9DEE8` · 15% Neon Pop Triads — Cyber Pink `#FF3EA5`, Acid Lime `#C8FF00`, Electric Cyan `#00D4FF`.
- **100%-Positive Style DNA:** `Y2K mixed-media scrapbook zine collage on textured off-white graph-paper ground (#F3EFE6), bold cut-out characters and props with crisp white sticker borders (#FFFFFF), ripped glossy magazine edges, translucent masking tape strips, holographic chrome 4-point star stickers (#D9DEE8), cyber pink (#FF3EA5), acid lime (#C8FF00), and electric cyan (#00D4FF) marker doodle accents, tactile layered paper drop shadows, energetic handmade 2000s zine aesthetic, 9:16 vertical.`
- **Turnaround & Framing:** Glossy magazine photo-cutouts or bold zine cutouts with thick white sticker borders and crisp offset drop shadow. Medium/full action shot depicting real props & setting (shoes, plates, dollhouse, cloche) — NEVER a smooth generic anime/doll portrait headshot. Keep props strictly text-free.

## 4. Motion & Audio Recipe (Remotion `y2k_zine` 4-Layer Engine + SFX)
- **Remotion Preset:** `cadenceFps: 10` (choppy handmade stop-motion) · `reveal: "sticker_slap"` · `frameStyle: "y2k_zine"` · `bg: "#F3EFE6"` · `tiltDeg: 2.2`.
- **4-Layer Staggered Choreography (`remotion/src/ShortForm.tsx`):**
  1. Shifting graph-paper zine background (`±2px` per stepped frame).
  2. **Layer 1 (Frames 0–4):** Ripped cyber-pink & acid-lime torn backing paper slams in (`scale 1.14 → 1.0`, `-3.2°`).
  3. **Layer 2 (Frames 2–8):** Thick white die-cut cutout card slaps down (`sticker_slap` overshoot `1.18 → 0.97 → 1.0`, tilt snap `-4.5° → +0.8°`, ongoing 10 fps paper boil jitter).
  4. **Layer 3 (Frames 4–10):** Staggered translucent chrome & pink masking tape strips slap across top corners.
  5. **Layer 4 (`cueFrame`):** Electric-cyan hand-drawn marker swoop draws on (`strokeDashoffset`) + 3 chrome/lime/pink/cyan 4-point sparkles pop in!
- **SFX Pairing:** Paper rip on entrance, crisp sticker slap / pop on cutout landing, subtle marker squeak or sparkle chime at `cueAtPct`.

## 5. Overlay Placement & Safe-Zone Behavior
- **Tokens:** `border: "#FF3EA5"` (cyber pink seam/frame), `radius: 8`, `prefer_full: false`.
- **Default Rhythm:** `split_50_50` on opening hooks & primary story beats (with speaker reframed cleanly into bottom 50% via `split_speaker_focus_y`); `floating_card` (`radius: 8`, `#FF3EA5` border) on fast punchlines & outros; `full_cutaway` on hero spreads. *(Legacy retired `scrapbook` stays separate and untouched.)*

## 6. 4-Gate Vision QA Rubric
- **Pass ✅:** Unmistakable Y2K mixed-media cutout aesthetic (white die-cut sticker outlines, ripped paper scraps, tape/chrome stars, graph-paper/zine ground) depicting the exact named props/action, zero stray text captions.
- **Reject ❌:** Generic smooth anime/doll headshot portraits staring at camera *(common free-Flux failure mode!)*, plain single cartoons, clean corporate flat vectors, plain un-cut photos without collage treatment, multi-panel grids, or readable caption text.

## 7. Fallback & Last-Resort Behavior
- **Still Chain:** Gemini Image API → Cloudflare Flux-2-dev → Headless Ultra Nano Banana (`_agy_nano_banana_still`, `503` breaker) → Free Flux (strictly 4-Gate QA).
- **Last-Resort Default (`STILL_EXHAUSTED_FALLBACK=stock_styled`):** Fetches a crisp real Pexels/Pixabay photo (`photo_only=True`, concise `<= 85`-char query) and composites it via `stylize_stock_for_look(..., look="y2k_scrapbook")` into a `1080×1920` glossy magazine photo cutout with graph paper, halftone dots, ripped pink/lime backing, white die-cut border, serrated translucent tape, and 4-point stars → animated in 4-layer 10 fps `y2k_zine`! If stock returns 0 hits, falls back to bold `84px` neon ransom-strip `look_card` (`render_look_fallback_still`, queued in `nano_banana_queue.json`).

## 8. Quick Decision Scorecard
| Audience Vibe | Visual Energy | AI Reliability | Fallback Resilience | Best Platforms |
| --- | --- | --- | --- | --- |
| Viral · Trendy · Tactile-Playful | Very High (10 fps choppy) | High (Cloudflare Flux-2-dev / Nano Banana) | Very High (`stock_styled` magazine cutouts) | Reels · TikTok · Shorts · Lifestyle/Creator |

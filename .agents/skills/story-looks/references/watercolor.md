# Look Bible: Watercolor (`watercolor` / `watercolor_scene`)

## 1. Identity & Best-Fit Use Cases
- **Core Idea:** Soft hand-painted watercolor illustration on warm textured cotton paper with translucent pigment washes, organic edges, and gentle sepia ink accents.
- **Best For:** Poetry, mindfulness, parenting, gentle life lessons, health/self-care, memoirs, nostalgic travel, and heartwarming book essays.
- **Avoid For:** High-aggression sales hooks, tech/SaaS dashboards, or edgy streetwear/pop-culture edits.

## 2. Best Web Implementation References
- **Study-Only Benchmarks:** Editorial watercolor book illustrations (*The New Yorker* / *Kinfolk* soft wash sensibility), gentle ink-bleed organic motion transitions.
- **Keepable License Sources:** Wikimedia Commons & Openverse public-domain watercolor scans and cold-press cotton paper textures (license-checked).

## 3. Visual Recipe
- **Locked Palette (60 / 30 / 10):** 60% Warm Cotton Paper `#F6F1E7` · 30% Muted Wash Blue `#7FA3B5` + Warm Ochre `#C4A15A` + Sepia Ink `#4A4038` · 10% Dusty Rose `#C9847A`.
- **100%-Positive Style DNA:** `Soft hand-painted watercolor illustration on warm textured cotton paper (#F6F1E7), translucent washes of muted blue (#7FA3B5), dusty rose (#C9847A), warm ochre (#C4A15A), and gentle sepia ink (#4A4038), 9:16 vertical.`
- **Turnaround & Framing:** Soft painted head & body figures with consistent wash palette and delicate ink details. Gentle breathing room around subject (soft vignetted paper edges); action-focused medium/full scene; text-free props only.

## 4. Motion & Audio Recipe (Remotion + SFX)
- **Remotion Preset:** `cadenceFps: 30` · `reveal: "fade"` · `frameStyle: "soft_wash"` (inset warm cotton-paper wash feathering) · `bg: "#F6F1E7"` · `tiltDeg: 0.5`.
- **One Move Per Shot:** Ultra-gentle fade-in + slow floating drift (`1.0 → 1.05`, tiny `0.5°` breath) — never abrupt snaps or aggressive zooms.
- **SFX Pairing:** Soft brush/paper whisper, gentle acoustic chime, or warm ambient swell.

## 5. Overlay Placement & Safe-Zone Behavior
- **Tokens:** `border: "#8C7D6B"`, `radius: 20`, `prefer_full: false`.
- **Default Rhythm:** `split_50_50` on gentle opening hooks; soft rounded `floating_card` (`radius: 20`, warm sepia border) on reflective lines; `full_cutaway` on poetic landscapes/metaphors.

## 6. 4-Gate Vision QA Rubric
- **Pass ✅:** Translucent hand-painted watercolor pigment washes, visible cotton paper grain, soft organic edges, depicts the exact scene action/props, zero text.
- **Reject ❌:** Hard-edged digital vectors, photoreal photographs, sharp paper-cutout drop shadows, neon colors, multi-panel grids, generic headshots, or readable letters.

## 7. Fallback & Last-Resort Behavior
- **Still Chain:** Gemini Image API → Cloudflare Flux-2-dev → Headless Ultra Nano Banana → Free Flux (4-Gate QA).
- **Last-Resort Default (`STILL_EXHAUSTED_FALLBACK=look_card`):** Soft `#F6F1E7` cotton-paper editorial card with `#8C7D6B` sepia accent frame animated at 30 fps `soft_wash` fade, queued in `nano_banana_queue.json`.

## 8. Quick Decision Scorecard
| Audience Vibe | Visual Energy | AI Reliability | Fallback Resilience | Best Platforms |
| --- | --- | --- | --- | --- |
| Serene · Artistic · Heartfelt | Gentle (30 fps) | High (Nano Banana / Flux-2-dev) | High (`look_card`) | Reels · Shorts · Wellness · BookTok |

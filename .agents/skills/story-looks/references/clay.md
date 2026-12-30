# Look Bible: 3D Clay (`clay` / `clay_scene`)

## 1. Identity & Best-Fit Use Cases
- **Core Idea:** Soft handcrafted plasticine/clay miniature diorama with rounded tactile forms, gentle upper-left studio lighting, and charming stop-motion warmth.
- **Best For:** Playful explainers, fitness & habit stories, consumer apps, family/kids education, charming character-led metaphors.
- **Avoid For:** Serious legal/medical disclaimers, dark financial thrillers, or dense data charts.

## 2. Best Web Implementation References
- **Study-Only Benchmarks:** Aardman Animations (*Wallace & Gromit*, *Shaun the Sheep*) tactile fingerprint realism & soft miniature key lighting, modern 3D claymorphism icon sets.
- **Keepable License Sources:** Internet Archive & Wikimedia Commons public-domain stop-motion clay films (license-checked per item).

## 3. Visual Recipe
- **Locked Palette (60 / 30 / 10):** 60% Warm Sand Ground `#E8D7C3` · 30% Clay Peach `#E2A07A` + Clay Slate Blue `#7BA3B5` · 10% Shadow Clay `#8C6A55` + Deep Ink `#3D2F28`.
- **100%-Positive Style DNA:** `Soft handcrafted 3D clay diorama miniature on warm sand ground (#E8D7C3), rounded matte clay figures in peach (#E2A07A) and slate blue (#7BA3B5), gentle studio light from upper left, soft shadows, 9:16 vertical.`
- **Turnaround & Framing:** Rounded clay head and body with consistent clay color, proportions, and miniature props on a tabletop diorama stage. Full/medium shot showing tactile action; text-free props only.

## 4. Motion & Audio Recipe (Remotion + SFX)
- **Remotion Preset:** `cadenceFps: 24` (cinematic stop-motion smoothness) · `reveal: "pop"` · `frameStyle: "soft_shadow"` · `bg: "#E8D7C3"` · `tiltDeg: 0.8`.
- **One Move Per Shot:** Gentle squash-inspired scale pop (`0.95 → 1.06`) with tiny follow-through tilt (`0.8°`) and soft miniature depth push.
- **SFX Pairing:** Soft rubbery pop, tactile clay thud, or warm marimba pluck.

## 5. Overlay Placement & Safe-Zone Behavior
- **Tokens:** `border: "#8C6A55"`, `radius: 22`, `prefer_full: false`.
- **Default Rhythm:** `split_50_50` on hooks and character beats; rounded `floating_card` (`radius: 22`) on short transitions; `full_cutaway` on panoramic diorama metaphors.

## 6. 4-Gate Vision QA Rubric
- **Pass ✅:** Unmistakable matte plasticine/clay sculpted texture, rounded proportions, gentle studio miniature shadow, clearly depicts the scene action, zero text.
- **Reject ❌:** Flat 2D vectors, paper cutouts, photoreal human faces, glossy plastic 3D anime dolls, multi-panel grids, generic headshots, or visible letters.

## 7. Fallback & Last-Resort Behavior
- **Still Chain:** Gemini Image API → Cloudflare Flux-2-dev → Headless Ultra Nano Banana → Free Flux (4-Gate QA).
- **Last-Resort Default (`STILL_EXHAUSTED_FALLBACK=look_card`):** Warm sand `#E8D7C3` rounded soft-shadow card with `#8C6A55` clay border and bold typography animated at 24 fps `pop`, queued in `nano_banana_queue.json`.

## 8. Quick Decision Scorecard
| Audience Vibe | Visual Energy | AI Reliability | Fallback Resilience | Best Platforms |
| --- | --- | --- | --- | --- |
| Charming · Tactile · Playful | Medium (24 fps) | High (Nano Banana / Flux-2-dev) | High (`look_card`) | Reels · TikTok · Shorts · Consumer Brands |

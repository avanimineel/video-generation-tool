# Look Bible: Whiteboard (`whiteboard` / `whiteboard_scene`)

## 1. Identity & Best-Fit Use Cases
- **Core Idea:** Clean black dry-erase marker sketches on a pure white board with minimal cobalt blue and crimson emphasis strokes, revealed via left-to-right marker wipe.
- **Best For:** Step-by-step teaching, mental models, business/math frameworks, coding/architecture concepts, classroom-style explainers.
- **Avoid For:** Emotional lifestyle vlogs, luxury branding, or visually lush cinematic stories.

## 2. Best Web Implementation References
- **Study-Only Benchmarks:** RSA Animate conceptual whiteboard storytelling, AsapSCIENCE visual hand-drawn diagrams, Sal Khan / Khan Academy clarity-first layouts.
- **Keepable License Sources:** Wikimedia Commons whiteboard-animation examples (license-checked), studio-owned whiteboard recordings.

## 3. Visual Recipe
- **Locked Palette (60 / 30 / 10):** 70% Pure Whiteboard `#FFFFFF` · 20% Black Dry-Erase Marker `#1A1A1A` · 10% Cobalt Accent `#2B6CB0` + Crimson Accent `#C53030`.
- **100%-Positive Style DNA:** `Clean whiteboard marker sketch illustration on pure white board (#FFFFFF), crisp black dry-erase marker outlines (#1A1A1A) with minimal cobalt blue (#2B6CB0) and crimson (#C53030) spot accents, simple hand-drawn figures, 9:16 vertical.`
- **Turnaround & Framing:** Simple expressive stick/marker figures and iconic diagrams (arrows, scales, boxes, lightbulbs) with consistent stroke weight. Ample white breathing room; keep drawings strictly text-free.

## 4. Motion & Audio Recipe (Remotion + SFX)
- **Remotion Preset:** `cadenceFps: 30` · `reveal: "wipe"` (left-to-right progressive sketch reveal) · `frameStyle: "clean"` · `bg: "#FFFFFF"` · `tiltDeg: 0.0`.
- **One Move Per Shot:** Smooth `wipe` reveal over `14–20` frames mimicking a fast marker draw-on, followed by subtle push (`1.0 → 1.05`) and clean hold.
- **SFX Pairing:** Soft dry-erase marker stroke or crisp click on reveal start.

## 5. Overlay Placement & Safe-Zone Behavior
- **Tokens:** `border: "#2B6CB0"`, `radius: 16`, `prefer_full: true`.
- **Default Rhythm:** Favors `full_cutaway` for diagrams/frameworks alternating with `split_50_50` on hooks and `floating_card` on quick callouts.

## 6. 4-Gate Vision QA Rubric
- **Pass ✅:** Crisp pure-white board, clean black marker linework with blue/red spot accents, clearly illustrates the spoken concept/action, zero stray text.
- **Reject ❌:** Photographs, filled gradient posters, paper-cutout textures, dark backgrounds, multi-panel grids, generic headshots, or readable caption text.

## 7. Fallback & Last-Resort Behavior
- **Still Chain:** Gemini Image API → Cloudflare Flux-2-dev → Headless Ultra Nano Banana → Free Flux (4-Gate QA).
- **Last-Resort Default (`STILL_EXHAUSTED_FALLBACK=look_card`):** Pure `#FFFFFF` whiteboard card with `#2B6CB0` frame, crimson `#C53030` marker underline, and bold marker headline revealed via left-to-right `wipe`, queued in `nano_banana_queue.json`.

## 8. Quick Decision Scorecard
| Audience Vibe | Visual Energy | AI Reliability | Fallback Resilience | Best Platforms |
| --- | --- | --- | --- | --- |
| Clear · Academic · Authoritative | Calm-Focused (30 fps) | High | High (`look_card`) | YouTube · LinkedIn · Shorts · EdTech |

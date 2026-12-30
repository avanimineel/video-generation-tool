# Look Bible: Infographic (`infographic` / `infographic_scene`)

## 1. Identity & Best-Fit Use Cases
- **Core Idea:** Clean Swiss/editorial 2D vector infographic combining crisp geometric icons, visual comparisons, meters, and structural metaphors on soft ice-white ground.
- **Best For:** Finance & investing metrics, SaaS benchmarks, health/medical stats, business comparisons, timelines, "crossover point" charts, and data-driven hooks.
- **Avoid For:** Warm personal anecdotes or character-driven emotional stories with no data or structured comparisons.

## 2. Best Web Implementation References
- **Study-Only Benchmarks:** Swiss editorial grid design (*Wired* / *NYT Magazine* data graphics), Vox clean visual data callouts, Kurzgesagt structured visual comparisons.
- **Keepable License Sources:** Wikimedia Commons open diagrams & SVG icons (CC0 / PD, license-checked).

## 3. Visual Recipe
- **Locked Palette (60 / 30 / 10):** 60% Ice-White Ground `#F4F7FB` · 30% Deep Navy `#1B2838` + Royal Blue `#2F6FED` · 10% Amber Highlight `#E07A3D` + Emerald Good `#2F8F6B`.
- **100%-Positive Style DNA:** `Clean modern 2D vector infographic illustration on soft ice-white ground (#F4F7FB), crisp geometric icons and visual metaphors in navy (#1B2838), royal blue (#2F6FED), amber (#E07A3D), and emerald (#2F8F6B), minimalist 9:16 vertical.`
- **Turnaround & Framing:** Keep icons simple, recognizable, and identical across scenes (e.g., same coin, clock, heart, or scale icon). Prefer pure visual metaphors (rising bars, balance scales, gauges) over text labels so stills stay clean and text-free.

## 4. Motion & Audio Recipe (Remotion + SFX)
- **Remotion Preset:** `cadenceFps: 30` (crisp precision UI cadence) · `reveal: "pop"` · `frameStyle: "clean"` · `bg: "#F4F7FB"` · `tiltDeg: 0.0`.
- **One Move Per Shot:** Crisp geometric pop-in with controlled ease-out push (`1.0 → 1.06`) focusing on the key icon/metric at `cueAtPct`.
- **SFX Pairing:** Crisp digital UI click, gentle chime on positive emerald metrics, subtle swoosh on comparisons.

## 5. Overlay Placement & Safe-Zone Behavior
- **Tokens:** `border: "#1B2838"`, `radius: 18`, `prefer_full: true`.
- **Default Rhythm:** Favors `full_cutaway` for charts, curves, and comparisons (giving 100% screen clarity) alternating with `split_50_50` on opening hooks and `floating_card` on single-icon callouts.

## 6. 4-Gate Vision QA Rubric
- **Pass ✅:** Crisp ice-white `#F4F7FB` vector composition, clean geometric icons/charts in navy/blue/amber/emerald, directly depicts the requested metric or comparison, zero garbled text.
- **Reject ❌:** Photographs, 3D paper-craft textures, cluttered walls of unreadable AI text/labels, multi-panel variation sheets, generic portraits, or watermarks.

## 7. Fallback & Last-Resort Behavior
- **Still Chain:** Gemini Image API → Cloudflare Flux-2-dev → Headless Ultra Nano Banana → Free Flux (4-Gate QA).
- **Last-Resort Default (`STILL_EXHAUSTED_FALLBACK=look_card`):** Crisp `#F4F7FB` ice-white editorial card with `#1B2838` navy frame, geometric accent bar, and bold headline animated at 30 fps `pop`, queued in `nano_banana_queue.json`.

## 8. Quick Decision Scorecard
| Audience Vibe | Visual Energy | AI Reliability | Fallback Resilience | Best Platforms |
| --- | --- | --- | --- | --- |
| Analytical · Executive · Trustworthy | Crisp-Clean (30 fps) | High | High (`look_card`) | LinkedIn · YouTube · Shorts · Finance/B2B |

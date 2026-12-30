# Look Bible: Paper Cut (`paper_cut` / `paper_purple`)

## 1. Identity & Best-Fit Use Cases
- **Core Idea:** Tactile layered cardstock diorama on warm cream paper, stepping into frame like a handmade paper-craft explainer.
- **Best For:** Warm personal storytelling, parenting, book summaries, personal finance, education, health/wellness, calm lifestyle advice.
- **Avoid For:** High-aggression hype sports edits, dark gritty tech thrillers, or raw news reporting.

## 2. Best Web Implementation References
- **Study-Only Benchmarks** *(extract cadence, shadow depth, and color ratio only — never upload frames to AI training)*: Vox Cardboard & Paper-Cut Explainers, TED-Ed tactile paper shorts, handmade stop-motion cutout essays.
- **Keepable License Sources:** Bundled studio paper tokens & trained reference files, Wikimedia Commons paper-cutting / silhouette cutout public-domain scans.

## 3. Visual Recipe
- **Locked Palette (60 / 30 / 10):** 60% Cream Paper `#F5F0E6` + Card `#FFFFFF` · 30% Slate Blue `#3B6E9C` + Ink `#1E1E1E` · 10% Mustard `#E5B83B` + Burnt Orange `#D97A36`.
- **100%-Positive Style DNA:** `Tactile layered paper-craft diorama illustration on warm cream textured cardstock (#F5F0E6), slate blue (#3B6E9C), mustard (#E5B83B), and burnt orange (#D97A36), crisp cut paper edges, soft layered paper shadows, clean minimalist 9:16 vertical.`
- **Turnaround & Framing:** Cut-paper head & body figures; props (books, clocks, doors) have crisp layered edges and one soft studio drop shadow. Medium/full shot showing hands & props — never a cropped headshot. Text-free props only.

## 4. Motion & Audio Recipe (Remotion + SFX)
- **Remotion Preset:** `cadenceFps: 12` (stepped stop-motion "on twos" feel) · `reveal: "pop"` · `frameStyle: "paper_card"` · `bg: "#F5F0E6"` · `tiltDeg: 1.2`.
- **One Move Per Shot:** Ease-out entrance → gentle stepped sway/push (`1.0 → 1.06`) → hold. No digital motion blur on paper edges.
- **SFX Pairing:** Soft paper slide, cardstock tap, or gentle page turn synced to beat entrance.

## 5. Overlay Placement & Safe-Zone Behavior
- **Tokens:** `border: "#D8CEBC"`, `radius: 18`, `prefer_full: false`.
- **Default Rhythm:** Opening hook `split_50_50` (speaker reframed into bottom 50% via `split_speaker_focus_y`) → alternating `floating_card` (strictly clearing `speaker_head_band`) and `full_cutaway` on charts/metaphors.

## 6. 4-Gate Vision QA Rubric
- **Pass ✅:** Visible paper grain, crisp layered scissor-cut edges, soft drop shadows between layers, depicts the exact scene subject & action, zero text.
- **Reject ❌:** Photoreal skin/photos, smooth 2D flat vector posters, 3D clay/plastic renders, sprite/contact sheets, generic portraits ignoring the action, or any readable letters/captions.

## 7. Fallback & Last-Resort Behavior
- **Still Chain:** Gemini Image API → Cloudflare Flux-2-dev → Headless Ultra Nano Banana → Free Flux (4-Gate QA).
- **Last-Resort Default (`STILL_EXHAUSTED_FALLBACK=look_card`):** Renders a warm cream layered cardstock `1080×1920` visual card with slate/mustard bands and bold typography, animated at 12 fps `paper_card` and queued in `nano_banana_queue.json`.

## 8. Quick Decision Scorecard
| Audience Vibe | Visual Energy | AI Reliability | Fallback Resilience | Best Platforms |
| --- | --- | --- | --- | --- |
| Warm · Trusted · Editorial | Medium (12 fps) | High (bundled refs + Nano Banana) | High (`look_card`) | Reels · Shorts · YouTube · LinkedIn |

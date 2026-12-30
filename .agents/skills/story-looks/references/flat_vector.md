# Look Bible: Flat Vector (`flat_vector` / `flat_cartoon`)

## 1. Identity & Best-Fit Use Cases
- **Core Idea:** Clean 2D editorial vector illustration with solid color blocking, crisp geometry, and expressive minimal characters.
- **Best For:** Finance books, SaaS/product explainers, science & psychology breakdowns, productivity frameworks, business & medical education.
- **Avoid For:** Gritty true-crime stories, nostalgic analog vlogs, or documentary news needing real-world photo proof.

## 2. Best Web Implementation References
- **Study-Only Benchmarks:** Kurzgesagt clean geometric storytelling, Vox editorial vector diagrams, unDraw *(study only — bans AI training)*, Storyset *(study only)*.
- **Keepable License Sources:** Open Peeps (CC0), Humaaans (CC0), Open Doodles (CC0) for modular character silhouette construction.

## 3. Visual Recipe
- **Locked Palette (60 / 30 / 10):** 60% Warm Cream Ground `#F4F1EA` · 30% Slate Ink `#1F2933` + Cobalt Blue `#2F6FED` + Skin `#F0C7A4` · 10% Warm Gold `#E0A100` + Leaf Green `#3E8E5A`.
- **100%-Positive Style DNA:** `Clean 2D flat-vector editorial illustration on warm cream background (#F4F1EA), crisp solid geometric shapes, uniform matte flat shading in slate ink (#1F2933), cobalt blue (#2F6FED), warm gold (#E0A100), and leaf green (#3E8E5A), minimal stylized characters, 9:16 vertical.`
- **Turnaround & Framing:** Modular head/torso/limbs (like Humaaans) keeping identical hair, skin, and outfit colors across scenes. Medium/full action shot showing hands and conceptual metaphors (e.g., banknote melting into hourglass). Zero negative prompt words.

## 4. Motion & Audio Recipe (Remotion + SFX)
- **Remotion Preset:** `cadenceFps: 30` (crisp fluid motion) · `reveal: "pop"` · `frameStyle: "clean"` · `bg: "#F4F1EA"` · `tiltDeg: 0.0`.
- **One Move Per Shot:** Snappy ease-out pop (`1.0 → 1.07`) focusing on `focusX/focusY` (e.g., `0.58` for hands/props) with clean cue pulse at `cueAtPct`.
- **SFX Pairing:** Crisp pop, subtle UI click, or soft tonal swoosh.

## 5. Overlay Placement & Safe-Zone Behavior
- **Tokens:** `border: "#1F2933"`, `radius: 20`, `prefer_full: false`.
- **Default Rhythm:** `split_50_50` on opening hook and narrative beats; `full_cutaway` on visual metaphors/charts/gauges; `floating_card` on transitions & CTAs.

## 6. 4-Gate Vision QA Rubric
- **Pass ✅:** Crisp 2D solid color fills, uniform matte shading, clean readable silhouettes depicting the requested metaphor/action, zero text.
- **Reject ❌:** 3D paper-craft sculptures, cardstock shadows, photoreal skin, 3D clay shading, contact sheets/grids, generic portraits staring at camera, or readable text.

## 7. Fallback & Last-Resort Behavior
- **Still Chain:** Gemini Image API → Cloudflare Flux-2-dev → Headless Ultra Nano Banana → Free Flux (4-Gate QA).
- **Last-Resort Default (`STILL_EXHAUSTED_FALLBACK=look_card`):** Crisp `#F4F1EA` / `#1F2933` geometric editorial typography card animated at 30 fps `pop`, queued in `nano_banana_queue.json`.

## 8. Quick Decision Scorecard
| Audience Vibe | Visual Energy | AI Reliability | Fallback Resilience | Best Platforms |
| --- | --- | --- | --- | --- |
| Smart · Modern · Crisp | Medium-High (30 fps) | High (Nano Banana / Cloudflare) | High (`look_card`) | Shorts · Reels · LinkedIn · YouTube |

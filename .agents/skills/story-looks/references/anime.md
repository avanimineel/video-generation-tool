# Look Bible: Anime (`anime` / `anime_scene`)

## 1. Identity & Best-Fit Use Cases
- **Core Idea:** Clean 2D cel-shaded anime illustration with crisp dark ink outlines, hard cel shadow blocks, and expressive character storytelling.
- **Best For:** Dramatic personal growth stories, productivity/discipline arcs, gaming/creator commentary, youth education, heroic before-and-after metaphors.
- **Avoid For:** Formal corporate B2B, legal/medical compliance, or documentary journalism.

## 2. Best Web Implementation References
- **Study-Only Benchmarks:** Classic theatrical 2D cel animation lighting (one clean hard shadow shape, expressive silhouettes, dynamic low/high framing) — *never copy or upload copyrighted modern anime frames*.
- **Keepable License Sources:** Public-domain or CC0 cel-style art only; studio-owned anime-look reference videos.

## 3. Visual Recipe
- **Locked Palette (60 / 30 / 10):** 60% Warm Ivory Ground `#F4EFE6` + Sky Blue `#8FB4D6` · 30% Dark Ink Line `#1B1B1F` + Navy Hair `#3D5A80` + Skin `#F6D2B8` · 10% Terracotta Cloth `#C45C4A`.
- **100%-Positive Style DNA:** `Clean cel-shaded 2D anime illustration on warm ivory ground (#F4EFE6), crisp dark ink outlines (#1B1B1F), flat anime colors in navy (#3D5A80), terracotta (#C45C4A), and sky blue (#8FB4D6), expressive stylized character, 9:16 vertical.`
- **Turnaround & Framing:** Consistent anime hair silhouette, eye style, and outfit colors across every beat. Dynamic medium/full action shot showing posture, hands, and scene setting — never a static portrait headshot.

## 4. Motion & Audio Recipe (Remotion + SFX)
- **Remotion Preset:** `cadenceFps: 24` (theatrical animation cadence) · `reveal: "panel"` · `frameStyle: "clean"` · `bg: "#F4EFE6"` · `tiltDeg: 0.0`.
- **One Move Per Shot:** Crisp panel cut-in with dramatic push (`1.0 → 1.08`) targeting character expression or hero prop at `cueAtPct`.
- **SFX Pairing:** Clean anime whoosh, sharp chime on realization beats, subtle dramatic hit.

## 5. Overlay Placement & Safe-Zone Behavior
- **Tokens:** `border: "#1B1B1F"`, `radius: 16`, `prefer_full: true`.
- **Default Rhythm:** Favors `full_cutaway` for dramatic story moments alternating with `split_50_50` on hooks and `floating_card` on brief reactions.

## 6. 4-Gate Vision QA Rubric
- **Pass ✅:** Crisp 2D cel-shaded linework with flat colors and one hard shadow shape, matches the story's named action/props, zero speech bubbles or letters.
- **Reject ❌:** Photoreal humans, 3D CGI dolls, paper cutouts, copied copyrighted anime screenshots, multi-panel grids, generic portrait headshots, or visible text/kanji.

## 7. Fallback & Last-Resort Behavior
- **Still Chain:** Gemini Image API → Cloudflare Flux-2-dev → Headless Ultra Nano Banana → Free Flux (4-Gate QA).
- **Last-Resort Default (`STILL_EXHAUSTED_FALLBACK=look_card`):** Crisp `#F4EFE6` ivory panel card with `#1B1B1F` ink border and bold typography animated at 24 fps `panel`, queued in `nano_banana_queue.json`.

## 8. Quick Decision Scorecard
| Audience Vibe | Visual Energy | AI Reliability | Fallback Resilience | Best Platforms |
| --- | --- | --- | --- | --- |
| Expressive · Dramatic · Youthful | High (24 fps) | High (Nano Banana / Flux-2-dev) | High (`look_card`) | TikTok · Shorts · Reels · Gaming/Creator |

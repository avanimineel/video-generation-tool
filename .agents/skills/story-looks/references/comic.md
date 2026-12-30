# Look Bible: Comic (`comic` / `comic_scene`)

## 1. Identity & Best-Fit Use Cases
- **Core Idea:** Single bold full-bleed inked comic book panel with heavy black outlines, flat spot colors in crimson and cobalt, and energetic storytelling angles.
- **Best For:** Sports stories, punchy opinion/debate hooks, myth-busting, dramatic comparisons, action-oriented anecdotes, and comedic house-rule stories.
- **Avoid For:** Soft meditation/wellness content, minimalist luxury branding, or dense multi-variable financial tables.

## 2. Best Web Implementation References
- **Study-Only Benchmarks:** Classic Silver-Age comic panel staging (bold Dutch angles, crisp foreground/background separation, strong silhouette readability without relying on speech bubbles).
- **Keepable License Sources:** Digital Comic Museum (public-domain comics), Comic Book Plus (public-domain comics), Wikimedia Commons public-domain comic scans (verify title license before keeping).

## 3. Visual Recipe
- **Locked Palette (60 / 30 / 10):** 60% Off-White Comic Paper `#F4F0E6` + Skin `#F0C7A4` · 30% Heavy Black Ink `#111111` + Cobalt `#1D4E89` · 10% Spot Crimson `#D7263D`.
- **100%-Positive Style DNA:** `Bold inked 2D comic book illustration on off-white comic paper (#F4F0E6), heavy crisp black ink outlines (#111111), flat spot colors in crimson (#D7263D) and cobalt (#1D4E89), single full-bleed comic panel, 9:16 vertical.`
- **Turnaround & Framing:** Single full-bleed panel ONLY (never a multi-panel comic page!). Consistent bold outline weight and outfit colors; dynamic medium/full action framing showing hands & props; zero speech bubbles or sound-effect text.

## 4. Motion & Audio Recipe (Remotion + SFX)
- **Remotion Preset:** `cadenceFps: 24` · `reveal: "panel"` · `frameStyle: "comic_ink"` (`12px solid #111111` crisp inked panel frame) · `bg: "#F4F0E6"` · `tiltDeg: -1.2`.
- **One Move Per Shot:** Punchy panel reveal with slight dynamic tilt (`-1.2°`) and bold push (`1.0 → 1.08`) into the hero action at `cueAtPct`.
- **SFX Pairing:** Crisp comic page snap, punchy whoosh, or subtle impact thump.

## 5. Overlay Placement & Safe-Zone Behavior
- **Tokens:** `border: "#111111"`, `radius: 8`, `prefer_full: true`.
- **Default Rhythm:** Favors `full_cutaway` for punchy action panels alternating with `split_50_50` on hooks and `floating_card` (`radius: 8`, thick `#111111` border) on quick reactions.

## 6. 4-Gate Vision QA Rubric
- **Pass ✅:** Single full-bleed inked comic panel, bold black outlines, flat crimson/cobalt spot colors, depicts the named action/props, zero speech bubbles or lettering.
- **Reject ❌:** Multi-panel comic pages/grids, speech bubbles, "POW/BAM" lettering, photographs, paper cutouts, generic static portraits, or readable captions.

## 7. Fallback & Last-Resort Behavior
- **Still Chain:** Gemini Image API → Cloudflare Flux-2-dev → Headless Ultra Nano Banana → Free Flux (4-Gate QA).
- **Last-Resort Default (`STILL_EXHAUSTED_FALLBACK=look_card`):** Bold `#F4F0E6` inked `#111111` comic panel card with crimson `#D7263D` & cobalt `#1D4E89` diagonal action stripes and bold typography animated at 24 fps `comic_ink`, queued in `nano_banana_queue.json`.

## 8. Quick Decision Scorecard
| Audience Vibe | Visual Energy | AI Reliability | Fallback Resilience | Best Platforms |
| --- | --- | --- | --- | --- |
| Bold · Punchy · Expressive | High (24 fps) | High (Nano Banana / Flux-2-dev) | High (`look_card`) | Reels · TikTok · Shorts · Sports/Comedy |

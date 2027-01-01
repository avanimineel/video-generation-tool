# Look Bible: Kinetic Captions (`kinetic` / `kinetic_captions`)

## 1. Identity & Best-Fit Use Cases
- **Core Idea:** Spoken words ARE the visual hero — word-by-word acoustic karaoke typography paired with crisp 12-frame punch-in camera zooms on numbers and claims.
- **Best For:** High-energy direct-response hooks, founder rants, sports/fitness motivation, rapid-fire tips, podcast clips where speaker charisma carries 100% of the frame.
- **Avoid For:** Complex spatial diagrams, multi-character stories, or product demos that need illustrated scenes.

## 2. Best Web Implementation References
- **Study-Only Benchmarks:** Alex Hormozi short-form retention pacing (1–3 words per beat, semantic yellow highlights, thick legibility stroke), Ali Abdaal punch-in emphasis, LottieFiles & Disney ease-out motion curves.
- **Keepable License Sources:** Studio-owned talking-head videos, Google Fonts (`Inter`, `Montserrat`, `Anton`), Remotion kinetic caption templates.

## 3. Visual Recipe
- **Locked Palette (60 / 30 / 10):** 60% Live Speaker Video · 30% Crisp High-Contrast Caption White `#FFFFFF` + Dark Legibility Stroke `#111111` · 10% Active Word Highlight Yellow `#F5E642`.
- **Style DNA:** `Bold minimalist kinetic typography motion frame with crisp high-contrast highlight (#F5E642), clean centered 9:16 vertical composition.` (No generated story stills.)
- **Framing & Legibility:** Keep captions inside the safe middle-lower zone (`y: 62%–76%`), 1–3 words active at once, never colliding with platform UI or speaker's eyes/mouth.

## 4. Motion & Audio Recipe (Remotion + SFX)
- **Remotion Preset:** `cadenceFps: 30` · `reveal: "none"` · `frameStyle: "clean"` · `bg: "#111111"` · `tiltDeg: 0.0`.
- **Locked Timing:** Active word eases out over **8 frames** (`1.0 → 1.08x`), then holds. Spoken numbers/claims trigger a `source_reframe` punch-in zoom over **12 frames** (`1.0 → 1.12x`, cubic ease-out, never linear), then hold.
- **SFX Pairing:** Micro-pop on highlighted keywords, subtle sub-thump on 12-frame number punch-ins.

## 5. Overlay Placement & Safe-Zone Behavior
- **Tokens:** `border: "#F5E642"`, `radius: 12`, `prefer_full: false`.
- **Default Rhythm:** 100% speaker visibility (`source_reframe` punch-ins max 3 per short so zoom fatigue never sets in). No generated B-roll stills blocking eye contact.

## 6. 4-Gate Vision QA Rubric
- **Pass ✅:** Acoustic word sync matches audio bursts, active word highlighted cleanly, zero overlapping graphics covering the speaker.
- **Reject ❌:** Any generated story still or stock photo inserted on a pure `kinetic` run, linear (non-eased) zooms, or truncated/rewritten spoken words.

## 7. Fallback & Last-Resort Behavior
- **Zero External Image Dependency:** Runs 100% locally via Whisper acoustic timestamps + Remotion/FFmpeg (`\$0` cost, immune to image API `429`/`503` outages).

## 8. Quick Decision Scorecard
| Audience Vibe | Visual Energy | AI Reliability | Fallback Resilience | Best Platforms |
| --- | --- | --- | --- | --- |
| Punchy · Direct · High-Retention | High (30 fps) | 100% Local (No Image API) | 100% Bulletproof | TikTok · Reels · Shorts · LinkedIn |

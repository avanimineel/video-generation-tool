# Look Bible: Collage (`collage` / `collage_scene`)

## 1. Identity & Best-Fit Use Cases
- **Core Idea:** Warm editorial cut-paper & archival photo collage on parchment ground with kraft masking tape, clean white photo borders, and subtle paper drop shadows.
- **Best For:** Vox-style mini-documentaries, history & culture essays, real estate & architecture stories, editorial commentary, book/journalism breakdowns.
- **Avoid For:** Neon Gen-Z hype edits (use `y2k_scrapbook` instead) or ultra-minimal SaaS charts (use `infographic` or `flat_vector`).

## 2. Best Web Implementation References
- **Study-Only Benchmarks:** Vox Editorial Explainers (warm cream paper ground, halftone archival photo clippings, masking tape accents, 12 fps stepped posterized motion, single accent color), *NYT* / *The Atlantic* animated editorial collages.
- **Keepable License Sources:** Wikimedia Commons & Openverse archival photographs and vintage paper textures (license-checked per file); Pexels/Pixabay real photos stylized via `stylize_stock_for_look(..., look="collage")`.

## 3. Visual Recipe
- **Locked Palette (60 / 30 / 10):** 60% Warm Parchment `#EFE6D6` + Photo Border `#FFFFFF` · 30% Espresso Ink `#2A2622` + Kraft Tape `#E8D7A8` · 10% Terracotta Accent `#C45C4A`.
- **100%-Positive Style DNA:** `Editorial cut-paper mixed-media collage on warm parchment paper (#EFE6D6), neatly arranged cut paper figures, masking tape accents (#E8D7A8), crisp cut edges, subtle flat drop shadows, cohesive 9:16 vertical scene.`
- **Turnaround & Framing:** One cohesive arranged editorial scene — never a messy random pile of scraps. Cut-out photo subjects keep clean white/paper edges and consistent wardrobe; text-free props only.

## 4. Motion & Audio Recipe (Remotion + SFX)
- **Remotion Preset:** `cadenceFps: 12` (stepped Vox-style stop-motion cadence) · `reveal: "pop"` · `frameStyle: "paper_card"` · `bg: "#EFE6D6"` · `tiltDeg: 1.5`.
- **One Move Per Shot:** Stepped 12 fps cutout entrance → gentle slow parallax push (`1.0 → 1.06`) with no digital motion blur → hold.
- **SFX Pairing:** Paper rustle, subtle masking-tape tear, or soft typewriter click.

## 5. Overlay Placement & Safe-Zone Behavior
- **Tokens:** `border: "#D8C9A8"`, `radius: 14`, `prefer_full: false`.
- **Default Rhythm:** `split_50_50` on opening hook and narrative beats; `floating_card` (`radius: 14`, parchment border) on short evidence callouts; `full_cutaway` on multi-element editorial spreads.

## 6. 4-Gate Vision QA Rubric
- **Pass ✅:** Cohesive warm parchment collage with cut-out photo/paper elements, subtle masking tape, realistic paper edge shadows, depicts the exact scene subject & action, zero text.
- **Reject ❌:** Plain single cartoon, neon Y2K overload, un-cut raw photo without collage treatment, contact sheet/grid, generic portrait headshot, or readable text captions.

## 7. Fallback & Last-Resort Behavior
- **Still Chain:** Gemini Image API → Cloudflare Flux-2-dev → Headless Ultra Nano Banana → Free Flux (4-Gate QA).
- **Last-Resort Default (`STILL_EXHAUSTED_FALLBACK=stock_styled`):** Automatically pulls a real Pexels/Pixabay photo (`photo_only=True`, concise `<= 85`-char query) and runs `stylize_stock_for_look(..., look="collage")` (warm parchment `#EFE6D6`, angled white photo border, kraft tape strips, soft shadow) → animated at 12 fps `paper_card`! Falls back to `look_card` only if stock returns 0 hits.

## 8. Quick Decision Scorecard
| Audience Vibe | Visual Energy | AI Reliability | Fallback Resilience | Best Platforms |
| --- | --- | --- | --- | --- |
| Editorial · Smart · Archival | Medium (12 fps) | High | Very High (`stock_styled` photo cutouts) | YouTube · LinkedIn · Reels · Shorts |

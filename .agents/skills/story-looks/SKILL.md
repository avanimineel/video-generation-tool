---
name: story-looks
description: >-
  Shared details for the thirteen story looks. Use before making a still, an
  animation, a cast picture, a stock review, or a look-training file, and before
  changing Choose look.
---

# Story looks

Choose look is the pipeline input. Every graphic and every animation reads the same look card from `look_models.look_brief`. The story, mapped cast, bible, and On this line rows stay the same. Only the drawing changes.

`look_prompt` writes the still. `move_prompt` writes the animation and repeats the look card. `make_cast_anchors` draws each bible character in that look. A stock review uses the same card. Train a look stores the drawing sentence and the look card. Weights are not written.

Paper cut is the look with bundled reference pictures and a trained file. The other looks use the built-in card until a trained file replaces the drawing sentence.

## Reference sources

Use these sources to study or keep a look. A file is kept only when its license allows that use.

| Source | Use |
| --- | --- |
| Coolors, Adobe Color | Lock the hex palette, then write those values into the look card. |
| Wikimedia Commons, Openverse | Keep a still only after the file license is checked. Prefer public domain or CC0. |
| Internet Archive | Public-domain motion and older film, after the item license is checked. |
| Pexels, then Pixabay, then Wikimedia | Stock documentary pictures on the video. Do not scrape these libraries into a training set. |
| LottieFiles motion guides, Disney 12 principles | Motion bible: ease out, staging, solid drawing, follow-through, then hold. |
| Open Peeps, Humaaans, Open Doodles | CC0 flat-character construction for flat vector. |
| Digital Comic Museum, Comic Book Plus | Public-domain comic study. Check each title. |
| ShotDeck, FilmGrab | Cinematic study only. Do not upload those stills to a generative model. |
| unDraw, Storyset | Flat-vector study only. unDraw bans AI training. Storyset needs credit. |
| A spoken video the studio owns | Train a look. The trainer reads the speech and keeps briefs whose words are already in the line. |

Behance, Dribbble, and Pinterest are mood only. Current anime frames and film frames are not look files.

## Shared motion bible

- Ease out, then hold. A spatial move is not linear.
- One primary action on the line. Staging keeps that action readable.
- Solid drawing: the same proportions, face, and clothes stay through the move.
- Follow-through stays small.
- A word eases out over 8 frames. A punch or a number eases to 1.12x in 12 frames.
- The On this line rows create the move. A generic pan is the fallback only when the video model misses, and that fallback still keeps the selected look.

## Shared reject check (4-Gate Universal QA — ALL 13 Looks)

Every generated still across ALL 13 looks passes a single strict 4-gate Vision QA check (`compare_tracks.picture_reject_reason`) before placement:
1. **`letters`**: readable text, words, captions, or watermarks.
2. **`grid`**: multi-panel grid, sprite sheet, contact sheet, or grid of variations instead of one cohesive scene.
3. **`wrong_look`**: violates the selected look's card (e.g., generic anime/doll headshots on `Y2K scrapbook`, paper-craft photos on `Flat vector`, or plain photos on illustrated looks).
4. **`wrong_subject`**: misses the scene's requested `subject`, `action`, props, or `spoken` meaning — explicitly rejecting generic disconnected portraits/headshots staring at the camera (a common failure mode of degraded free Flux endpoints).

A rejected picture stays off the video, is shown as a reviewable candidate in Story, and is queued automatically into `nano_banana_queue.json` for Nano Banana (Ultra) rescue.

## Shared visual-lock & action-first framing rules (ALL 13 Looks)

- **Text-free Visual Lock (`build_visual_lock`)**: Character and prop descriptors must be 100% visual and iconic (shapes, silhouettes, colors, textures). NEVER specify written words, signage text, or numbers on welcome mats, signs, books, shirts, or scrolls — otherwise image models render text and trigger QA rejection.
- **Action-first environmental framing (`direct_scene_prompt`)**: Every scene prompt must frame the concrete action, hands, props, and interaction in a medium or full-body shot — never a static centered portrait headshot staring at the camera.
- **Prompt look invalidation (`compare_tracks.make_scene`)**: Always track `prompt_look` per scene. Whenever the selected look changes, clear and regenerate stale prompts from the prior look so prompts and Vision QA never mix two different looks.

## 1-Pager Look Bibles & Quick Decision Matrix (Progressive Disclosure)

Every look has a dedicated 1-Pager Look Bible in `references/<look_id>.md` (also exposed over MCP as `pipeline://looks/<look_id>/one-pager` and via `get_look_spec(look_id, include_one_pager=true)`). Load **only the single 1-pager** for the active look before directing, prompting, reviewing, or upgrading that look:

| Look (`id`) | Best For | Cadence / Reveal | Last-Resort Fallback | 1-Pager Look Bible |
| --- | --- | --- | --- | --- |
| **Paper cut** (`paper_cut`) | Warm stories, parenting, finance, education | 12 fps · `pop` (`paper_card`) | `look_card` | [references/paper_cut.md](references/paper_cut.md) |
| **Flat vector** (`flat_vector`) | Frameworks, books, SaaS, psychology, finance | 30 fps · `pop` (`clean`) | `look_card` | [references/flat_vector.md](references/flat_vector.md) |
| **Kinetic captions** (`kinetic`) | High-energy hooks, rants, sports, direct-response | 30 fps · 8f word / 12f 1.12x punch | 100% Local | [references/kinetic.md](references/kinetic.md) |
| **Whiteboard** (`whiteboard`) | Step-by-step teaching, mental models, diagrams | 30 fps · `wipe` (`clean`) | `look_card` | [references/whiteboard.md](references/whiteboard.md) |
| **Stock documentary** (`stock`) | Real estate, news, sports, case studies, proof | 30 fps · `fade` (`clean`) | Pexels→Pixabay→Wikimedia | [references/stock.md](references/stock.md) |
| **3D clay** (`clay`) | Playful habits, fitness, consumer & family stories | 24 fps · `pop` (`soft_shadow`) | `look_card` | [references/clay.md](references/clay.md) |
| **Anime** (`anime`) | Dramatic growth arcs, gaming/creator stories | 24 fps · `panel` (`clean`) | `look_card` | [references/anime.md](references/anime.md) |
| **Comic** (`comic`) | Punchy debate hooks, sports, myth-busting, comedy | 24 fps · `panel` (`comic_ink`) | `look_card` | [references/comic.md](references/comic.md) |
| **Collage** (`collage`) | Vox-style mini-docs, history, culture, essays | 12 fps · `pop` (`paper_card`) | `stock_styled` (cutout) | [references/collage.md](references/collage.md) |
| **Infographic** (`infographic`) | Metrics, benchmarks, comparisons, charts | 30 fps · `pop` (`clean`) | `look_card` | [references/infographic.md](references/infographic.md) |
| **Cinematic** (`cinematic`) | Luxury/brand stories, founder hooks, dramatic B-roll | 24 fps · `fade` (`vignette`) | `stock_styled` (35mm grade) | [references/cinematic.md](references/cinematic.md) |
| **Watercolor** (`watercolor`) | Mindfulness, poetry, memoirs, gentle life lessons | 30 fps · `fade` (`soft_wash`) | `look_card` | [references/watercolor.md](references/watercolor.md) |
| **Y2K scrapbook** (`y2k_scrapbook`) | Lifestyle, house rules, fashion, viral creator reels | 10 fps · `sticker_slap` (`y2k_zine`) | `stock_styled` (magazine cutout) | [references/y2k_scrapbook.md](references/y2k_scrapbook.md) |

## The thirteen looks

### Paper cut

- Palette: cream `#F5F0E6`, card `#FFFFFF`, slate `#3B6E9C`, mustard `#E5B83B`, burnt orange `#D97A36`, ink `#1E1E1E`.
- Draw: one cream paper scene. Cut figures and objects, soft shadow.
- Turnaround: a person is a cut-paper head and body. A book has a visible spine. Same cut edges and clothes in every scene.
- Light: soft even light, one soft shadow.
- Camera: 9:16, top section, speaker clear.
- Motion: paper figures step through the rows, then hold.
- References: studio paper tokens and the bundled paper-cut pictures. Wikimedia paper-cutting may be studied.
- Reject: photo, flat vector poster, grid, sprite sheet, contact sheet, letters.

### Flat vector

- Palette: ground `#F4F1EA`, ink `#1F2933`, blue `#2F6FED`, gold `#E0A100`, skin `#F0C7A4`, leaf `#3E8E5A`.
- Draw: one flat vector scene. Clean shapes, simple faces. A book looks like a book.
- Turnaround: head, body, arms, and legs, as Open Peeps and Humaaans keep one figure. Same face, clothes, and colours.
- Light: even flat light. No 3D shading.
- Camera: 9:16, one readable scene in the top section.
- Motion: keep the same flat shapes. Ease out, then hold.
- References: Open Peeps, Humaaans, Open Doodles. unDraw and Storyset are study only.
- Reject: paper-craft photo, contact sheet, grid, 3D render, letters.

### Kinetic captions

- Palette: the caption colour already on the video. Highlight `#F5E642`.
- Draw: the spoken word. No story still.
- Turnaround: the spoken word is the figure.
- Light and camera: the word stays readable on its spoken position.
- Motion: a word in 8 frames, a number to 1.12x in 12 frames. Ease out.
- References: LottieFiles timing. Train from a captioned talking-head video the studio owns.
- Reject: a generated still or a stock photo.

### Whiteboard

- Palette: board `#FFFFFF`, marker `#1A1A1A`, blue `#2B6CB0`, red `#C53030`.
- Draw: one marker drawing on a clean white board.
- Turnaround: a marker head and body. Same line weight and face.
- Light: flat white board.
- Camera: 9:16, drawing readable in the top section.
- Motion: keep the marker drawing. Ease out, then hold.
- References: Wikimedia whiteboard-animation examples, after the license is checked.
- Reject: photo, filled poster, grid, letters.

### Stock documentary

- Palette: the real photograph. No illustrated restyle.
- Draw: a real photo or clip. Pexels, then Pixabay, then Wikimedia.
- Turnaround: the real person or object in the found picture.
- Light and camera: keep the found light. Crop 9:16 so the action stays visible.
- Motion: move the found picture from the rows.
- References: Pexels, Pixabay, Wikimedia, as pictures on the video.
- Reject: generated illustration, cartoon, or a picture that misses the action.

### 3D clay

- Palette: ground `#E8D7C3`, peach `#E2A07A`, blue `#7BA3B5`, shadow `#8C6A55`, ink `#3D2F28`.
- Draw: one clay scene. Rounded forms.
- Turnaround: a rounded clay head and body. Same clay colour and face.
- Light: gentle studio light from the upper left.
- Camera: 9:16, figures fully readable.
- Motion: keep the same clay characters. Ease out, then hold.
- References: Internet Archive and Wikimedia public-domain clay films.
- Reject: photograph, flat cartoon, grid, letters.

### Anime

- Palette: ground `#F4EFE6`, line `#1B1B1F`, skin `#F6D2B8`, hair `#3D5A80`, cloth `#C45C4A`, sky `#8FB4D6`.
- Draw: one cel-shaded scene. Clean line, flat colour.
- Turnaround: anime head, hair shape, and body. Same hair, face, and clothes.
- Light: cel shade with one hard shadow shape.
- Camera: 9:16, face and action readable.
- Motion: keep the same anime characters. One primary action.
- References: public-domain or CC0 cel-style art only. No current anime frames.
- Reject: photo, paper cut, copied anime frame, grid, letters.

### Comic

- Palette: paper `#F4F0E6`, ink `#111111`, red `#D7263D`, blue `#1D4E89`, skin `#F0C7A4`.
- Draw: one inked panel. Bold outlines, flat colour. No speech bubbles.
- Turnaround: comic head and body, same outline weight and clothes.
- Light: flat comic colour.
- Camera: 9:16, one panel.
- Motion: keep the same comic drawing. Ease out, then hold.
- References: Digital Comic Museum, Comic Book Plus, Wikimedia public-domain comics.
- Reject: photo, page of panels, speech bubble, grid, letters.

### Collage

- Palette: paper `#EFE6D6`, tape `#E8D7A8`, photo edge `#FFFFFF`, ink `#2A2622`, accent `#C45C4A`.
- Draw: one collage scene. Photos and scraps belong to that scene.
- Turnaround: a cut photo or paper figure. Same cut edge and clothes.
- Light: flat paper light, small scrap shadow.
- Camera: 9:16, one arranged scene.
- Motion: keep the same collage. Ease out, then hold.
- References: Wikimedia and Openverse photos and paper scraps with a keepable license.
- Reject: single cartoon, grid, contact sheet, letters.

### Infographic

- Palette: ground `#F4F7FB`, ink `#1B2838`, bar `#2F6FED`, mark `#E07A3D`, good `#2F8F6B`.
- Draw: one icon scene of the named objects and the action.
- Turnaround: a named object stays the same icon.
- Light: flat even light.
- Camera: 9:16, icons readable, no extra caption text.
- Motion: keep the same icons. Ease out, then hold.
- References: Wikimedia diagrams and icons with a keepable license.
- Reject: photo, extra captions, grid, letters.

### Cinematic

- Palette: warm key `#C4A574`, shadow `#1C2430`, highlight `#E8E2D6`.
- Draw: one photoreal cinematic scene.
- Turnaround: same face, age, and clothes.
- Light: film light, one key, softer fill, shallow depth of field.
- Camera: 9:16, eye-level or slight low angle.
- Motion: keep the same scene. Camera move stays small.
- References: Pexels and Wikimedia for keepable stills. ShotDeck and FilmGrab are study only.
- Reject: cartoon, paper cut, grid, letters.

### Watercolor

- Palette: paper `#F6F1E7`, blue `#7FA3B5`, rose `#C9847A`, ochre `#C4A15A`, ink `#4A4038`.
- Draw: one watercolor scene. Soft wash, paper grain.
- Turnaround: painted head and body. Same wash colours and face.
- Light: soft painted light.
- Camera: 9:16, painted scene readable in the top section.
- Motion: keep the same painting. Ease out, then hold.
- References: Wikimedia and Openverse watercolor scans with a keepable license.
- Reject: hard vector, photo, paper cutout, grid, letters.

### Y2K scrapbook

- Palette: zine paper `#F3EFE6`, sticker edge `#FFFFFF`, cyber pink `#FF3EA5`, acid lime `#C8FF00`, electric cyan `#00D4FF`, metallic silver `#D9DEE8`, marker ink `#141418`.
- Draw: one Y2K mixed-media scrapbook collage scene. Cut-out figures with crisp white sticker borders, ripped glossy magazine scraps, masking tape strips, chrome 4-point star stickers, and bold marker doodles on textured zine paper.
- Turnaround: a glossy photo-cutout or bold zine cutout with a white sticker outline and crisp paper drop shadow. Same cutout face, outfit, sticker border, and tape accents in every scene.
- Light: bright flat flatbed-scanner / zine photocopy light with crisp layered paper drop shadows and glossy metallic sticker highlights.
- Camera: 9:16, one cohesive mixed-media composition centered cleanly for short-form framing, never a cluttered pile of unrelated scraps.
- Motion: choppy 8–10 fps stop-motion cadence (`y2k_zine` in Remotion): staggered multi-layer entrance (ripped neon backing scrap → hero white-bordered cutout `sticker_slap` overshoot + handmade paper boil → staggered corner chrome/pink tape strips → beat-cued draw-on cyan marker scribble + chrome/acid-lime/cyber-pink 4-point sparkles).
- References: Wikimedia Commons and Openverse vintage Y2K paper textures, halftone scans, and cut-paper ephemera with keepable licenses. Behance, Dribbble, and Pinterest are mood only.
- Reject: generic anime or doll headshot portrait, plain cartoon, corporate flat vector poster, plain un-cut photo, grid, contact sheet, readable text captions.

Each picture is one scene. A grid, a sprite sheet, or a contact sheet of variations is not the look.

## Where the card is used

- Still: `look_prompt` sends the drawing sentence and `look_brief`.
- Animation: `move_prompt` repeats `look_brief` and keeps that look for the whole move.
- Cast picture: `make_cast_anchors` draws the bible character with the selected look.
- Stock review: `scene_review_brief` asks for the action and the selected look.
- Training: a promoted look file stores `style` and `brief`. Paper cut also stores the reference pictures.
- Cursor still: the reply draws the selected look from the prompt. It does not ask for cream paper on every look.

## Complete Fallback & Last-Resort Override Matrix (ALL 13 Looks)

The canonical runtime policy lives in `backend/app/services/fallback_policy.py` and is exposed to any AI agent over MCP (`pipeline://fallbacks`, `get_fallback_policy`).

1. **Creative LLMs (Story / Visual Lock / Prompt Director / Motion Cards):**
   Ultra Claude 5.5 via headless `agy` (`claude-opus-5-5-medium` → `claude-sonnet-5-5-medium` → `claude-sonnet-5-5-low`) → Ultra Gemini Neon (`gemini-4-neon-medium`) → direct HTTP Gemini API (`gemini-3-flash-preview` / `gemini-2.5-flash`) → Cursor SDK → deterministic local fallback (`local_story_plan` / `compact_still_prompt` / `default_motion`).
2. **Still Generation (11 Generated Picture Looks):**
   Gemini Image API (6 models × saved keys, per-run `429` breaker) → Cloudflare Flux-2-dev (per-run `429` breaker) → **Automatic Headless Ultra Nano Banana (`_agy_nano_banana_still` via `agy`, per-run `503` breaker, BEFORE free Flux)** → Free Pollinations `flux` (strictly gated by 4-Gate Vision QA) → 4-Gate QA rescue (1 tightened retry → Nano Banana rescue).
3. **Stock Documentary (`stock`):** Pexels → Pixabay → Wikimedia Commons → Gemini/Nano Banana.
4. **Vision QA:** Direct HTTP `gemini-2.5-flash` (1 call checking `letters`, `grid`, `wrong_look`, `wrong_subject`; fail-open on API outage).
5. **Animation (ALL 13 Looks):** Local Remotion (`ANIMATION_ENGINE=remotion`, \$0, 1080×1920) → Veo (only when `ANIMATION_ENGINE=veo`) → Local FFmpeg `animate_paper_still()` → Static still + CSS ease.
6. **Universal Last-Resort Override (`STILL_EXHAUSTED_FALLBACK`) when ALL image providers fail:**
   - **Photo-cutout looks (`y2k_scrapbook`, `collage`, `cinematic`):** default `stock_styled` (Pexels → Pixabay photo scored with `photo_only=True` and concise `<= 85`-char queries, composited via `stylize_stock_for_look()` into a 1080×1920 Y2K magazine cutout / Collage cutout / Cinematic grade, then animated by Remotion — falling back to `look_card` only if stock returns 0 items).
   - **All other generated looks:** default `look_card` (`render_look_fallback_still()` 1080×1920 look-matched card animated by Remotion, tagged `still_model="fallback_card"`, and queued in `nano_banana_queue.json` for later AI upgrade).
   - **Conservative override (`STILL_EXHAUSTED_FALLBACK=speaker_punch`):** stays cleanly on speaker with 12-frame punch-in + kinetic captions.

## Two-Way Notion Look Cards, Core Skills & Zero-Click Auto-Pull

All 13 1-Pager Look Bibles (`.agents/skills/story-looks/references/<look_id>.md`) and the 4 Core Studio Skills (`story-looks`, `shot-direction`, `caption-transcription`, `nano-banana-finish`) support **two-way sync with Notion** (`backend/app/services/knowledge_sync.py`):
- **Zero-Click Auto-Pull on Every Video Run:** Before generating a new video, running **Try Again**, or remaking a single scene (`build_compare`, `produce_scenes`, `make_picture`, `build_visual_lock`), `maybe_auto_pull_look(look_id)` checks Notion (fast 6s timeout, 15s TTL cache, fail-open) so any Notion edit takes effect automatically on the next video generation without clicking Sync.
- **Live `Director Notes` & `Live Runtime Notes` Injection:** Free-text notes entered in a Look Card's `Director Notes` column or in `story-looks` / `shot-direction` `Live Runtime Notes` are combined by `load_director_notes()` and injected directly into Claude's Visual Lock, scene-direction prompts (`direct_scene_prompt`), `look_brief()`, and Remotion choreography (`motion_card._prompt`), and invalidate cached visual locks/prompts whenever changed.
- **Server ↔ Notion Databases:** Auto-creates `"Story Looks Knowledge Base (13 Look Bibles)"` and `"Studio Skills (Core Playbooks)"` under `NOTION_PARENT_PAGE_ID`. All pulls validate 100%-positive Style DNA hygiene, preserve YAML frontmatter, and back up previous files under `backend/.private/knowledge_backups/`.
- **Interfaces:** Studio Keys UI (**Sync Look Cards (Two-Way)** / **Push 13 Looks + 4 Skills** / **Pull from Notion**), REST API (`/api/knowledge/looks`, `/api/knowledge/skills`, `PUT /api/knowledge/looks/{look_id}`, `POST /api/knowledge/notion/sync`, `POST /api/knowledge/notion/sync-skills`, `POST /api/knowledge/notion/webhook`), and MCP tools (`update_look_one_pager`, `sync_notion_look_bibles`).

## Do not

- Send a still or a move without the selected look card.
- Ask every look for cream paper cutout.
- Keep a paper-craft photo or a contact sheet on a flat vector line.
- Treat a trained paper-cut file as training for the other looks.
- Scrape Pexels or Pixabay into a training set.
- Upload ShotDeck, FilmGrab, unDraw, or current anime frames to a generative model.

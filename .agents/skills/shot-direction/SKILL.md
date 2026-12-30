---
name: shot-direction
description: >-
  One shot decision per spoken line for a short. Use before changing the story
  spine, paper-purple scenes, look overlays, the animation brief, the character
  bible, overlay placement, or the ease on a card.
---

# Shot direction

Speech sets the words and the time. The story and the overlay read the same decision for that line. `shot_direction.direct_lines` writes it onto each story line. The overlay does not invent a second plan.

## The decision

| Field | Meaning |
| --- | --- |
| `draw` | The line names a thing or a number. A greeting, a filler, or a feeling stays on the speaker. |
| `subject` | One thing, the first picture word in the line. A number stands in when the line has no thing. |
| `extra` | A second picture word, only when the line says one. |
| `cut` | `match` when this line shows the same thing as the previous drawn line. `cut` when the thing changes. `speaker` when nothing is drawn. |
| `anticipation` | A few frames of wind-up, only on a hook or a number. |
| `arc` | The path curves, only when the line says something travels or opens. |

Choose look is the pipeline input. The thirteen looks are paper cut, flat vector, kinetic captions, whiteboard, stock documentary, 3D clay, anime, comic, collage, infographic, cinematic, watercolor, and Y2K scrapbook. Each picture look draws or finds the story line, then moves it. Only the drawing style changes. Kinetic captions keep the spoken line. A finish is one clip for the video. The ease is the shared move: a punch settles in 12 frames, a word in 8. The shared look card is `look_brief` in `story-looks`: locked palette, turnaround, light, camera, reject check, motion, and the reference sources for that look. The still, the animation, the cast picture, and the stock review all send that card.

On Story, Merge with next joins this scene with the following scene, and Divide splits this scene at a spoken word. The spoken words stay. The captions stay. The scene editor keeps Characters, Action, Motion, and Words as the summary. Under them, one row per character: who, does, move, when, and a paper ink from the look. Characters are the people, animals, flowers, books, and other named things in the story. A generic role such as person walking in, and an abstract word such as five or lost, is not a character. The story also writes a character bible: one name and one drawn look per character, then one reference picture. The still prompt asks the image model to draw those named characters from that bible and the action on that line, in the selected look. The video model animates that still. A generated look keeps its still on the line. Stock documentary searches Pexels then Pixabay then Wikimedia with the story brief. A generated look uses that search only when no still came back. If the video model misses, the still itself is moved from the rows on that line. Kinetic captions keep the spoken line and do not take that picture path. Try again takes the previous story pictures off the video, then places the pictures from this story. While those pictures are still being made, Story and the main status line say this new story is still running. Each saved story shows the look it used, whether that run finished, and the last error when the run needs attention or did not finish. A placed overlay is a graphic, an animation, or both. Empty rows leave the line on the speaker. The first reading, Try again, and Start with this look write those rows, make the still and the animation for every line that has a scene, and place those pictures on the video. Each scene uses the characters of that story who act on its own spoken line. The same characters continue when the next line continues them. A word from another line does not become this scene's cast. When the cloud plan does not return, the spoken lines still name those characters. A line on the speaker is left alone.

## Still prompt and animation prompt

**Sent for this look** is the still prompt. **Sent for the animation** is the move prompt for that same line. On Story, Edit opens that prompt. Save prompt keeps the editor's text on the scene. The next Make the picture and the animation uses that saved text.

The animation prompt carries at least the same story, before, spoken, after, mapped cast, bible look, subject, action, and **On this line** detail as the still. It then tells the video model to keep those characters and to perform every Who, Does, Move, and When. A move brief that is only the four row fields is shorter than the look and is not sent as the animation.

`look_prompt` writes the still for the selected look. `paper_prompt` is the paper-cut still. `move_prompt` writes the animation from that same context. Both prompts send `look_brief` for the selected look. The compare stores `prompt` for the look and `animation_prompt` for the move. Read `story-looks` for the card of each look.

## On this line creates the animation

**On this line** is one row per character: Who, Does, Move, When.

Those rows create the animation. Veo and Krea read them inside `move_prompt`. Remotion reads them on the kinetic path. When the video model misses, `animate_paper_still` moves the still from those same Move values: walk across, wave, rise, drift out, or hold. A generic zoom that ignores the rows is not the animation.

## Mapped cast

Story names that mean the same people share one bible entry, one drawn look, one age, and one reference picture.

Girls, girl, daughter, daughters, toddler, toddlers, child, children, kid, and kids are one cast when they appear in the same story. Boys and sons map the same way. Parent and parents stay the names the story used when the bible already drew them as different looks.

When the story gives an age, that age stays on the mapped look. Girls already at three and four stay three and four when a later line says daughters.

`story_cast` and `follow_story` write the mapped name onto the line. `_picture_context` matches the bible and the reference picture by that mapped name. `make_cast_anchors` draws every bible character.

## Overlay placement (Face-Safe 4-Mode Short-Form System)

Every scene overlay MUST strictly avoid covering the speaker's face (unless it is an intentional `full_cutaway` B-roll scene) and stay inside Reels/Shorts/TikTok safe zones (`x: 6%–84%`, `y: 8%–79%`):

1. **`full_cutaway` (100% B-roll):** Full-bleed `1080×1920` animated scene for charts, meters, diagrams, and rich visual metaphors. Captions stay readable on top.
2. **`split_50_50` (True Face-Centered 50/50 Vertical Split):** Top `0%–50%` shows the animated scene with a crisp look-colored seam divider; bottom `50%–100%` **MUST reframe the speaker video centered vertically on `speaker_head_band` via `split_speaker_focus_y(head_band)`** in BOTH preview (`VideoViewer.tsx`) and FFmpeg export (`paint_look_effect` in `overlay_styles.py`). Never paint a top 50% overlay over an un-reframed speaker video, or it will slice through the speaker's head/eyes.
3. **`floating_card` (Face-Safe PiP Card):** Rounded `62%`-wide card with look-colored border and drop shadow. Always reads `speaker_head_band`: places the card **above `head_top - 0.02`** when `head_top >= 0.36` (or `head_bottom > 0.58`), otherwise **below `head_bottom + 0.02`** (clamped inside `y <= 0.79` above platform UI). Never overlaps the speaker's face.
4. **Speaker A-Roll:** Lines without a visual stay cleanly on the speaker for breathing room and eye contact.

Preview (`VideoViewer` + `LookEffect`), export (`paint_look_effect`), and Remotion (`ShortForm`) share the same `overlay_layout`, `speaker_focus_y`, and `focus_x/focus_y` contract. Decorative finishes (`film`, `light_leak`, etc.) must never block scene `0` at `0.00s`. Captions stay on their spoken safe-zone position.

## Where it is used

- **Ultra Claude Stage Routing (`editorial_planner.ultra_json` / `agy_json`):** On machines signed into Google AI Ultra via `agy`, high-leverage creative JSON stages route automatically through headless `agy -p --output-format json --json-schema` using:
  - `story_plan` (`tactile_explainer.py`): `claude-opus-5-5-medium`
  - `build_visual_lock` & `direct_scene_prompt` (`look_models.py`): `claude-sonnet-5-5-medium`
  - `write_motion` (`motion_card.py`): `claude-sonnet-5-5-low`
  - Studio film design/remix (`studio/agents.py`): `claude-sonnet-5-5-high`
  - Each stage has a per-family circuit breaker that falls back automatically to Ultra's separate Gemini pool (`gemini-4-neon-medium`) and then to direct HTTP `gemini_json` (`gemini-2.5-flash`). Vision QA (`review_still`, `media_search_service`) stays on fast direct HTTP `gemini_json`. Never pass personal `GEMINI_API_KEY` into `agy` subprocesses (BYOK disables third-party Claude models).
- **Universal 4-Gate Vision QA & Look Hygiene (ALL 13 Looks):** `compare_tracks.picture_reject_reason` always evaluates `letters`, `grid`, `wrong_look`, AND `wrong_subject` (passing `subject`, `action`, and `spoken`) so off-topic generic portraits/headshots from degraded free Flux fallbacks are rejected and routed to `nano_banana_queue.json`. `build_visual_lock` forbids specifying written text/lettering on props, `direct_scene_prompt` enforces action-first medium/full framing with props, and `make_scene` checks `prompt_look` so switching looks never reuses stale prompts from a prior look.
- **Universal Fallback & Last-Resort Override (`fallback_policy.py` / MCP `video-generation-pipeline`):** Stills run `Gemini Image API -> Cloudflare Flux-2-dev -> Automatic Headless Ultra Nano Banana (_agy_nano_banana_still with 503 breaker, BEFORE free Pollinations flux) -> Free Pollinations flux (4-Gate QA) -> Last-Resort Override`. When every external image provider is exhausted, `STILL_EXHAUSTED_FALLBACK` automatically applies `stock_styled` for photo-cutout looks (`y2k_scrapbook`, `collage`, `cinematic`) and `look_card` (`render_look_fallback_still()` animated by Remotion and tagged for Nano Banana upgrade) for all other generated looks (or `speaker_punch` override) — guaranteeing zero blank dead stretches.
- `build_story` writes the decision onto every line before any overlay runs.
- Paper cut reads `tactile-explainer`. The plan model names the subject and the action. The image model makes the picture.
- Every picture look uses the same story, mapped cast, still, and animation. The selected look only changes the drawing. `look_brief` is that drawing card. Kinetic captions are the type: the spoken word moves, then holds.
- Stock documentary finds a real picture for the story line. It does not invent a generated still first.
- A fixed chart (`flat_vector`, `scrapbook`, `flat_infographic`, `paper_craft`) is not placed.
- A frame (film, camera, live frame) is one still clip. A hit (confetti, storm, glitch, light leak) is one short clip. Neither is repeated on every line.

## Do not

- Rewrite the spoken line to make a better subject.
- Draw a thing from a fixed prop list. A word counts when the line says it and it is not a feeling or a setup.
- Give every line a wind-up, a travel path, and a new finish.
- Send a shorter animation brief than the still prompt.
- Animate a line without the Who, Does, Move, and When rows.
- Draw daughters as a new person when the story already drew those girls at a given age.
- Place the overlay on the speaker's face.

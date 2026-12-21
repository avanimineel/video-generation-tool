---
name: studio-design-engineering
description: >-
  Design and engineering practices for this talking-head studio, taken from how
  VEED's design and engineering teams ship a browser video product. Use before
  adding an editor option, caption style, brand control, audio pass, export
  shape, story version, or any step of that implementation plan.
---

# Studio design and engineering

Speech sets the words and the time. Design names the control. Engineering stores it on the project and draws one picture at a time. VEED's design lead is an interaction designer. Its engineering line runs from the co-founder who built the browser editor to a CTO who shipped Final Cut Pro, iMovie, and Clips. Use their skills on this studio. Do not copy their avatar, recorder, or full timeline.

Read this skill before a step below. Implement one step when asked. Leave the later steps unbuilt.

## Design skills

| Skill | What it requires here |
| --- | --- |
| One control, one job | The label says what happens to this video. Story, look, caption, sound, and export stay separate controls. |
| Editor language | Buttons say Save story, Clean voice, Export 9:16. They do not say paper purple, asset review, or storyline. |
| Caption is the brand | A muted viewer reads the caption first. Offer plain, highlight word, and pill. Size, colour, and position are the only extra controls. A spoken clause stays one caption. |
| Brand travels with the project | Logo, two colours, one end line, and one action are project fields. A look does not invent them. |
| Light studio | `bg-white`, `border-neutral-200`, `text-neutral-900`. Sidebar columns stay collapsible. |
| Empty, failure, undo | A missing logo, a failed clean, and a rejected cut each have a sentence and a way back. Errors stay selectable and have Copy. |
| Show the cut before it sticks | Silence, filler, denoise, and background replace are previews. The editor keeps or drops each one. |

## Engineering skills

| Skill | What it requires here |
| --- | --- |
| Speech is the source | A cut may remove time. It may not rewrite a line, drop a negation, or replace an accepted translation. |
| One picture at a time | A new layer skips seconds already held by stock, a look, or a story card. Evidence stock stays. |
| Persist on the project | The choice reloads with the project, the way `ai_ingestion.storyline` does. A later save keeps a value the browser did not send. |
| Preview, then commit | Denoise, filler cuts, and a new background render a review. Export uses the accepted take. |
| Same edit, many shapes | 9:16, 1:1, and 16:9 read one timeline. The face stays in frame. SRT is another shape of the same words. |
| Versions, not overwrites | Save story and Try again each keep a named plan. The first reading, Try again, and Start with this look make a still and an animation for each scene, then place those pictures on the video. While Try again is still making those pictures, Story and the main status line say this new story is still running. Each saved story shows the look it used, whether that run finished, and the last error when the run needs attention or did not finish. On Story, Merge with next and Divide change the scene spans. The spoken words and the captions stay. Save story keeps the plan and leaves the pictures already on the video. |
| Stock order | Pexels, then Pixabay, then Wikimedia. Wikimedia stays the fallback. |
| Picture from a model | A generated look asks `gemini-3.1-flash-image`, then Flux, then `veo-3.1-generate-preview`. Stock documentary searches Pexels, then Pixabay, then Wikimedia. The still prompt and the animation prompt share the story, mapped cast, bible age, On this line rows, and `look_brief` for the selected look. On Story, Edit saves a change to either prompt, and the next picture uses that saved text. The animation prompt is at least as complete as the still. Those rows create the move. The overlay sits in the top section and leaves the speaker visible. The caption keeps the spoken words. A missed still leaves the speaker. A finish is one clip. Kinetic captions keep the spoken line. Choose look offers twelve looks. Only the drawing style changes. Read `story-looks` for each look card: locked palette, turnaround, light, camera, reject check, motion, and reference sources. |

## Where this lands

- Captions: `CaptionReview`, caption styles, and the burn-in compositor.
- Story: `StoryReview` and `ai_ingestion.storyline`.
- Looks: `overlay_styles.py`, `look_models.py`, and `LookEffect.tsx`. Choose look is the home. Twelve looks feed the pipeline. Each look card lives in `story-looks` and `look_brief`: locked palette, turnaround, light, camera, reject check, motion, and reference sources. A generated look is a still from Gemini, then a move from Veo. Stock documentary finds a real picture, then moves it. The move prompt, the mapped bible, and the top-section overlay follow `shot-direction`. Kinetic captions keep the spoken line. A finish is one clip. A fixed chart is not placed. Placement already refuses a second picture on the same seconds.
- Picture search: `contextual-stock-pipeline`.
- Shot choice: `shot-direction`.
- Export: the burn-in renderer. Apple VideoToolbox when the machine has it.

## Implementation order

Do one step per change. Each step must reload with the project, keep the words, and leave an occupied time alone.

1. **Story versions.** A list of saved plans on the project. The one in use opens with the video. Applying a version is a separate action from saving it. On the project: `ai_ingestion.storyline.versions`, `active` (opens with the video), and `applied` (pictures on the video). Save story and Try again append a plan. Apply is the only editor action that places pictures. A later save that omits `versions` keeps the list.
2. **Caption styles.** Plain, highlight word, and pill. Size, colour, and position. No new line breaks.
3. **Logo and end card.** Logo file, two colours, one end line, one action, drawn after the last spoken line.
4. **Music under the voice.** A few licensed beds. Level is a control. The bed ducks while speech is present.
5. **Clean the voice.** A preview beside the original. The editor keeps one.
6. **Edit by deleting a caption.** Removing a line closes that span and shifts later graphics. Kept lines stay word for word.
7. **Silence and filler pass.** Each proposed cut is listed. The editor keeps or drops it. A name or a negation is not a candidate.
8. **Export shapes.** 9:16, 1:1, and 16:9 from the accepted edit, plus SRT. 4:5 waits until the face stays in frame.

## Do not

- Start a step before the one above it is on the project and can be reopened.
- Add a screen recorder, a multicam timeline, or an avatar that replaces the speaker.
- Run a model on export that the editor has not previewed.
- Stack a finish, a stock clip, and a story card on the same seconds.

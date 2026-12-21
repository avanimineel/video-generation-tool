---
name: story-looks
description: >-
  Shared details for the twelve story looks. Use before making a still, an
  animation, a cast picture, a stock review, or a look-training file, and before
  changing Choose look.
---

# Story looks

Choose look is the pipeline input. Every graphic and every animation reads the same look card from `look_models.look_brief`. The story, mapped cast, bible, and On this line rows stay the same. Only the drawing changes.

`look_prompt` writes the still. `move_prompt` writes the animation and repeats the look card. `make_cast_anchors` draws each bible character in that look. A stock review uses the same card. Train a look stores the drawing sentence and the look card. Weights are not written.

Paper cut is the look with bundled reference pictures and a trained file. The other looks use the built-in card until a trained file replaces the drawing sentence.

## The twelve looks

| Look | Source | Draw | Avoid |
| --- | --- | --- | --- |
| Paper cut | generate | One cream paper scene. Cut figures, soft shadow. Cream, slate, mustard, burnt orange. | Photoreal photo, flat vector poster, 3D clay, grid, sprite sheet, contact sheet. |
| Flat vector | generate | One flat vector scene. Clean shapes, even colour, simple faces. A book looks like a book. | Paper texture, paper-craft photo, photoreal skin, 3D shading, grid, sprite sheet, contact sheet. |
| Kinetic captions | type | The spoken word. No story still. | A generated picture, a stock photo, a paper board. |
| Whiteboard | generate | One marker drawing on a clean white board. Black line, a few colour accents. | Photoreal photo, paper cut, filled vector poster, grid, sprite sheet. |
| Stock documentary | stock | A real photo or clip. Pexels, then Pixabay, then Wikimedia. | Generated illustration, cartoon, paper cut, sprite sheet. |
| 3D clay | generate | One clay scene. Rounded forms, gentle studio light. | Flat vector, paper cut, photoreal human, grid, sprite sheet. |
| Anime | generate | One cel-shaded scene. Clean line, flat colour. | Photoreal photo, paper cut, 3D clay, grid, sprite sheet. |
| Comic | generate | One inked panel. Bold outlines, flat colour. No speech bubbles. | Photoreal photo, paper cut, letters, grid, sprite sheet. |
| Collage | generate | One collage scene of cut photos and paper scraps. | A single cartoon, unrelated scraps, grid, contact sheet. |
| Infographic | generate | One icon scene of the named objects and the action. | Photoreal photo, paper-craft photo, extra captions, grid, sprite sheet. |
| Cinematic | generate | One photoreal scene. Film light, shallow depth of field. | Cartoon, paper cut, flat vector, grid, sprite sheet. |
| Watercolor | generate | One painted scene. Soft wash, paper grain. | Hard vector, photoreal photo, paper cutout, grid, sprite sheet. |

Each picture is one scene. A grid, a sprite sheet, or a contact sheet of variations is not the look.

## Where the card is used

- Still: `look_prompt` sends the drawing sentence and `look_brief`.
- Animation: `move_prompt` repeats `look_brief` and keeps that look for the whole move.
- Cast picture: `make_cast_anchors` draws the bible character with the selected look.
- Stock review: `scene_review_brief` asks for the action and the selected look.
- Training: a promoted look file stores `style` and `brief`. Paper cut also stores the reference pictures.
- Cursor still: the reply draws the selected look from the prompt. It does not ask for cream paper on every look.

## Do not

- Send a still or a move without the selected look card.
- Ask every look for cream paper cutout.
- Keep a paper-craft photo or a contact sheet on a flat vector line.
- Treat a trained paper-cut file as training for the other looks.

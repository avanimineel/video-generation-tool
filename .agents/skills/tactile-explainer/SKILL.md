---
name: tactile-explainer
description: >-
  Cream paper explainer boards for paper cut. Use when changing paper-cut
  colours, gauges, bars, pills, or the torn caption strip.
---

# Tactile explainer

The look is drawn in code from `tactile_explainer.TOKENS`. The spoken line picks the board through `choose_board`. A wallet, a house, or a coin is not stored as an icon.

| Token | Use |
| --- | --- |
| `#F5F0E6` | The paper |
| `#FFFFFF` | A card, and the torn caption strip |
| `#E5B83B` | Mustard, the middle of a gauge, a short pill |
| `#3B6E9C` | Slate, the first paper piece |
| `#D97A36` | Burnt orange, the other side of a comparison |
| `#1E1E1E` | Ink |
| `#A39E93` | Words not yet spoken |

The studio choice `picture_plan` selects the plan. `story` sends every caption to the editorial Gemini model in one pass. It groups one idea and leaves a greeting on the speaker. `caption` asks the local Qwen model about one line. Neither prompt names a board type. A picture carries the characters, the action, the motion, and the words from that line. Characters are the people, animals, flowers, books, and other named things in the story. A later line keeps the same characters only when it continues them. A line with nothing copied stays on the speaker. The painter draws those named characters and eases each one on when the line names them.

The plan is saved on the project as `ai_ingestion.storyline`: one story sentence, why that order, and a reason on every line. **View story** opens that plan. **Save story** writes it onto the project and leaves the pictures already on the video. Open the same project later to edit that story. Update this video also places the pictures. Try again asks the selected model to write the plan once more, takes the previous story pictures off the video, then makes a still and an animation for every line that has a scene and places those pictures. A later project save keeps a story the browser did not send.

A picture from the story sits in the top section when that clears the speaker's head, otherwise in the lower section above the captions. The speaker stays visible. The figure moves in with the line. Captions stay on their spoken position.

Captions on the speaker use the white strip. The words and the times stay as spoken.

The picture is a still from `gemini-3.1-flash-image`, then `gemini-2.5-flash-image`, then Flux, and a move from `veo-3.1-generate-preview`, then `veo-2.0-generate-001`. The story first writes a character bible and one reference picture per character. Names that mean the same people share that look and that age: daughters keep the girls' drawn age when the story gave it. The still prompt and the animation prompt both carry the story, the mapped cast, the bible, and the On this line rows. The animation prompt is at least as complete as the still prompt. Those rows create the move. When this video selected paper cut, a paper still stays. Other generated looks draw the same story in their own style from `story-looks` and `look_brief`. The search looks online for a picture only when no still came back. If the video model misses, the still itself is moved from those rows. Kinetic captions keep the spoken line. Gemini is shown the paper-cut reference pictures for the paper, the cut edges, and the three inks, and told not to copy their abstract shapes. The still draws the named characters as recognizable paper-cut figures and objects. A trained file adds briefs whose words are already in a spoken line. The model is not asked to draw words. A missed still leaves the speaker. A finish is a clip, not a drawing. Weights are not written. Read `shot-direction` before changing this path.

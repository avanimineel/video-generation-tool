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

The studio choice `picture_plan` selects the plan. `story` sends every caption to the editorial Gemini model in one pass. It groups one idea, leaves a greeting on the speaker, and orders a comparison or a chart before the speaker returns. `caption` asks the local Qwen model to name one board per line. The code does not decide that a word becomes a chart. It draws the kind the selected model named, and only when every label is copied from that caption. No reply leaves the speaker with no board.

The plan is saved on the project as `ai_ingestion.storyline`: one story sentence, why that order, and a reason on every line. **View story** opens that plan. Update this video keeps an edited line. Try again asks the selected model to write the plan once more.

The painter can draw `card`, `pill`, `line`, `gauge`, `bars`, and `choice`. A card and a pill leave the speaker visible. A gauge, the bars, a choice, and a line fill the frame with cream paper.

Captions on the speaker use the white strip. The words and the times stay as spoken.

Do not train a model on a reference film. Do not ask an image model to draw the chart or the caption.

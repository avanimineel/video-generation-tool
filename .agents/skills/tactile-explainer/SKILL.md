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

`gauge` when the line compares two sides. `bars` when it raises one thing and lowers another. `pill` when the line is a short number. Otherwise one cut piece of the spoken thing.

Captions on the speaker use the white strip. The words and the times stay as spoken.

Do not train a model on a reference film. Do not ask an image model to draw the chart or the caption.

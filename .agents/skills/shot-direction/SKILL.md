---
name: shot-direction
description: >-
  One shot decision per spoken line for a short. Use before changing the story
  spine, paper-purple scenes, look overlays, or the ease on a card.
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

Paper cut sends the subject and the action to the image model, then the video model. A finish is one clip for the video. Kinetic captions keep the spoken line. The ease is the shared move: a punch settles in 12 frames, a word in 8.

The scene editor keeps Characters, Action, Motion, and Words as the summary. Under them, one row per character: who, does, move, when, and a paper ink from the look. Characters are the people, animals, flowers, books, and other named things in the story. A generic role such as person walking in, and an abstract word such as five or lost, is not a character. The story also writes a character bible: one name and one drawn look per character, then one reference picture. The still prompt asks the image model to draw those named characters from that bible and the action on that line. The video model animates that still. When the selected look is paper cut, a paper still stays on the line. The search looks online for a picture, Pexels then Pixabay then Wikimedia, only when no paper still came back. If the video model misses, the paper still itself is moved. A stock clip is not the paper-cut animation. Kinetic captions keep the spoken line and do not take that paper path. Try again takes the previous story pictures off the video, then places the pictures from this story. A placed overlay is a graphic, an animation, or both. Empty rows leave the line on the speaker. The first reading, Try again, and Start with this look write those rows, make the still and the animation for every line that has a scene, and place those pictures on the video. Each scene uses the characters of that story who act on its own spoken line. The same characters continue when the next line continues them. A word from another line does not become this scene's cast. When the cloud plan does not return, the spoken lines still name those characters. A line on the speaker is left alone.

## Where it is used

- `build_story` writes the decision onto every line before any overlay runs.
- Paper cut reads `tactile-explainer`. The plan model names the subject and the action. The image model makes the picture.
- Paper cut is the picture look. The subject and the action go to the image model, then the video model. Kinetic captions are the type: the spoken word moves, then holds.
- A fixed chart (`flat_vector`, `scrapbook`, `flat_infographic`, `paper_craft`) is not placed.
- A frame (film, camera, live frame) is one still clip. A hit (confetti, storm, glitch, light leak) is one short clip. Neither is repeated on every line.

## Do not

- Rewrite the spoken line to make a better subject.
- Draw a thing from a fixed prop list. A word counts when the line says it and it is not a feeling or a setup.
- Give every line a wind-up, a travel path, and a new finish.

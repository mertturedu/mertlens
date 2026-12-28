# What was tried

Measured on one Mac (M5 Pro, 24 GB), with a few dozen pictures per round and one AI reviewer. Treat small differences as noise.

## Blind scores (0-10)

| Round | Plain prompt | With the director | Z-Image scene, then face transfer | Real amateur photos |
|---|---|---|---|---|
| 1 | 4.3 | 4.9 | 5.2 | 7.4 |
| 2, after fixing flaws | - | 4.9 | 4.4 | 6.7 |
| Same scenes and seeds | 4.6 | 5.0 | - | 7.3 |

## Worked

- A "director" in code (`kod/yonetmen.py`) that varies gaze, distance, light and clutter. Without it everybody smiles at the camera.
- Removing the pose the language model adds on its own, unless you asked for it.
- Exposure control after generation for scenes that come out too bright.
- Comparing the portrait with every face in a scene, not only the largest one.

## Did not work

- Letting `gemma3:12b` pick the better of two candidates: it could not tell real photos from generated ones.
- Drawing every scene with Z-Image and moving the face in afterwards: slower, and not better in the second round.
- "Old phone" wording in scene prompts, and a second texture pass.

## Still open

- Scenes are smooth and bright, signs are unreadable, hands holding tools are sometimes wrong.
- Ideas: a larger scene model, or an amateur-photo LoRA for FLUX.2 klein.

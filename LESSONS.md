# What was tried

Measured on one Mac (M5 Pro, 24 GB), with a few dozen pictures per round and one AI reviewer. Treat small differences as noise.

## Blind scores (0-10)

**Correction:** the last column below was once labelled as real photos. It is a set of synthetic pictures from another generator, used as a quality reference. Real photographs were only used in the final round, further down.

| Round | Plain prompt | With the director | Z-Image scene, then face transfer | Synthetic reference set |
|---|---|---|---|---|
| 1 | 4.3 | 4.9 | 5.2 | 7.4 |
| 2, after fixing flaws | - | 4.9 | 4.4 | 6.7 |
| Same scenes and seeds | 4.6 | 5.0 | - | 7.3 |
| New scene prompt and face crop (different scene set, raw output) | 4.6 before | 5.3 after | | 7.8 |

Final round, 45 pictures, three judges: 18 real photos **9.5**, portraits **3.2**, klein scenes **2.7**, Z-Image scenes with face transfer **2.5**.

A third-party detail LoRA for FLUX.2 klein (Consistence Edit) scored the same (5.2) and lowered face similarity from 0.67 to 0.59, so it is not used.

## Latest recipe

Changes that made pictures look more like photographs, judged by eye first and then by AI judges:

- No realism LoRAs. A short prompt written like a photo caption, without words about quality, skin or cameras.
- Draw at 1344 px and scale down to 1024.
- Backgrounds made of one or two large things. Signs, framed pictures, clocks, shelves and distant people come out melted.
- Naming a phone in the prompt drew a stray hand holding one.

Blind scores (6 portraits, 2 judges): real photos 9.6, this recipe 3.5, earlier settings 1.1 to 2.5.

Tried and dropped: "direct flash, not posing" wording (every face came out mid-sentence, 1.3). Qwen-Image-2512 with an 8-step LoRA looked best to the eye but scored 1.1 (4 pictures), needed 27 GB of memory and 3 to 12 minutes a picture.

## Worked

- Listing every requested detail first and letting code put it into the prompt: in long, messy requests nothing was lost (44 of 44 checks).
- Giving the scene model a head-and-shoulders crop instead of the whole portrait, and removing director lines that invited a second person or hand.

- A "director" in code (`kod/yonetmen.py`) that varies gaze, distance, light and clutter. Without it everybody smiles at the camera.
- Removing the pose the language model adds on its own, unless you asked for it.
- Exposure control after generation for scenes that come out too bright.
- Comparing the portrait with every face in a scene, not only the largest one.

## Did not work

- Letting `gemma3:12b` pick the better of two candidates: it could not tell real photos from generated ones.
- Drawing every scene with Z-Image and moving the face in afterwards: slower, and not better in the second round.
- "Old phone" wording in scene prompts, and a second texture pass.

## First blind picks by the owner (30 December 2026)

One viewer, 16 baseline frames, sides hidden. Small; a lead to test, not a result.

- Face transfer: the frame without it was preferred 5 times, with it 2, no difference 1 (p = 0.45).
- Finishing: finished preferred 4 times, raw 1, no difference 8, both bad 3.
- Marked "would pass as real": 4 pictures. The picker then asked this only about the chosen side, so unmarked frames do not count as failures (fixed: it now asks about both).
- Most ticked complaint: background blank, blurred or too tidy; then too sharp or professional.

## Face moved onto the wrong person

In one pair frame the face check ranked a bearded companion (0.49) above the main person (0.40), so the face went to the companion and the frame held twins. The check did not catch it. Now the prompt says where the main person stands and that face is chosen unless another beats it by 0.2. Not yet checked on newly drawn frames.

## Light that follows the scene

One fixed sentence ("low sun from one side") was replaced by a sentence chosen from the scene, time and weather (`kod/isik.py`). Blind picks: new 10, old 2, no difference 1, both bad 3 (p = 0.039). The prompt change also redraws pose and background, so not all of the gain is the light.

## Weather, indoor light, capture device, real-photo data (1 January 2027)

- Weather and indoor light now vary per frame (`kod/isik.py`), the finishing step imitates different devices (`kod/kamera.py`), companions differ in hair, beard and glasses.
- About 550 openly licensed photos were looked at (never used as model input or published). Taken from them: more overcast and shade outdoors, more flash at night, cluttered rooms instead of blank walls.
- Five before/after pairs: the owner preferred the new side. Not blind, so a lead, not a measured result.
- Background blur did not respond to any prompt wording.

## Eyes on downward glances

Face transfer lifts eyes that look down at work. Pasting the scene's eyes back doubled brows on turned heads, so such frames now skip the transfer and keep the scene's own face. Cost: that face resembles the identity portrait less.

## Still open

- Scenes are smooth and bright, signs are unreadable, hands holding tools are sometimes wrong.
- Ideas: a larger scene model, or an amateur-photo LoRA for FLUX.2 klein.

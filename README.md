# MertLens

Type a person in Turkish, get several photos of that person that look like ordinary phone pictures. It runs on your own Mac, by **Mert Türedü**.

[See the samples](https://mertturedu.github.io/mertlens/) · [Models on Hugging Face](https://huggingface.co/mertturedu/mertlens) · [Türkçe](README.tr.md)

![Nine generated photos of three fictional people](docs/samples/grid.jpg)

*All people above are fictional and generated. Each row is one person.*

## What you need

| | |
|---|---|
| Computer | Apple Silicon Mac. Tested on an M5 Pro with 24 GB of memory (peak use about 12 GB); less memory is not tested. |
| Tools | [Homebrew](https://brew.sh), then `brew install uv ollama` |
| Download | about 29 GB: 20 GB of image models, 8 GB for the local language model, 1 GB of Python packages |
| Account | a free Hugging Face account, to accept the access conditions once |

## 12-photo sets

`/set 36 yaşında erkek bir mimar, İzmir` draws one fictional adult through a whole day: several places, distances, selfie types and poses.

![Twelve generated frames of one fictional person](docs/samples/set.jpg)

*Fictional and generated. Known flaws in this run: in two frames the companion holds the object meant for the main person, and one close-up looks older.*

The code now also carries Linux and Windows paths (`kur.ps1`, `gereksinim-*.txt`). They have never run on real Linux or Windows hardware, and the image model installer covers the Mac only.

## Install

First open the [model page](https://huggingface.co/mertturedu/mertlens), log in and accept the access conditions. Then:

```bash
git clone https://github.com/mertturedu/mertlens && cd mertlens
uv venv --python 3.13 .venv && uv pip install --python .venv/bin/python -r gereksinim.txt
.venv/bin/hf auth login
sh kur.sh
```

## Use

The tool understands Turkish.

```bash
./ciz start
```

```
30 yaşında gözlüklü bir mimar, İzmir, 4 fotoğraf     a new person, 4 photos with the same face
Deniz'e sahilde bir fotoğraf daha ekle               one more photo of a saved person
3 numarayı yeniden yap, bu sefer gülsün              redo photo 3, smiling this time
kahve ve simit fotoğrafı, 2 tane                     pictures without people
```

Words such as "son resim" (the last picture) make the next request work on the last one drawn.

One line without the prompt screen: `./ciz "41 yaşında bir balıkçı, Trabzon, 3 fotoğraf"`.

Type `/` and the commands appear with a short explanation (↑↓ select, Tab complete, Enter run). `/settings` explains every setting and every choice. `/language` switches the menus and messages between Turkish and English; requests are still written in Turkish. Every command also has its Turkish name.

| In the prompt screen | |
|---|---|
| `/help` | what you can type |
| `/settings` | all settings, with explanations |
| `/setting count 3` | photos per person (1-8) |
| `/setting quality fast` | smaller and faster |
| `/setting ratio portrait` | phone-shaped pictures (`square` is the default, `landscape` also) |
| `/setting style plain` | plain poses; `candid` (default) catches people mid-moment |
| `/place` `/people` `/distance` | where, how many people, how close (`auto`, `close`, `waist`, `full`, `far`) |
| `/questions` | ask about what is missing (`on`, `detailed`, `off`) |
| `/list` `/show` `/open` | saved people, view photos, open the folder |
| `/quit` | quit |

**Only the photo, by default.** A new person takes one drawing pass (about 35 s at 768 px on the test Mac) and the finished photo opens. These are off until you turn them on in `/settings`: a separate face portrait (`face`: keeps the face better later, several times slower), a contact sheet of all shots (`sheet`), the person card and plan (`info`), and a confirmation before drawing (`approve`).

**It asks only what is missing.** `bir kız parkta kitap okuyor` is drawn right away; `kitap okuyor` asks woman or man, and where. The people you already made are listed under that question, so you can pick one and get a new photo with the same face. Enter keeps the choice automatic.

Pictures land in `cikti/`. On the test Mac three 1024 px photos took about 4 minutes (a redrawn frame adds about a minute).

## High quality mode

```bash
KALITE=1 sh kur.sh        # once, 6 GB more
./ciz --kaliteli start    # or /ayar kalite yuksek
```

Scenes and portraits are then drawn by the undistilled Z-Image (30 steps), and Z-Image Turbo redraws much of the result, keeping its layout. It is much slower: several minutes a picture plus the face step, about 10 minutes on a busy 24 GB Mac. This mode is experimental and has been judged by eye on only a few pictures.

## It tells you what it understood

With `info` turned on, a box lists every detail it took from your sentence, so you can correct it. Long, messy descriptions work too; you can name what goes in each photo ("ilk fotoğrafta…, ikincide…").

## Drop in a picture it made

Drag a picture that MertLens drew (a copy is fine) into the terminal and say what you want: `bu kişinin 3 farklı karesi: kafede, parkta, evde`. The file is only used to find which saved person it is; new frames are drawn from that person's own portrait. A photo MertLens did not draw is refused.

## Scenes

The portrait model draws the whole scene, then the scene model changes only the face to match the portrait. `/ayar sahne klasik` switches back to the old way (steadier face, more artificial look).

To change something in the same picture, start with `düzenle:` ("edit"): `düzenle: tişörtü kırmızı olsun`. The original stays; the result goes to `duzen/`.

## People together

Some frames of a set show the person with others: `ailesi ve arkadaşlarıyla` (with family and friends) sets who, and lively places are used. The portrait is always alone, and companions are invented adults.

![Six generated frames of two fictional people with companions in busy places](docs/samples/groups.jpg)

Companions now pose together or share a task. In the latest blind test AI judges gave real group photos about 9.6 out of 10, published samples of the leading image products 2.3 and MertLens frames 2.8, and took none of the generated ones for real. The most common tell for MertLens frames is over-etched skin.

Light now follows the scene: low sun outdoors, window light indoors, a ceiling bulb or shop windows in the evening, flat light when overcast. In a blind comparison the owner preferred it to the old fixed sentence in 10 of 12 decided pairs (p = 0.039, a small sample). Eight scenes of the fixed test set with this recipe (second seed of each, none picked out):

![Eight generated frames from the fixed test set, fictional people](docs/samples/current.jpg)

In group frames the main person is now asked to stand on the left or in the middle, the face is moved onto the face at that place, and a frame is redrawn if the face went to a neighbour. This is covered by tests; it has not yet been checked on newly drawn frames.

## How it works

1. A local language model (`gemma3:12b` in Ollama) turns your Turkish sentence into a plan.
2. [Z-Image Turbo](https://huggingface.co/Tongyi-MAI/Z-Image-Turbo) draws the portrait, larger than needed, from a short photo-caption prompt; it is then scaled down.
3. The same model draws each other scene whole, then [FLUX.2 klein 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B) changes only the face, guided by a head-and-shoulders crop of that portrait.
4. A face check compares every scene with the portrait and draws it again when the face drifted.

After the download no picture and no text leaves your computer.

## How real is it?

Good at a glance, not more. AI judges (models, not people) scored pictures from 0 to 10 without knowing their source, next to real photographs. In the latest round (January 2027, two judges, 12 new scenes in everyday places) real photos got **9.5** and MertLens frames **2.5**; every generated frame was told apart. The first 12 scenes of the same test scored 2.9. An earlier round of six plain-background portraits scored 3.5. Changing the prompt wording, the sampler or the background people did not move the score, so the likely limit is the model itself (not checked against another model). The usual tells are waxy skin, garbled text and screens, and staged poses.

![Eight frames from the latest blind test, fictional people](docs/samples/latest.jpg)

Details of earlier rounds are in [LESSONS.md](LESSONS.md).

## Judge it yourself

Two folders of frames with the same file names, shown side by side without telling you which is which:

```bash
.venv/bin/python deney/sinav/secici.py FOLDER_A FOLDER_B --ad round1 --tekrar 2 --ac
```

You pick the more photo-like one, say what bothered you and which of the two could pass as real; a sign test at the end says whether the difference is more than chance. `deney/sinav/` also holds a fixed set of 8 scenes (`sinav.json`) and `sinav_ciz.py <name>`, which draws it, so two settings can be compared on the same prompts and seeds. The picker's screen is in Turkish.

## Rules built in

Everything that changes the result (limits, prompt wording, lists, thresholds, numbers) is in `kod/kurallar.py`; the top of the file lists its sections. Typed requests and engine request files are not kept on disk.

- Only fictional adults. People under 23 and anything about children are refused.
- No sexual or nude pictures.
- No real or famous people. The tool never takes your own photo of someone as a face source.
- Every picture is marked as synthetic in its metadata. Keep the mark, and tell people the pictures are generated.

These rules live in `kod/kurallar.py`. They reduce misuse; they cannot make it impossible.

## Credits and licence

Apache-2.0, copyright 2026 Mert Türedü. The models belong to their authors and are credited in [NOTICE](NOTICE).

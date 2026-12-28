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

One line without the prompt screen: `./ciz "41 yaşında bir balıkçı, Trabzon, 3 fotoğraf"`.

| In the prompt screen | |
|---|---|
| `/yardim` | help |
| `/ayar adet 3` | photos per person (1-8) |
| `/ayar kalite hizli` | smaller and faster |
| `/ayar oran dikey` | phone-shaped pictures (`kare` square is the default, `yatay` landscape) |
| `/ayar stil sade` | plain poses; `amator` (default) catches people mid-moment |
| `/liste` `/goster` `/ac` | saved people, view photos, open the folder |
| `/cik` | quit |

Pictures land in `cikti/`. On the test Mac three 1024 px photos took 1 minute 40 seconds.

## It tells you what it understood

Before drawing, a box lists every detail it took from your sentence, so you can correct it. Long, messy descriptions work too; you can name what goes in each photo ("ilk fotoğrafta…, ikincide…").

## Drop in a picture it made

Drag a picture that MertLens drew (a copy is fine) into the terminal and say what you want: `bu kişinin 3 farklı karesi: kafede, parkta, evde`. The file is only used to find which saved person it is; new frames are drawn from that person's own portrait. A photo MertLens did not draw is refused.

## Scenes

The portrait model draws the whole scene, then the scene model changes only the face to match the portrait. `/ayar sahne klasik` switches back to the old way (steadier face, more artificial look).

To change something in the same picture, start with `düzenle:` ("edit"): `düzenle: tişörtü kırmızı olsun`. The original stays; the result goes to `duzen/`.

## How it works

1. A local language model (`gemma3:12b` in Ollama) turns your Turkish sentence into a plan.
2. [Z-Image Turbo](https://huggingface.co/Tongyi-MAI/Z-Image-Turbo) with two realism LoRAs draws the portrait.
3. [FLUX.2 klein 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B) draws the other scenes from a head-and-shoulders crop of that portrait, so the face stays the same and the pose does not.
4. A face check compares every scene with the portrait and draws it again when the face drifted.

After the download no picture and no text leaves your computer.

## How real is it?

AI judges (models, not people) scored pictures from 0 to 10 without knowing where they came from. In the one round that used real photographs (18 openly licensed amateur photos, three judges) the real ones scored **9.5** and MertLens **2.5 to 3.2**: the judges told every picture apart. The same few faces appeared in many scenes there, which makes it a hard test. **Correction:** an earlier version of this page said real photos got 7.8 and MertLens 5.3. That comparison set was synthetic pictures from another generator, not real photos. Details are in [LESSONS.md](LESSONS.md).

## Rules built in

- Only fictional adults. People under 23 and anything about children are refused.
- No sexual or nude pictures.
- No real or famous people. The tool never takes your own photo of someone as a face source.
- Every picture is marked as synthetic in its metadata. Keep the mark, and tell people the pictures are generated.

These rules live in `kod/kurallar.py`. They reduce misuse; they cannot make it impossible.

## Credits and licence

Apache-2.0, copyright 2026 Mert Türedü. The models belong to their authors and are credited in [NOTICE](NOTICE).

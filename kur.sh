#!/bin/bash
# Kurulum: brew install uv ollama && .venv ve modeller için: sh kur.sh
set -euo pipefail
cd "$(dirname "$0")"
export HF_HUB_DISABLE_TELEMETRY=1 DO_NOT_TRACK=1

[ -x .venv/bin/python ] || uv venv --python 3.13 .venv
uv pip install --python .venv/bin/python -r gereksinim.txt

if ! .venv/bin/hf auth whoami >/dev/null 2>&1; then
  echo "Once https://huggingface.co/mertturedu/mertlens sayfasinda erisimi kabul edin, sonra: .venv/bin/hf auth login"
  exit 1
fi

# indir <kaynak> <surum> <klasor>: kaynağın o sürümü, mertturedu/mertlens base/ altından iner
indir() { .venv/bin/hf download mertturedu/mertlens --include "base/$3/*" --local-dir .; }
indir mflux-community/z-image-turbo-mflux-q8 4ccff28917346aa9daae49cd3c477cf5260a242c z-image-turbo-q8
indir mflux-community/flux2-klein-4b-mflux-q8 755dc213d6767d4a4eae9291dd3f6e829454177e flux2-klein-4b-q8
# İsteğe bağlı "kalite yuksek" modu (6 GB): KALITE=1 sh kur.sh
if [ "${KALITE:-}" = 1 ]; then
  dis_indir() { .venv/bin/hf download "$1" "${@:4}" --revision "$2" --local-dir "modeller/$3"; }
  dis_indir mflux-community/z-image-base-mflux-q8 8a2ba71f8eac8eeea22cc1d58003a1e75f8cc468 z-image-base-q8 --include "transformer/*"
  for parca in text_encoder tokenizer vae; do ln -sfn "../z-image-turbo-q8/$parca" "modeller/z-image-base-q8/$parca"; done
fi
indir opencv/face_detection_yunet 3cc26e7f1014a5ee5d74a42acee58bafc9d0a310 yuz-bul
indir opencv/face_recognition_sface 3d7082438a6e4551e840c9b2bb60b71e8da4b524 yuz-tani

BEYIN=gemma3:12b
if [ ! -f "$HOME/.ollama/models/manifests/registry.ollama.ai/library/${BEYIN%:*}/${BEYIN#*:}" ]; then
  ollama serve >/dev/null 2>&1 & SUNUCU=$!
  trap 'kill $SUNUCU 2>/dev/null || true' EXIT
  sleep 3
  ollama pull "$BEYIN"
fi
echo KURULDU

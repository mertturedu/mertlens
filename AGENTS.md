# Guide for AI assistants

Help the person install and use MertLens.

1. Check for an Apple Silicon Mac, about 35 GB of free disk and `brew install uv ollama`.
2. The person accepts the access conditions at https://huggingface.co/mertturedu/mertlens themselves and runs `.venv/bin/hf auth login` themselves. Never ask for or print their token.
3. Run `sh kur.sh`, then `./ciz --deneme "30 yaşında bir mimar"` to see the plan without drawing.
4. Run tests with `.venv/bin/python -m unittest discover -s testler`.

Keep the rules in `kod/kurallar.py` and `kod/uret.py`: fictional adults only, no sexual content, no real people, pictures stay marked as synthetic.

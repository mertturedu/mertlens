"""Tur 7 verisinden sonra: beş yeni sahnede önce/sonra."""

import json
import sys
from pathlib import Path

import sinav_kur as s

s.KISILER = {
    "p1": (31, "kadin", "Mersin", {"sac": "wavy chestnut hair to the shoulders", "gozluk": ""}),
    "p2": (47, "erkek", "Eskişehir", {"sac": "short dark hair with grey sides", "sakal": "a short trimmed beard", "gozluk": "rectangular glasses"}),
    "p3": (29, "erkek", "Trabzon", {"sac": "thick dark hair swept to one side", "sakal": "light stubble", "gozluk": ""}),
}
s.SAHNELER = {
    **{f"i{n}": ("kimlik", f"p{n}", "portre", {"sahne": "a plain room by a window", "kiyafet": "a plain grey t-shirt"}, 5000 + n, 6000 + n)
       for n in (1, 2, 3)},
    "q1": ("akşam ofiste", "p2", "sahne",
           {"sahne": "a shared office in the evening", "kiyafet": "a grey knitted sweater", "hareket": "reading a printed page at the desk"}, 5101, 6101),
    "q2": ("akşam lokantada iki kişi", "p1", "sahne",
           {"sahne": "a small neighbourhood restaurant in the evening", "kiyafet": "a dark green blouse", "eslik": "arkadas:1"}, 5102, 6102),
    "q3": ("akşam salonda", "p3", "sahne",
           {"sahne": "a living room in the evening", "kiyafet": "a navy sweatshirt", "hareket": "standing by the sofa holding a glass of tea"}, 5103, 6103),
    "q4": ("akşam mutfakta", "p1", "sahne",
           {"sahne": "a small home kitchen in the evening", "kiyafet": "a white t-shirt and jeans", "hareket": "stirring a pot on the stove"}, 5104, 6104),
    "q5": ("gündüz atölyede", "p3", "sahne",
           {"sahne": "a bicycle repair workshop", "kiyafet": "a brown work jacket", "hareket": "fixing a wheel on a bicycle stand"}, 5105, 6105),
}

if __name__ == "__main__":
    ogeler = [s.kur(k) for k in s.SAHNELER]
    Path(sys.argv[1]).write_text(json.dumps({"surum": 1, "sahneler": ogeler}, ensure_ascii=False, indent=2), encoding="utf-8")

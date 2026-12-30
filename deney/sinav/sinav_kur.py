"""Sabit sınav setini stüdyonun kendi istem kurucularıyla yazar (yalnız CPU)."""

import json
import os
import random
import sys
from pathlib import Path

BURASI = Path(__file__).resolve().parent
STUDYO = Path(os.environ.get("STUDYO") or BURASI.parents[1])
sys.path.insert(0, str(STUDYO / "kod"))
for ad in ("STUDYO_KALITE", "STUDYO_STIL", "STUDYO_ORAN"):
    os.environ.pop(ad, None)

import ciz
import kisi
import kurallar
import yuz_aktar

KISILER = {
    "p1": (29, "kadin", "İzmir", {"sac": "shoulder-length wavy dark brown hair", "gozluk": ""}),
    "p2": (44, "erkek", "Bursa", {"sac": "short salt-and-pepper hair", "sakal": "short greying stubble", "gozluk": ""}),
    "p3": (56, "kadin", "Ankara", {"sac": "chin-length hair with grey roots", "gozluk": "thin metal-framed glasses"}),
    "p4": (27, "erkek", "Antalya", {"sac": "curly black hair", "sakal": "clean-shaven chin and jaw", "gozluk": ""}),
}
# id: (başlık, kişi, tür, kare, tohum1, tohum2)
SAHNELER = {
    "k1": ("yakın portre, balkon", "p1", "portre",
           {"sahne": "a small balcony with laundry and flower pots", "kiyafet": "a faded olive sweatshirt"}, 1101, 2101),
    "k2": ("küçük yüz, eller işte, çiçek tezgâhı", "p1", "sahne",
           {"sahne": "a neighbourhood flower stall with buckets of cut flowers on the pavement",
            "kiyafet": "a denim jacket over a white t-shirt", "hareket": "tying a bunch of flowers with string, body turned sideways",
            "kadraj": "from a few steps away, the person left of centre"}, 1102, 2102),
    "k3": ("yakın portre, ofis", "p2", "portre",
           {"sahne": "a plain office corner with a window and papers on a desk", "kiyafet": "a creased light blue shirt"}, 1103, 2103),
    "k4": ("iki kişi, çay bahçesi", "p2", "sahne",
           {"sahne": "a tea garden with small tables and other customers", "kiyafet": "a brown knitted sweater",
            "eslik": "arkadas:1"}, 1104, 2104),
    "k5": ("yakın portre, mutfak", "p3", "portre",
           {"sahne": "a small home kitchen with a crowded counter", "kiyafet": "a beige cardigan over a plain top"}, 1105, 2105),
    "k6": ("üç kişi, akşam sofrası", "p3", "sahne",
           {"sahne": "a crowded dining table in a small home in the evening", "kiyafet": "a dark green jumper",
            "eslik": "arkadas:2", "isik": "one warm ceiling lamp in the evening"}, 1106, 2106),
    "k7": ("yakın portre, dükkân önü", "p4", "portre",
           {"sahne": "a pavement outside a small shop", "kiyafet": "a dark green zip jacket"}, 1107, 2107),
    "k8": ("kalabalık sokak, kapalı hava, tabela riski", "p4", "sahne",
           {"sahne": "a busy pedestrian street in the city centre with people walking past storefronts",
            "kiyafet": "a grey padded jacket", "hareket": "walking with a cloth shopping bag in one hand",
            "isik": "flat overcast daylight"}, 1108, 2108),
}


def kayit(anahtar, no):
    yas, cinsiyet, sehir, sabit = KISILER[anahtar]
    gorunum = kisi.gorunum_tamamla({}, yas, cinsiyet, random.Random(400 + no)) | sabit
    return {"isim": "X", "kod": f"sinav-{anahtar}", "yas": yas, "cinsiyet": cinsiyet, "sehir": sehir, "gorunum": gorunum}


def kur(kimlik):
    baslik, anahtar, tur, alanlar, tohum1, tohum2 = SAHNELER[kimlik]
    k = kayit(anahtar, list(KISILER).index(anahtar))
    kare = {"no": int(kimlik[1:]), "baslik": baslik, "sahne": "", "kiyafet": "", "hareket": ""} | alanlar
    boyut = [1024, 1024]
    oge = {"id": kimlik, "baslik": baslik, "kisi": anahtar, "tur": tur, "yas": k["yas"], "tohumlar": [tohum1, tohum2]}
    if tur == "portre":
        oge["istem"] = ciz.isik_ekle(kisi.portre_prompt(k, ciz.ilk_portre(kare)), k, kare)
    else:
        oge["istem"] = ciz.isik_ekle(kisi.zemin_prompt(k, kare), k, kare)
        grupta = bool(ciz.eslik.coz(kare.get("eslik"))[1])
        oge["konum"], oge["adet"] = kisi.asil_konumu(k, kare)
        if grupta:
            boyut = list(ciz.grup_boyutu())
        oge["yuz_istemi"] = yuz_aktar.istem(bool(k["gorunum"].get("gozluk")), grupta, kisi.yuz_ifadesi(k, kare))
    oge["boyut"] = boyut
    for alan in ("istem", "yuz_istemi"):
        if alan in oge:
            kurallar.prompt_denetle(oge[alan])
    return oge


if __name__ == "__main__":
    ogeler = [kur(k) for k in SAHNELER]
    hedef = Path(sys.argv[1]) if len(sys.argv) > 1 else BURASI / "sinav.json"
    hedef.write_text(json.dumps({"surum": 1, "sahneler": ogeler}, ensure_ascii=False, indent=2), encoding="utf-8")
    for o in ogeler:
        print(o["id"], o["tur"], o["boyut"], o["yas"], len(o["istem"].split()), "kelime |", o["baslik"])

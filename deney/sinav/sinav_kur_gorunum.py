"""Hava, iç mekân ışığı ve çeken cihaz denemesi için yeni sahneler. STUDYO başka bir kod kopyasını gösterebilir."""

import json
import sys
from pathlib import Path

import sinav_kur as s

s.KISILER = {
    "p1": (33, "kadin", "Antalya", {"sac": "long straight black hair tied back", "gozluk": ""}),
    "p2": (51, "erkek", "Ankara", {"sac": "thinning grey hair", "sakal": "a thick grey moustache", "gozluk": ""}),
    "p3": (26, "kadin", "İstanbul", {"sac": "short curly auburn hair", "gozluk": "round tortoiseshell glasses"}),
    "p4": (38, "erkek", "İzmir", {"sac": "cropped light brown hair", "sakal": "clean-shaven chin and jaw", "gozluk": ""}),
}
s.SAHNELER = {
    "k1": ("park, yaz", "p1", "portre", {"sahne": "a city park with tall trees and benches", "kiyafet": "a white t-shirt"}, 3201, 4201),
    "k2": ("yağmurda yürüyüş", "p1", "sahne",
           {"sahne": "a busy pedestrian street with shop fronts", "kiyafet": "a dark blue raincoat",
            "hareket": "walking with a canvas bag on one shoulder", "isik": "light rain"}, 3202, 4202),
    "k3": ("kafede iki kişi", "p1", "sahne",
           {"sahne": "a small cafe with a table by the window", "kiyafet": "a mustard knitted sweater", "eslik": "arkadas:1"}, 3203, 4203),
    "k4": ("akşam mutfağı", "p2", "portre",
           {"sahne": "a small home kitchen in the evening with pans on the stove", "kiyafet": "a faded navy sweatshirt"}, 3204, 4204),
    "k5": ("ofiste iş", "p2", "sahne",
           {"sahne": "a shared office with desks, folders and a printer", "kiyafet": "a creased light blue shirt",
            "hareket": "reading a printed page while sitting at the desk"}, 3205, 4205),
    "k6": ("sahilde boydan", "p2", "sahne",
           {"sahne": "a seaside promenade with a railing", "kiyafet": "a brown jacket and dark trousers",
            "hareket": "standing with one hand on the railing", "kadraj": "a full-length shot, head to toe", "isik": "overcast"}, 3206, 4206),
    "k7": ("balkon", "p3", "portre", {"sahne": "a balcony with flower pots and laundry", "kiyafet": "a green cardigan"}, 3207, 4207),
    "k8": ("gece sokağı", "p3", "sahne",
           {"sahne": "a street with lit shop windows at night", "kiyafet": "a black padded jacket",
            "hareket": "standing beside a shop window holding a paper cup"}, 3208, 4208),
    "k9": ("akşam evde üç kişi", "p3", "sahne",
           {"sahne": "a living room with a low table and a sofa in the evening", "kiyafet": "a burgundy jumper", "eslik": "arkadas:2"}, 3209, 4209),
    "k10": ("atölye", "p4", "portre", {"sahne": "a bicycle repair workshop with tools on the wall", "kiyafet": "a grey work shirt"}, 3210, 4210),
    "k11": ("pazar", "p4", "sahne",
            {"sahne": "a neighbourhood market stall with vegetables", "kiyafet": "a denim jacket",
             "hareket": "picking tomatoes into a paper bag"}, 3211, 4211),
    "k12": ("parkta iki kişi", "p4", "sahne",
            {"sahne": "a park path with fallen leaves and benches", "kiyafet": "a dark green fleece", "eslik": "arkadas:1"}, 3212, 4212),
}

if __name__ == "__main__":
    ogeler = [s.kur(k) for k in s.SAHNELER]
    hedef = Path(sys.argv[1])
    hedef.write_text(json.dumps({"surum": 1, "sahneler": ogeler}, ensure_ascii=False, indent=2), encoding="utf-8")
    for o in ogeler:
        print(o["id"], o["tur"], o["boyut"], len(o["istem"].split()), "kelime")

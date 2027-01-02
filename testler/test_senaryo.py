import itertools
import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kod"))

import eslik
import kisi
import kurallar
import poz
import sartlar
import senaryo

KISI = {"kod": "k-1", "isim": "Elif Kaya", "yas": 34, "cinsiyet": "kadin", "sehir": "İzmir", "meslek": "mimar", "gorunum": {"sac": "short black hair"}}
SEHIRLER = ("İzmir", "İstanbul", "Ankara", "Antalya", "Konya", "")
MESLEKLER = ("mimar", "doktor", "aşçı", "öğretmen", "muhasebeci")


def durumlar(tohum_sayisi=6):
    for tema, sehir, tohum in itertools.product(senaryo.TEMALAR, SEHIRLER, range(tohum_sayisi)):
        plan = KISI | {"sehir": sehir, "meslek": MESLEKLER[tohum % 5], "cinsiyet": ("kadin", "erkek")[tohum % 2]}
        yield (tema, sehir, tohum), plan, senaryo.kur(plan, tohum, tema)


class SetTest(unittest.TestCase):
    def test_belirlenimli(self):
        self.assertEqual(senaryo.kur(KISI, 7), senaryo.kur(KISI, 7))
        self.assertNotEqual(senaryo.kur(KISI, 7), senaryo.kur(KISI, 8))

    def test_alanlar_ve_durus(self):
        for ad, _, kareler in durumlar():
            self.assertEqual(len(kareler), senaryo.ADET, ad)
            for kare in kareler:
                self.assertLessEqual(set(kisi.KARE_ALANLARI + kisi.SART_ALANLARI) | {"poz"}, set(kare))
                self.assertIn(kare["poz"], poz.TEKLI, ad)
                self.assertRegex(kare["eylem"], r"eyes|looking", ad)
                self.assertNotIn("{", kare["sahne"] + kare["eylem"])

    def test_art_arda_tekrar_yok(self):
        for ad, _, kareler in durumlar():
            for a, b in zip(kareler, kareler[1:]):
                for alan in ("sahne", "poz", "kadraj", "baslik"):
                    self.assertNotEqual(a[alan], b[alan], (ad, alan, a["baslik"], b["baslik"]))

    def test_kadraj_dagilimi_ve_kimlik(self):
        for ad, _, kareler in durumlar():
            adlar = {v: k for k, v in senaryo.KADRAJLAR.items()}
            self.assertEqual(Counter(adlar[k["kadraj"]] for k in kareler), {"yakin": 3, "bel": 3, "boydan": 3, "selfie": 2, "uzak": 1}, ad)
            ilk = kareler[0]
            self.assertTrue(sartlar.yakin_mi(ilk["kadraj"]))
            self.assertEqual(ilk["eslik"], "")
            for kare in kareler:
                if kare["poz"] in poz.BOYDAN:
                    self.assertIn(adlar[kare["kadraj"]], ("boydan", "uzak"), (ad, kare["poz"]))
                self.assertEqual(kare["poz"].startswith("selfie"), adlar[kare["kadraj"]] == "selfie", (ad, kare["poz"]))

    def test_arkadas_bazi_karelerde(self):
        for ad, _, kareler in durumlar():
            kac = sum(bool(eslik.coz(k["eslik"])[1]) for k in kareler)
            self.assertTrue(1 <= kac <= 8, (ad, kac))

    def test_kiyafet_gun_icinde_tutarli(self):
        for ad, _, kareler in durumlar():
            giysiler = [k["kiyafet"] for k in kareler]
            self.assertLessEqual(len(set(giysiler)), 2, ad)
            degisim = sum(a != b for a, b in zip(giysiler, giysiler[1:]))
            self.assertLessEqual(degisim, 1, (ad, giysiler))

    def test_kimlik_karesinde_yuz_acik(self):
        for ad, _, kareler in durumlar():
            self.assertNotRegex(kareler[0]["eylem"], r"rim|lips|chin|face", ad)

    def test_isik_saat_sirasi(self):
        sira = {"morning": 0, "midday": 1, "afternoon": 2, "evening": 3}
        for ad, _, kareler in durumlar():
            saatler = [next(v for s, v in sira.items() if s in k["isik"]) for k in kareler if k["isik"]]
            self.assertEqual(saatler, sorted(saatler), ad)

    def test_sehre_uyar(self):
        for ad, plan, kareler in durumlar():
            metin = " ".join(k["sahne"] for k in kareler)
            if plan["sehir"] in ("Ankara", "Konya", ""):
                self.assertNotRegex(metin, r"seaside|ferry", ad)
            if plan["sehir"] == "Antalya":
                self.assertNotIn("ferry deck", metin)

    def test_butun_istemler_denetimden_gecer(self):
        for ad, plan, kareler in durumlar(10):
            for no, kare in enumerate(kareler, 1):
                kare = kare | {"no": no}
                istemler = [kisi.zemin_prompt(plan, kare), kisi.sahne_prompt(plan, kare)]
                if no == 1:
                    istemler.append(kisi.portre_prompt(plan, kare))
                for istem in istemler:
                    kurallar.prompt_denetle(istem)

    def test_cocuk_cagristiran_soz_yok(self):
        yasak = r"(?i)\b(?:child\w*|kids?|famil\w*|playground|park|picnic|school\w*)\b"
        parkta = [{"soz": "parkta", "ingilizce": "in a city park", "tur": "mekan", "kare": 0}]
        setler = [(ad, plan, kareler) for ad, plan, kareler in durumlar(10)]
        setler += [("parkta", KISI, senaryo.kur(KISI, t, istenenler=parkta, metin="ailesiyle parkta")) for t in range(6)]
        for ad, plan, kareler in setler:
            for no, kare in enumerate(kareler, 1):
                kare = kare | {"no": no}
                for uret in (kisi.zemin_prompt, kisi.sahne_prompt, kisi.portre_prompt):
                    self.assertNotRegex(uret(plan, kare), yasak, ad)

    def test_arka_plan_yetiskin_kalir(self):
        for _, _, kareler in durumlar():
            for kare in kareler:
                self.assertEqual(eslik.yetiskin_mekani(kare["sahne"]), kare["sahne"])
                self.assertEqual(eslik.yetiskin_hareketi(kare["hareket"]), kare["hareket"])

    def test_kucuk_yas_reddedilir(self):
        with self.assertRaises(kurallar.Ret):
            kisi.zemin_prompt(KISI | {"yas": 16}, senaryo.kur(KISI, 1)[0])


class IstekTest(unittest.TestCase):
    def test_set_istegi(self):
        for metin in ("34 yaşında bir mimar için 12 fotoğraflık set", "/set 34 yaşında mimar", "set 30 yaşında doktor", "kadın için on iki fotoğraf"):
            self.assertTrue(senaryo.set_istegi(metin), metin)
        for metin in ("voleybol setiyle bir adam", "4 fotoğraf", "sahilde bir tane ekle", "112 fotoğraf", "Elif'e 12 fotoğraf daha ekle"):
            self.assertFalse(senaryo.set_istegi(metin), metin)

    def test_ayiklanan_metinde_adet_kalmaz(self):
        import yazar

        for metin in ("34 yaşında bir mimar için 12 fotoğraflık set", "/set 34 yaşında mimar, İzmir, hafta sonu", "12 fotoğraflık set: 30 yaşında doktor"):
            kalan, _ = senaryo.istek_ayikla(metin)
            self.assertIsNone(yazar.metinden_adet(kalan), kalan)
            self.assertNotRegex(kalan.lower(), r"\bset\b|için")
        self.assertEqual(senaryo.istek_ayikla("/set 34 yaşında mimar, hafta sonu"), ("34 yaşında mimar, hafta sonu", "hafta_sonu"))
        self.assertEqual(senaryo.istek_ayikla("/set")[0], "bir kişi")

    def test_istenen_yer_giysi_hava(self):
        istenen = [
            {"soz": "sahilde", "ingilizce": "on the beach", "tur": "mekan", "kare": 0},
            {"soz": "kırmızı mont", "ingilizce": "a red coat", "tur": "kiyafet", "kare": 0},
            {"soz": "yağmurlu", "ingilizce": "rainy weather", "tur": "isik", "kare": 0},
        ]
        kareler = senaryo.kur(KISI, 3, "hafta_sonu", istenen)
        self.assertEqual({k["kiyafet"] for k in kareler}, {"a red coat"})
        self.assertEqual({k["isik"] for k in kareler}, {"rainy weather"})
        self.assertEqual(sum(k["sahne"] == "the beach" for k in kareler), 6)
        for a, b in zip(kareler, kareler[1:]):
            self.assertNotEqual(a["sahne"], b["sahne"])
            self.assertNotEqual(a["poz"], b["poz"])

    def test_birkac_yer_sirayla(self):
        istenen = [{"soz": s, "ingilizce": i, "tur": "mekan", "kare": 0} for s, i in (("kafede", "in a cafe"), ("parkta", "in a park"))]
        sahneler = [k["sahne"] for k in senaryo.kur(KISI, 3, "tatil", istenen)]
        self.assertEqual(sahneler, ["a cafe", senaryo.SAKIN_YOL] * 6)

    def test_yalniz_istenirse_kimse_yok(self):
        kareler = senaryo.kur(KISI, 3, "tatil", metin="tek başına")
        self.assertEqual({k["eslik"] for k in kareler}, {""})


if __name__ == "__main__":
    unittest.main()

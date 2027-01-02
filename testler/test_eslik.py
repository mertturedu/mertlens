import unittest

import eslik
import kisi
import sartlar
import yuz_aktar

KISI = {"kod": "k-1", "isim": "Elif Kaya", "yas": 29, "cinsiyet": "kadin", "sehir": "Izmir", "gorunum": {"sac": "long curly black hair"}}
KARE = {"no": 2, "baslik": "bahçede", "sahne": "a tea garden", "kiyafet": "a navy coat", "hareket": "The person is standing"}


class EslikTest(unittest.TestCase):
    def test_tek_karede_istenen_arkadas_kalir(self):
        for metin, beklenen in (("arkadaşlarıyla kafede", "arkadas:2"), ("arkadaşıyla kafede", "arkadas:1"), ("kafede", "")):
            with self.subTest(metin=metin):
                self.assertEqual(eslik.dagit(metin, [{}], "yeni_kisi")[0]["eslik"], beklenen)

    def test_portre_tek_kalir(self):
        kareler = eslik.dagit("29 yaşında mimar", [{}, {}, {}, {}], "yeni_kisi")
        self.assertEqual([k["eslik"] for k in kareler], ["", "arkadas:1", "arkadas:2", ""])

    def test_yalniz_istenirse_kimse_yok(self):
        kareler = eslik.dagit("parkta tek başına 3 fotoğraf", [{}, {}, {}], "yeni_kisi")
        self.assertEqual({k["eslik"] for k in kareler}, {""})

    def test_istenen_sayi_ve_tur(self):
        self.assertEqual(eslik.istek("iki arkadaşıyla kafede"), ("arkadas", 2))
        self.assertEqual(eslik.istek("arkadaşıyla sahilde"), ("arkadas", 1))
        self.assertEqual(eslik.istek("ailesiyle akşam yemeğinde"), ("aile", 2))
        self.assertEqual(eslik.istek("iş arkadaşlarıyla ofiste"), ("is", 2))
        self.assertIsNone(eslik.istek("yalnız gözlüklü olsun"))

    def test_yanindaki_saci_benzemez(self):
        for no in range(40):
            for diger in eslik.yanindakiler("arkadas", 3, "k", no, "kadin", "long curly black hair", "a navy coat"):
                self.assertFalse(any(s in diger.split(" with ")[0].split(" in the ")[0] for s in ("long", "curly", "black")))

    def test_grup_istemi(self):
        prompt = kisi.zemin_prompt(KISI, {**KARE, "eslik": "arkadas:2"})
        self.assertTrue(prompt.startswith("A photo of 3 adults together in Izmir, Turkey."))
        self.assertIn("29-year-old Turkish woman, long curly black hair, wearing a navy coat", prompt)
        self.assertNotIn("standing.", prompt)

    def test_tum_dizilisler_denetimden_gecer(self):
        for tur in ("arkadas", "aile", "es", "is"):
            for kac in (1, 2, 3):
                for no in range(8):
                    kisi.zemin_prompt(KISI, {**KARE, "no": no, "eslik": f"{tur}:{kac}"})
                    kisi.zemin_prompt(KISI, {**KARE, "no": no, "eslik": f"{tur}:{kac}", "kadraj": "an arm's-length selfie"})

    def test_tek_kisilik_sahne_canli(self):
        prompt = kisi.zemin_prompt(KISI, KARE)
        self.assertTrue(any(ek in prompt for _, havuz in eslik._YASAM for ek in havuz))

    def test_yenilemede_yanindaki_degisir(self):
        self.assertEqual(eslik.yaz("3 numarayı yeniden yap, tek başına olsun"), {"eslik": ""})
        self.assertEqual(eslik.yaz("2'yi arkadaşıyla çiz"), {"eslik": "arkadas:1"})
        self.assertEqual(eslik.yaz("2'yi yeniden yap"), {})

    def test_aile_ve_arkadas_sirayla_ve_farkli_sayida(self):
        kareler = eslik.dagit("ailesi ve arkadaşlarıyla", [{}, {}, {}, {}], "yeni_kisi")
        self.assertEqual([k["eslik"] for k in kareler], ["", "aile:2", "arkadas:1", "aile:3"])

    def test_yasadigi_yer_ve_eslik_sart_sayilmaz(self):
        istenen = [
            {"soz": "Trabzon'da yaşayan", "ingilizce": "living in Trabzon", "tur": "mekan"},
            {"soz": "ailesi ve arkadaşlarıyla", "ingilizce": "with his family and friends", "tur": "eylem"},
        ]
        metin = "Trabzon'da yaşayan balıkçı, ailesi ve arkadaşlarıyla"
        self.assertEqual(sartlar.ayikla(metin, istenen, 3), [])

    def test_hareketten_yanindakiler_cikar(self):
        self.assertEqual(eslik.yanindasiz("the person standing next to his family and friends"), "the person")
        self.assertEqual(eslik.yanindasiz("mending fishing nets with his friends"), "mending fishing nets")
        self.assertEqual(eslik.yanindasiz("holding a cup with both hands"), "holding a cup with both hands")

    def test_meslek_mekan_sayilmaz(self):
        istenen = [{"soz": "balıkçı erkek", "ingilizce": "fisherman", "tur": "mekan"}, {"soz": "balıkçı teknesinde", "ingilizce": "on a boat", "tur": "mekan"}]
        self.assertEqual([o["ingilizce"] for o in sartlar.meslek_disi(istenen, "balıkçı")], ["on a boat"])

    def test_ifade_cizime_yazilir(self):
        for eklenen in ("", "arkadas:1", "arkadas:2", "arkadas:3"):
            for no in range(6):
                kare = {**KARE, "no": no, "eslik": eklenen}
                ifade = kisi.yuz_ifadesi(KISI, kare)
                self.assertIn(ifade, kisi.zemin_prompt(KISI, kare))

    def test_grupta_hem_poz_hem_an_var(self):
        turler = {eslik.etkilesim(2, "a tea garden", "k", no)[2] for no in range(20)}
        self.assertEqual(turler, {True, False})

    def test_okul_yerine_personel_odasi(self):
        for sahne in ("a school hallway with lockers", "a bustling classroom with student desks", "a university campus"):
            prompt = kisi.zemin_prompt(KISI, {**KARE, "sahne": sahne})
            self.assertIn(eslik.YETISKIN_YERI, prompt)
            self.assertIn(eslik.TEK_MESLEKTAS, prompt)
            self.assertNotRegex(prompt.lower(), r"school|classroom|student|campus")

    def test_personel_odasina_garson_gelmez(self):
        prompt = kisi.zemin_prompt(KISI, {**KARE, "sahne": "a school hallway", "hareket": "explaining a lesson to an empty classroom"})
        self.assertNotRegex(prompt.lower(), r"waiter|barista|classroom|lesson to")

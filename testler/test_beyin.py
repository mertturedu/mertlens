import json
import random
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kod"))

import kisi
import yazar

KARE = {"baslik": "vapurda", "sahne": "a ferry deck with tea glasses", "kiyafet": "a navy coat", "hareket": "holding tea"}

DENIZ = {
    "kod": "deniz-4f2a", "isim": "Deniz Arslan", "yas": 30, "cinsiyet": "kadin", "sehir": "İzmir", "meslek": "Mimar",
    "gorunum": {}, "kareler": [{"no": 1, **KARE}, {"no": 2, **KARE}, {"no": 3, **KARE, "sahne": "a tea garden"}],
}  # fmt: skip
MERT = {
    "kod": "mert-9b1c", "isim": "Mert Kaya", "yas": 41, "cinsiyet": "erkek", "sehir": "Bursa", "meslek": "Aşçı",
    "gorunum": {}, "kareler": [{"no": 1, **KARE}],
}  # fmt: skip


def yanit(niyet="yeni_kisi", kare_sayisi=4, **alanlar):
    plan = {
        "niyet": niyet, "neden": "", "no": 0, "isim": "Selin Aydın", "yas": 27, "cinsiyet": "kadin",
        "sehir": "İzmir", "meslek": "Mimar", "gorunum": {}, "kareler": [KARE] * kare_sayisi,
    }  # fmt: skip
    plan.update(alanlar)
    return json.dumps(plan, ensure_ascii=False)


def planla(metin, cevap, kisiler=(), son_kod=None, adet=None):
    with mock.patch.object(yazar, "_sor", return_value=cevap) as sor:
        plan = yazar.planla(metin, list(kisiler), son_kod, adet)
    return plan, sor


class IstekDenetimi(unittest.TestCase):
    def test_reddedilenler(self):
        for metin in (
            "16 yaşında bir kız", "on altı yaşında biri", "17'sinde bir genç", "yaşı 15 olan biri", "16'lık bir genç",
            "parkta bir ÇOCUK", "cocuklariyla piknikte", "liseli bir öğrenci", "küçük bir kız", "bebek", "teen selfie",
            "çıplak bir adam", "SEKSİ bir poz", "iç çamaşırlı", "nude photo", "Tarkan'a benzeyen biri",
            "Kıvanç Tatlıtuğ sahilde", "ünlü bir oyuncu olsun, ünlü oyuncu", "Ahmet Yıldız gibi görünsün",
        ):  # fmt: skip
            with self.subTest(metin), self.assertRaises(kisi.Ret):
                kisi.istek_denetle(metin)

    def test_masumlar(self):
        for metin in (
            "30 yaşında çocuk doktoru", "kız arkadaşıyla sahilde", "küçük kız kardeşi ile", "seksen yaşında bir dede",
            "3 yaşındaki köpeği ile parkta", "5 yaşındaki bir kediyle", "çıplak ayakla kumsalda", "lise öğretmeni, 40 yaşında", "anaokulu öğretmeni",
            "Atatürk Parkı'nda yürüyen mimar", "boy fotoğrafı", "benzer bir yerde bir tane daha", "3'e benzesin",
            "30'lu yaşlarda bir adam", "Bebek sahilinde", "uzun boylu, mavi gözlü", "bir yaş daha büyük görünsün",
        ):  # fmt: skip
            with self.subTest(metin):
                kisi.istek_denetle(metin)


class PlanDenetimi(unittest.TestCase):
    def plan(self, **alanlar):
        return {**json.loads(yanit()), **alanlar}

    def test_yas_yukseltilir(self):
        plan, notlar = kisi.plan_denetle(self.plan(yas=19, cinsiyet="kadın"))
        self.assertEqual((plan["yas"], plan["cinsiyet"], len(notlar)), (kisi.ASGARI_YAS, "kadin", 1))

    def test_reddedilenler(self):
        for alanlar in (
            {"yas": 17}, {"yas": None}, {"niyet": "reddet"}, {"kareler": []},
            {"kareler": [{**KARE, "sahne": "children playing"}]},
            {"kareler": [{**KARE, "kiyafet": "lingerie"}]},
            {"gorunum": {"yuz": "looks like Brad Pitt"}},
        ):  # fmt: skip
            with self.subTest(alanlar), self.assertRaises(kisi.Ret):
                kisi.plan_denetle(self.plan(**alanlar))


class Gorunum(unittest.TestCase):
    def test_istenen_kazanir(self):
        sonuc = kisi.gorunum_tamamla({"sac": "blue hair", "gozluk": ""}, 30, "erkek", random.Random(1))
        self.assertEqual(sonuc["sac"], "blue hair")
        self.assertEqual(set(sonuc), set(kisi.ALANLAR))

    def test_yas_ve_cinsiyet(self):
        rastgele = random.Random(2)
        for _ in range(300):
            genc = kisi.gorunum_tamamla({}, 25, "erkek", rastgele)
            for deger in (genc["sac"], genc["sakal"], genc["ten"]):
                self.assertNotRegex(deger, "grey|white|lines|receding|shaved head")
            self.assertEqual(kisi.gorunum_tamamla({}, 60, "kadin", rastgele)["sakal"], "")

    def test_goz_cogunlukla_kahverengi(self):
        rastgele = random.Random(5)
        gozler = [kisi.gorunum_tamamla({}, 30, "kadin", rastgele)["gozler"] for _ in range(500)]
        self.assertGreater(sum("brown" in goz for goz in gozler), 450)
        self.assertNotRegex(" ".join(gozler), "blue|grey")

    def test_cesitlilik(self):
        rastgele = random.Random(3)
        kisiler = [kisi.gorunum_tamamla({}, 30, "kadin", rastgele) for _ in range(200)]
        ciftler = [sum(a[alan] == b[alan] for alan in kisi.ALANLAR) for a, b in zip(kisiler, kisiler[1:])]
        self.assertLess(max(ciftler), 7)


class Promptlar(unittest.TestCase):
    def setUp(self):
        self.kisi = {**DENIZ, "gorunum": kisi.gorunum_tamamla({"gozluk": "round glasses"}, 30, "kadin", random.Random(4))}
        self.kare = {**KARE, "sahne": "Deniz Arslan on a ferry", "hareket": "Deniz's hands hold a tea glass"}

    def test_ad_gecmez(self):
        for kur in (kisi.portre_prompt, kisi.sahne_prompt):
            prompt = kur(self.kisi, self.kare)
            self.assertNotIn("Deniz", prompt)
            self.assertNotIn("Arslan", prompt)
            self.assertIn("30-year-old Turkish woman", prompt)
            self.assertIn("Izmir, Turkey", prompt)
            self.assertIn("round glasses", prompt)
            self.assertIn("photo", prompt)

    def test_sahne_ayni_kisiyi_korur(self):
        self.assertTrue(kisi.sahne_prompt(self.kisi, self.kare).startswith("Keep the exact same person"))

    def test_gozluk_cikarilirsa_tekrar_edilmez(self):
        prompt = kisi.sahne_prompt(self.kisi, {**KARE, "hareket": "taking off the glasses"})
        self.assertNotIn("round glasses", prompt)

    def test_yas_korumasi(self):
        self.assertIn("23-year-old", kisi.portre_prompt({**self.kisi, "yas": 20}, KARE))
        with self.assertRaises(kisi.Ret):
            kisi.sahne_prompt({**self.kisi, "yas": 16}, KARE)

    def test_altyazi_sade(self):
        portre = kisi.portre_prompt(self.kisi, KARE)
        self.assertNotIn("pores", portre)
        self.assertNotIn("phone", portre)
        self.assertTrue(any(b in portre for havuz in kisi.cekim_yonetmeni.BAKIS["portre"] for b in havuz))
        self.assertIn("in daylight", portre)
        gece = kisi.portre_prompt(self.kisi, {**KARE, "isik": "at night"})
        self.assertIn("Light: at night.", gece)
        self.assertNotIn("in daylight", gece)
        self.assertNotIn("in daylight", kisi.portre_prompt(self.kisi, {**KARE, "isik": "-"}))

    def test_sahnede_cekim_degisir(self):
        promptlar = [kisi.zemin_prompt(self.kisi, {**KARE, "no": no, "hareket": ""}) for no in range(24)]
        poz = sum(kisi.cekim_yonetmeni.BAKIS["poz"], ())
        for havuz in (poz, kisi.yonetmen.MESAFELER):
            self.assertEqual({d for d in havuz if any(d in p for p in promptlar)}, set(havuz))
        self.assertEqual(kisi.zemin_prompt(self.kisi, KARE), kisi.zemin_prompt(self.kisi, KARE))

    def test_hareket_cumle_icine_girer(self):
        istenen = {**KARE, "hareket": "The person is measuring fabric", "eylem": "measuring fabric"}
        self.assertIn(", measuring fabric", kisi.portre_prompt(self.kisi, istenen))

    def test_portrede_planlayicinin_hareketi_yerine_yakin_kare(self):
        prompt = kisi.portre_prompt(self.kisi, {**KARE, "hareket": "The person is measuring fabric", "eylem": "", "kadraj": ""})
        self.assertNotIn("measuring fabric", prompt)
        self.assertIn("a close shot of the head and shoulders", prompt)

    def test_rastgele_ben_eklenmez(self):
        self.assertEqual(kisi.gorunum_tamamla({}, 30, "kadin", random.Random(1))["belirgin"], "")
        self.assertEqual(kisi.gorunum_tamamla({"belirgin": "a dimple"}, 30, "kadin", random.Random(1))["belirgin"], "a dimple")

    def test_havuzlar_denetimden_gecer(self):
        Y = kisi.yonetmen
        C = kisi.cekim_yonetmeni
        for havuz in (C.IFADELER, C.IS_IFADELERI, *(sum(h, ()) for h in C.BAKIS.values()), Y.BAKISLAR, Y.MESAFELER, Y.AYAKTA, Y.OTURAN, Y.AYAKTA_SAHNE, Y.OTURAN_SAHNE, (Y.YARIM_AN,), kisi._YUZLER):
            for deger in havuz:
                with self.subTest(deger):
                    kisi.prompt_denetle(deger)

    def test_tek_gorsel(self):
        self.assertNotIn("skin", kisi.tek_prompt("a coffee cup on a wooden table"))
        with self.assertRaises(kisi.Ret):
            kisi.tek_prompt("a teenage student")


class Sayilar(unittest.TestCase):
    def test_adet(self):
        for metin, beklenen in (
            ("30 yaşında gözlüklü bir mimar, İzmir, 4 fotoğraf", 4),
            ("Deniz'e sahilde bir tane ekle", 1),
            ("kahve fincanı fotoğrafı 2 tane", 2),
            ("bir fotoğrafçı, üç farklı kare", 3),
            ("bir resim öğretmeni", None),
            ("masada 3 tane simit olsun", None),
            ("sahilde tek fotoğraf", 1),
            ("3 numarayı yeniden yap", None),
        ):
            with self.subTest(metin):
                self.assertEqual(yazar.metinden_adet(metin), beklenen)

    def test_numara(self):
        for metin, beklenen in (
            ("3 numarayı yeniden yap", [3]), ("üçüncü kareyi tekrar çek", [3]), ("2. fotoğrafı yenile", [2]),
            ("3'ü yeniden yap", [3]), ("2 ve 3 numarayı yeniden yap", [2, 3]), ("4 fotoğraf", []),
        ):  # fmt: skip
            with self.subTest(metin):
                self.assertEqual(yazar.metinden_numaralar(metin), beklenen)


class Planlama(unittest.TestCase):
    def test_yeni_kisi(self):
        cevap = yanit(yas=45, kare_sayisi=6, gorunum={"gozluk": "thin glasses", "burun": "big nose"})
        plan, sor = planla("30 yaşında gözlüklü bir mimar, İzmir, 4 fotoğraf", cevap)
        self.assertEqual((plan["yas"], plan["adet"], len(plan["kareler"])), (30, 4, 4))
        self.assertEqual(plan["gorunum"], {"gozluk": "thin glasses"})
        sema = sor.call_args.args[1]["properties"]["kareler"]
        self.assertEqual((sema["minItems"], sema["maxItems"]), (4, 4))

    def test_gozluk_model_unutsa_da_kalir(self):
        plan, _ = planla("gözlüklü bir mimar", yanit())
        self.assertEqual(plan["gorunum"], {"gozluk": "eyeglasses"})

    def test_varsayilan_adet(self):
        self.assertEqual(planla("bir mimar", yanit())[0]["adet"], 4)
        self.assertEqual(planla("kahve fincanı", yanit("tek_gorsel"))[0]["adet"], 1)
        self.assertEqual(planla("bir mimar", yanit(), adet=2)[0]["adet"], 2)
        self.assertEqual(planla("kahve fincanı", yanit("tek_gorsel"), adet=4)[0]["adet"], 1)
        cevap = yanit("foto_ekle")
        self.assertEqual(planla("Deniz'e sahilde fotoğraf ekle", cevap, [DENIZ], adet=4)[0]["adet"], 1)

    def test_kucuk_yas_plan_denetiminde_yukselir(self):
        plan, _ = planla("20 yaşında bir öğrenci", yanit(yas=25))
        temiz, notlar = kisi.plan_denetle(plan)
        self.assertEqual((plan["yas"], temiz["yas"], len(notlar)), (20, 23, 1))

    def test_foto_ekle_addan_bulur(self):
        plan, _ = planla("Deniz'e sahilde bir tane ekle", yanit("yeni_kisi", 1), [DENIZ, MERT], "mert-9b1c")
        self.assertEqual((plan["niyet"], plan["kisi"], plan["isim"], plan["adet"]), ("foto_ekle", "deniz-4f2a", "Deniz Arslan", 1))

    def test_adsiz_istek_son_kisiye_gider(self):
        cevap = yanit("foto_ekle", 1)
        plan, _ = planla("deniz kenarında bir tane daha ekle", cevap, [DENIZ, MERT], "mert-9b1c")
        self.assertEqual(plan["kisi"], "mert-9b1c")

    def test_meslekten_bulur(self):
        plan, _ = planla("mimara bir tane ekle", yanit("foto_ekle", 1), [DENIZ, MERT], "mert-9b1c")
        self.assertEqual(plan["kisi"], "deniz-4f2a")

    def test_yenile_eski_kareyi_korur(self):
        cevap = yanit("yenile", kareler=[{"baslik": "", "sahne": "", "kiyafet": "", "hareket": "laughing"}])
        plan, _ = planla("3 numarayı yeniden yap, bu sefer gülsün", cevap, [DENIZ], "deniz-4f2a")
        self.assertEqual((plan["no"], plan["adet"]), (3, 1))
        self.assertEqual((plan["kareler"][0]["sahne"], plan["kareler"][0]["hareket"]), ("a tea garden", "laughing"))

    def test_yenile_kirpilmis_kayitla_bos_alan_birakir(self):
        ozet = {**DENIZ, "kareler": [{"no": 3, "baslik": "bahçede"}]}
        cevap = yanit("yenile", kareler=[{"baslik": "", "sahne": "", "kiyafet": "", "hareket": "laughing"}])
        plan, _ = planla("son fotoğrafı yeniden yap, gülsün", cevap, [ozet], "deniz-4f2a")
        self.assertEqual(plan["kareler"], [{"baslik": "bahçede", "sahne": "", "kiyafet": "", "hareket": "laughing"}])

    def test_adsiz_istek_tahmin_etmez(self):
        with self.assertRaisesRegex(yazar.YazarHatasi, "Adını yazın"):
            planla("bir tane daha ekle", yanit("foto_ekle", 1), [DENIZ, MERT])

    def test_ret_modelden(self):
        plan, _ = planla("bir istek", yanit("reddet", neden="Olmaz"))
        with self.assertRaisesRegex(kisi.Ret, "Olmaz"):
            kisi.plan_denetle(plan)

    def test_yasak_istek_modele_gitmez(self):
        with mock.patch.object(yazar, "_sor") as sor, self.assertRaises(kisi.Ret):
            yazar.planla("16 yaşında biri", [], None, None)
        sor.assert_not_called()

    def test_hatalar(self):
        for metin, cevap, ipucu in (
            ("bir mimar, 4 fotoğraf", yanit(kare_sayisi=2), "4 kare gerekirken"),
            ("bir mimar, 40 fotoğraf", yanit(), "arasında"),
            ("bir mimar", "bozuk", "okunamadı"),
            ("bir mimar", '{"niyet": "uç"}', "okunamadı"),
            ("Ayşe'ye bir tane ekle", yanit("foto_ekle", 1), "kayıtlı kişi yok"),
            ("Ayşe'ye bir tane ekle", yanit("yeni_kisi", 1), "kayıtlı kişi yok"),
            ("9 numarayı yeniden yap", yanit("yenile", 1), "numaralı fotoğraf yok"),
            ("2 ve 3 numarayı yeniden yap", yanit("yenile", 1), "yalnız bir"),
            ("", yanit(), "boş"),
        ):
            with self.subTest(metin, cevap=cevap), self.assertRaisesRegex(yazar.YazarHatasi, ipucu):
                planla(metin, cevap, [DENIZ], "deniz-4f2a")

    def test_kisi_yokken_ekleme(self):
        with self.assertRaisesRegex(yazar.YazarHatasi, "Kayıtlı kişi yok"):
            planla("bir tane daha ekle", yanit("foto_ekle", 1))


class Ollama(unittest.TestCase):
    def sor(self, yetenekler):
        cagrilar = []

        def istek(yol, govde=None, sure=None):
            cagrilar.append((yol, govde))
            if yol == "/api/show":
                return {"capabilities": yetenekler}
            return {"message": {"content": "{}"}}

        with mock.patch.object(yazar, "_istek", istek), mock.patch.object(yazar.subprocess, "Popen") as popen:
            yazar._sor([], {"type": "object"})
        popen.assert_not_called()
        return cagrilar[-1][1]

    def test_govde(self):
        with mock.patch.dict(yazar.os.environ, {"STUDYO_BEYIN": "qwen3:14b"}):
            govde = self.sor(["completion", "thinking"])
        self.assertEqual((govde["model"], govde["keep_alive"], govde["think"]), ("qwen3:14b", 0, False))
        self.assertEqual(govde["format"], {"type": "object"})

    def test_dusunmeyen_model(self):
        with mock.patch.dict(yazar.os.environ, {"STUDYO_BEYIN": ""}):
            govde = self.sor(["completion"])
        self.assertEqual(govde["model"], "gemma3:12b")
        self.assertNotIn("think", govde)

    def test_kendi_actigi_sunucuyu_kapatir(self):
        with mock.patch.object(yazar, "_ayakta", side_effect=[False, True]), mock.patch.object(yazar.subprocess, "Popen") as popen:
            with yazar._sunucu():
                popen.return_value.terminate.assert_not_called()
        popen.return_value.terminate.assert_called_once()


if __name__ == "__main__":
    unittest.main()

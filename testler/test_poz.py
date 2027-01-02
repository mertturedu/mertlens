import sys
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "kod"))
import eslik
import kurallar
import poz
import yonetmen

SOZLER = {
    "oturan": ("parkta oturuyor", "oturan bir adam", "bankta otursun", "otururken", "oturmuş", "oturma pozu",
               "Gezi Parkı'nda oturuyor", "güzel bir yerde otursun", "oturmasını istiyorum", "Ankara'da yaşayan, parkta bankta oturan"),
    "oturan_el_sallayan": ("oturmuş el sallasın",),
    "yuruyen_el_sallayan": ("yürürken el sallıyor",),
    "yaslanan_kollar_kavusuk": ("yaslanmış kollarını kavuşturmuş",),
    "yuruyen_bardakli": ("elinde kahveyle yürüyor",),
    "oturan_kitapli": ("bankta oturup kitap okuyor",),
    "ayakta": ("ayakta", "ayakta duruyor", "oturmasın, ayakta olsun", "oturan dedim ama vazgeçtim ayakta olsun"),
    "yuruyen": ("sokakta yürüsün", "yürürken", "sahilde yürüyüş yapıyor", "arkasına bakmadan yürüyor", "oturan değil yürüyen"),
    "yaslanan": ("duvara yaslansın", "duvara yaslanmis", "omzunu duvara yaslamış", "ağaca dayanmış", "duvara yaslıyor"),
    "duvara_sirt": ("sırtını duvara vermiş", "arkasını duvara vermiş", "sırtını duvara dayıyor"),
    "korkuluga_dirsek": ("korkuluğa yaslanmış",),
    "korkuluga_sirt": ("sırtını korkuluğa yaslamış",),
    "tezgaha_yaslanan": ("tezgaha yaslanmış",),
    "geriye_yaslanan": ("arkasına yaslanmış", "geriye yaslanıp oturmuş"),
    "kollar_kavusuk": ("kollarını kavuşturmuş", "kolları kavuşuk", "kollarını göğsünde kavuşturmuş", "kollarını bağlıyor"),
    "iki_el_cepte": ("elleri cebinde",),
    "tek_el_cepte": ("bir eli cebinde",),
    "basparmaklar_cepte": ("başparmakları cebinde",),
    "iki_el_belde": ("elleri belinde",),
    "el_belde": ("eli belinde",),
    "eller_arkada": ("elleri arkada", "ellerini arkasında kavuşturmuş"),
    "eller_onde": ("ellerini kavuşturmuş", "ellerini kenetliyor"),
    "el_sallayan": ("el sallıyor", "el sallayan", "kameraya el sallasın", "ayakta el sallıyor"),
    "isaret_eden": ("uzağı gösteriyor",),
    "dusunen": ("eli çenesinde düşünüyor",),
    "sacini_duzelten": ("saçını düzeltiyor", "saçıyla oynuyor"),
    "sirti_donuk": ("arkasını dönmüş", "sırtı dönük olsun, denize baksın", "arkadan çekilmiş"),
    "omuz_ustunden": ("omzunun üstünden bakıyor", "omzunun üstünden geriye baksın", "arkasını dönüp kameraya bakan",
                      "geriye dönüp bakıyor", "omuz üstünden baksın"),
    "yandan": ("yan profil", "yandan çekilmiş", "yan dursun"),
    "yandan_donup_bakan": ("yan durup kameraya baksın",),
    "bardak_tutan": ("çay tutuyor", "elinde çay bardağı olsun", "elinde bir bardak çay"),
    "bardak_icen": ("kahve içiyor", "çay içerken", "çayını yudumluyor"),
    "bardak_iki_elle": ("bardağı iki eliyle tutuyor", "iki eliyle bardak tutuyor"),
    "telefona_bakan": ("telefona bakıyor", "telefonuna baksın", "telefonuyla oynuyor", "elinde telefon"),
    "telefonla_konusan": ("telefonla konuşuyor",),
    "fotograf_ceken": ("fotoğraf çekerken", "elinde telefonla fotoğraf çekiyor"),
    "selfie": ("selfie çeksin", "özçekim"),
    "selfie_oturan": ("oturarak selfie",),
    "ayna_selfie": ("ayna selfiesi", "ayna karşısında fotoğraf çekiyor"),
    "kitap_okuyan": ("kitap okuyor",),
    "merdivende": ("merdivenden çıksın", "merdivenlerden iniyor"),
    "basamakta": ("merdivende oturuyor", "basamakta oturan"),
    "comelmis": ("yere çömelsin", "diz çökmüş"),
    "yerde_bagdas": ("bağdaş kurmuş", "bagdas kurup oturan", "yerde oturuyor", "çimlerde oturan"),
    "bacak_bacak_ustune": ("bacak bacak üstüne atmış", "ayak ayak üstüne atıp oturmuş"),
    "koltukta": ("koltukta oturuyor",),
    "one_egilen": ("öne eğilmiş oturuyor",),
    "egilen": ("eğilmiş",),
    "masada_yazan": ("masada deftere yazı yazsın",),
    "masada_kollar": ("masada oturuyor",),
    "masada_bardak": ("masada çay içiyor",),
    "masada_cene_elde": ("masada eli çenesinde",),
    "masada_yemek": ("masada yemek yiyor",),
    "laptopta": ("bilgisayar başında", "laptopta çalışan"),
    "bisiklet_tutan": ("bisikletini tutsun",),
    "oturan_bardakli": ("oturmuş elinde kahve",),
    "oturan_telefonlu": ("oturup telefona bakıyor",),
    "yuruyen_telefonlu": ("yürürken telefona bakıyor",),
}

POZSUZ = (
    # olumsuzlar
    "oturmuyor", "oturmasın", "oturmadan", "oturan değil", "oturmasını istemiyorum", "ayakta durmasın", "ayakta değil",
    "yürümesin", "yürümüyor", "el sallamıyor", "el sallamasın", "el sallamak istemiyorum", "bağdaş kurmasın",
    "kollarını kavuşturmasın", "telefona bakmıyor", "telefonuyla oynamıyor", "çay içmiyor", "selfie istemiyorum",
    "selfie olmasın", "selfie çekmesin", "arkasını dönmesin", "duvara yaslanmasın", "çömelmesin",
    # benzeyen ama duruş olmayan sözler
    "yaşlanmış bir adam", "yaslanmis bir adam", "30 yaşlarında bir kadın", "yaşlı bir terzi", "oturma odasında",
    "İzmir'de oturan bir mimar", "Bursada oturuyor", "Kadıköy'de oturduğu evde", "oturma grubu olan salonda",
    "oturaklı bir adam", "ayakkabı giymiş", "ayakkabı tamircisi", "bu renkle bağdaşmayan", "kollarını sıvamış",
    "cebinde telefon var", "elinde belge", "elinde çiçek, arkada deniz", "arkasında deniz olsun", "arkadan ışık vursun",
    "yan yana durmuş", "yan masada insanlar", "yanında köpek", "profil fotoğrafı", "çay bahçesinde",
    "kahve dükkanında çalışan barista", "yürüyüş yolunda", "yürüyen merdivende", "yürüyüş ayakkabısı giymiş",
    "yürüyüş seven bir öğretmen", "kitap okumayı seven bir kadın", "çay içmeyi seven emekli", "tıp okuyan bir öğrenci",
    "bisiklet süren", "saçını toplamış bir kadın", "bankada çalışan", "bilgisayar mühendisliğinde çalışan",
    "masa başı işi olan", "yazın parkta", "yazar olan bir kadın", "sahilde rüzgarda saçları uçuşan",
    "2 fotoğraf çek", "bir fotoğraf çek", "30 yaşında gözlüklü bir mimar, İzmir, 4 fotoğraf", "kahve ve simit fotoğrafı",
    "Deniz'e sahilde bir fotoğraf daha ekle", "yüzü kameraya dönük olsun", "kameraya baksın", "gülümsesin",
)


class Istek(unittest.TestCase):
    def test_sozler(self):
        for ad, metinler in SOZLER.items():
            for metin in metinler:
                with self.subTest(metin):
                    self.assertEqual(poz.istekten_poz(metin), ad)

    def test_pozsuz(self):
        for metin in POZSUZ:
            with self.subTest(metin):
                self.assertIsNone(poz.istekten_poz(metin))

    def test_grup(self):
        for metin, kac, ad in (
            ("iki arkadaş sohbet ediyor", 2, "anlatan_dinleyen"), ("üç arkadaş bankta oturuyor", 3, "bankta_uclu"),
            ("iki arkadaşıyla yan yana yürüyor", 3, "uclu_yuruyus"), ("masada oturup sohbet etsinler", 2, "masada_sohbet"),
            ("oturup sohbet etsinler", 4, "dortlu_masa"), ("kadeh tokuşturuyorlar", 4, "dortlu_bardak"),
            ("basamakta oturuyorlar", 3, "uclu_basamak"), ("örtüde piknik, yerde oturuyorlar", 4, "dortlu_yerde"),
            ("arkadaşının omzuna elini atmış", 2, "omuza_el"), ("selfie çeksinler", 3, "uclu_selfie"),
            ("haritaya bakıyorlar", 3, "kagida_bakma"), ("çay dolduruyor", 2, "cay_doldurma"),
            ("birlikte poz versinler", 4, "dortlu_poz"), ("iki arkadaşıyla parkta", 3, None), ("yürümesinler", 2, None),
        ):  # fmt: skip
            with self.subTest(metin):
                self.assertEqual(poz.istekten_poz(metin, kac), ad)

    def test_grup_karsiligi(self):
        self.assertEqual(poz.grup_karsiligi("yuruyen", 3), "uclu_yuruyus")
        self.assertEqual(poz.grup_karsiligi("selfie_oturan", 4), "dortlu_selfie")
        self.assertEqual(poz.grup_karsiligi("masada_bardak", 2), "masada_sohbet")
        self.assertEqual(poz.grup_karsiligi("bankta_uclu", 3), "bankta_uclu")
        self.assertIsNone(poz.grup_karsiligi("comelmis", 2))
        self.assertIsNone(poz.grup_karsiligi("uclu_selfie", 1))
        self.assertEqual(poz.grup_karsiligi("comelmis", 1), "comelmis")

    def test_kare_pozlari(self):
        self.assertEqual(poz.kare_pozlari("ilk fotoğrafta otursun, ikincide ayakta dursun", [1, 1, 1]), ["oturan", "ayakta", None])
        self.assertEqual(
            poz.kare_pozlari("bir hemşire: parkta yürürken, kafede otururken, evde kitap okurken", [1, 1, 1, 1]),
            [None, "yuruyen", "oturan", "kitap_okuyan"],
        )
        self.assertEqual(poz.kare_pozlari("el sallasın, son fotoğrafta selfie çeksin", [1, 1, 1]), ["el_sallayan", "el_sallayan", "selfie"])
        self.assertEqual(poz.kare_pozlari("yürüsün", [1, 2]), ["yuruyen", "yan_yana_yuruyus"])

    def test_soz_var_ve_istenmeyen(self):
        self.assertTrue(poz.poz_sozu_var("oturmasın"))
        self.assertTrue(poz.poz_sozu_var("oturmuş el sallasın"))
        self.assertFalse(poz.poz_sozu_var("parkta bir mimar, iki arkadaşıyla sohbet"))
        self.assertIn("oturan_bardakli", poz.istenmeyen_pozlar("oturmasın"))
        self.assertIn("selfie_yukaridan", poz.istenmeyen_pozlar("selfie çekmesin"))
        self.assertNotIn("ayakta", poz.istenmeyen_pozlar("oturmasın"))


class Oto(unittest.TestCase):
    def test_yonetmen_duruslari(self):
        beklenen = {
            yonetmen.AYAKTA: ("tek_el_cepte", "yaslanan", "yandan_donup_bakan", "ense_kasiyan", "basparmaklar_cepte",
                              "yaslanan", "korkuluga_sirt", "canta_askili", "bardak_tutan", "canta_elde"),
            yonetmen.OTURAN: ("oturan_kol_arkalikta", "oturup_geriye_bakan", "geriye_yaslanan", "geriye_yaslanan", "masada_kollar"),
            yonetmen.AYAKTA_SAHNE: ("yuruyen", "sacini_duzelten"),
            yonetmen.OTURAN_SAHNE: ("masada_cene_elde", "one_egilen"),
        }  # fmt: skip
        for havuz, adlar in beklenen.items():
            self.assertEqual(len(havuz), len(adlar))
            for hareket, ad in zip(havuz, adlar):
                with self.subTest(hareket):
                    self.assertEqual(poz.oto_poz(hareket), ad)

    def test_eylem(self):
        for hareket, ad in (
            ("sitting on a park bench", None), ("walking along the pavement", "yuruyen"), ("climbing a flight of stairs", "merdivende"),
            ("holding a glass of tea", "bardak_tutan"), ("looking at the phone in one hand", "telefona_bakan"),
            ("standing with his back to the camera, looking out at the sea", "sirti_donuk"),
            ("writing in a notebook at a table", "masada_yazan"), ("squatting down on the ground", "comelmis"),
            ("an arm's-length selfie", "selfie"), ("waving one hand", "el_sallayan"),
            (f"walking, {yonetmen.YARIM_AN}", "yuruyen"), ("bag slung over one shoulder, walking", "yuruyen_cantali"),
        ):  # fmt: skip
            with self.subTest(hareket):
                if ad is None:
                    self.assertIn(poz.oto_poz(hareket), poz._DURGUN_OTURAN)
                else:
                    self.assertIn(poz.oto_poz(hareket), (ad, "selfie_yukaridan") if ad == "selfie" else (ad,))

    def test_iskeleti_olmayan_is_zorlanmaz(self):
        for hareket in (
            f"mending a fishing net, {yonetmen.YARIM_AN}", "pouring tea", "sitting, mending a net", "cooking dinner",
            "standing by a stall, weighing tomatoes", "riding a bicycle", "sitting, reading a book", "sitting, waving",
        ):  # fmt: skip
            with self.subTest(hareket):
                self.assertIsNone(poz.oto_poz(hareket))

    def test_duragan_kare_tohuma_bagli(self):
        secilen = [poz.oto_poz("", 1, f"kisi-1|{n}") for n in range(200)]
        self.assertEqual(secilen, [poz.oto_poz("", 1, f"kisi-1|{n}") for n in range(200)])
        self.assertTrue(set(secilen) <= set(poz._DURGUN))
        self.assertGreater(len(set(secilen)), 2)
        self.assertLess(sum("cep" in ad for ad in secilen), 40)

    def test_haric(self):
        self.assertIsNone(poz.oto_poz("walking", haric={"yuruyen"}))
        self.assertTrue(all(poz.oto_poz("", 1, n, haric={"ayakta"}) != "ayakta" for n in range(50)))

    def test_grup_dizilisi(self):
        self.assertEqual(poz.oto_poz(eslik.SELFIE[2], 3), "uclu_selfie")
        self.assertEqual(poz.oto_poz("A candid moment walking arm in arm", 2), "yan_yana_yuruyus")
        self.assertEqual(poz.oto_poz("A candid moment at a small table", 4), "dortlu_masa")
        self.assertIsNone(poz.oto_poz("A candid moment by the water, hauling one net", 2))
        for kac, duzenler in eslik._POZ.items():
            for dizilis, _ in duzenler:
                ad = poz.oto_poz(dizilis, kac + 1)
                self.assertTrue(ad is None or ad in poz.GRUPLAR)

    def test_kadraj(self):
        for soz, ad in (
            ("a close-up shot", "yakin"), ("waist-up, a little off centre", "bel"), ("knees-up from a few steps away", "bel"),
            ("a full-length shot, head to toe", "boydan"), ("from a few steps away, the person left of centre", "boydan"),
            ("a wide shot from about six metres away", "uzak"), ("an arm's-length selfie", "bel"), ("", None),
        ):  # fmt: skip
            with self.subTest(soz):
                self.assertEqual(poz.kadraj_adi(soz), ad)


class Adlar(unittest.TestCase):
    def test_butun_yollar_bilinen_ada_cikar(self):
        tekli = set(poz._GOVDE.values()) | set(poz._EL.values()) | {a for a in poz._BIRLESIK.values() if a}
        tekli |= {a for _, adlar in poz._OTURAN_IZI + poz._OTURMA_YERI + poz._AYAKTA_IZI for a in adlar or ()}
        tekli |= set(poz._DURGUN + poz._DURGUN_OTURAN + poz.SORULAN) | poz.BOYDAN | poz.YUZSUZ
        self.assertEqual(tekli - set(poz.TEKLI), set())
        self.assertEqual({a for d in poz._KAFILE.values() for a in d.values()} - set(poz.GRUPLAR), set())
        for duzenler in poz._KAFILE.values():
            for kac, ad in duzenler.items():
                self.assertIn(kac, (2, 3, 4), ad)

    @unittest.skipUnless((KOK / "deney" / "poz" / "kutuphane.py").exists(), "poz kütüphanesi yok")
    def test_kutuphaneyle_ayni(self):
        sys.path.insert(0, str(KOK / "deney" / "poz"))
        import grup
        import kutuphane

        self.assertEqual(set(poz.TEKLI), set(kutuphane.adlar()))
        self.assertEqual(set(poz.GRUPLAR), set(grup.adlar()))
        for kac, duzenler in ((k, set(grup.adlar(k))) for k in (2, 3, 4)):
            self.assertEqual({d[kac] for d in poz._KAFILE.values() if kac in d} - duzenler, set())

    def test_istem_cumleleri_kurallardan_gecer(self):
        for ad, cumle in poz.INGILIZCE.items():
            with self.subTest(ad):
                kurallar.prompt_denetle(cumle)
                self.assertTrue(cumle.isascii())

    def test_menu_ve_cevap(self):
        secenekler = poz.menu()
        self.assertEqual([d for d, _ in secenekler[:2]], ["oto", "kapali"])
        self.assertEqual(len({e for _, e in secenekler}), len(secenekler))
        for deger, etiket in secenekler[2:]:
            self.assertEqual(poz.addan(etiket), deger)
            self.assertEqual(poz.addan(deger), deger)
        self.assertEqual(
            [poz.addan(c) for c in ("Oto", "Kapalı", "yürüsün", "bağdaş", "bilmem ne")],
            ["oto", "kapali", "yuruyen", "yerde_bagdas", None],
        )


if __name__ == "__main__":
    unittest.main()

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kod"))
import netles
import sohbet

ELIF = [{"kod": "elif-1111", "isim": "Elif Kaya", "cinsiyet": "kadin", "meslek": "mimar"}]
SECILI = netles.KAYITLI + "elif-1111"


def coz(cumle, son=False):
    return netles.coz(cumle, ELIF if son else (), "elif-1111" if son else None)


def alanlar(cumle, son=False, cevap="", ayarlar=None, detayli=False):
    sorulan = []

    def soran(soru, secenekler):
        sorulan.append(soru)
        return cevap

    netles.sor(cumle, coz(cumle, son), ayarlar or {}, soran, detayli)
    return [alan for alan, *_ in netles.sirayla(coz(cumle, son), {}, ayarlar, detayli)], sorulan


def cevapla(cumle, *cevaplar, son=False):
    sira = iter(cevaplar)
    return netles.sor(cumle, coz(cumle, son), {}, lambda *_: next(sira, ""))


class Sorulanlar(unittest.TestCase):
    def kontrol(self, beklenen, son=False):
        for cumle, istenen in beklenen:
            with self.subTest(cumle=cumle):
                self.assertEqual(alanlar(cumle, son)[0], istenen.split())

    def test_tam_istek_sorulmaz(self):
        self.kontrol((c, "") for c in (
            "bir kız parkta kitap okuyor", "bir kiz parkta kitap okuyor", "kiz parkta kitap okuyo",
            "uzaktan, parkta yürüyen bir adam", "kadın portresi", "3 fotoğraf, bir kadın", "pencereden bakan kadın",
            "Sabah erken saatlerde Bursa'da bir çay bahçesinde oturmuş gazete okuyan kırk yaşlarında gözlüklü bir adam",
        ))  # fmt: skip

    def test_kim_belli_degilse_sorulur(self):
        self.kontrol((
            ("kitap okuyor", "kim yer mesafe"), ("kitap okuyan biri", "kim yer mesafe"), ("denizde yüzüyor", "kim"),
            ("30 yaşında gözlüklü bir mimar, İzmir, 4 fotoğraf", "kim"), ("vesikalık", "kim"),
            ("köpek gezdiriyor", "kim yer mesafe"), ("köpeğiyle parkta", "kim eylem mesafe"), ("ablasıyla parkta", "kim eylem mesafe"),
        ))  # fmt: skip

    def test_eksik_olan_sorulur(self):
        self.kontrol((
            ("bir kadın", "yer eylem mesafe"), ("Mehmet kahve içiyor", "yer"), ("Elif parkta", "eylem"),
            ("elbise giymiş bir kadın parkta", "eylem renk boy"), ("koyu mavi kazaklı adam kafede", "eylem"),
            ("parka giymiş bir adam yürüyor", "yer"), ("arkadaşlarıyla kafede oturan bir kadın", "kisi"),
            ("bir çift sahilde yürüyor", ""),
        ))  # fmt: skip

    def test_mekan_ve_nesnede_once_biri_olsun_mu(self):
        self.kontrol((c, "biri") for c in ("kitap", "parkta", "Kadıköy'de vapurda", "deniz kenarında", "masada bir fincan kahve", "güneş batıyor"))

    def test_insansiz_ve_duzenleme_sorulmaz(self):
        self.kontrol((c, "") for c in (
            "kahve ve simit fotoğrafı, 2 tane", "boğazda gün batımı manzarası", "boş bir sokak", "parkta kimse olmasın",
            "parkta koşan bir köpek", "sokakta uyuyan kedi", "3 numarayı yeniden yap", "3 numarayı yeniden yap, bu sefer gülsün",
        ))  # fmt: skip

    def test_gecmis_kendiliginden_kullanilmaz(self):
        a = coz("kitap okuyor", son=True)
        secenekler = next(netles.sirayla(a, {}))[2]
        self.assertIn((SECILI, "Elif Kaya (mimar) · son çizilen"), secenekler)
        self.assertEqual(alanlar("kız gülsün", son=True)[0], ["hangisi", "yer"])
        for cumle in ("kitap okuyor", "kız parkta", "adam gülsün", "bir kız parkta kitap okuyor"):
            with self.subTest(cumle=cumle):
                tam, cevaplar = cevapla(cumle, son=True)
                self.assertTrue(netles.yeni_kisi_mi(coz(cumle, son=True), cevaplar))

    def test_acikca_anilan_kisi_sorulmaz(self):
        cumleler = ("onu sahilde çiz", "bir tane daha", "Elif parkta yürüsün", "sahilde bir tane daha ekle")
        self.kontrol([(c, "") for c in cumleler], son=True)
        for cumle in ("aynı kız", "onu sahilde çiz", "bir tane daha"):
            self.assertNotIn("kim", alanlar(cumle, son=True)[0])
            self.assertFalse(netles.yeni_kisi_mi(coz(cumle, son=True), {}))

    def test_oturum_basinda_da_onceki_kisiler_secilir(self):
        kisiler = [*ELIF, {"kod": "emre-2222", "isim": "Emre Ak", "cinsiyet": "erkek", "yas": 40}]
        secenekler = next(netles.sirayla(netles.coz("kitap okuyor", kisiler), {}))[2]
        self.assertEqual([e for _, e in secenekler], ["Kadın", "Erkek", "Emre Ak (40)", "Elif Kaya (mimar)"])
        tam, cevaplar = netles.sor("kitap okuyor", netles.coz("kitap okuyor", kisiler), {}, lambda s, o: o[2][0] if "Kadın" in s else "")
        self.assertEqual((tam, netles.secilen_kod(cevaplar)), ("kitap okuyor", "emre-2222"))

    def test_kayitli_ayar_sorulmaz(self):
        self.assertEqual(alanlar("bir kadın", ayarlar={"mekan": "çay bahçesi", "mesafe": "uzak"})[0], ["eylem"])

    def test_detayli_saat_yas_ve_yanindaki(self):
        soru = alanlar("bir kız parkta kitap okuyor", detayli=True)[0]
        self.assertEqual(soru, ["mesafe", "zaman", "yas", "arkadas"])

    def test_set(self):
        self.assertEqual(alanlar("set 34 yaşında bir mimar")[0], ["kim", "sehir", "tema"])
        self.assertEqual(alanlar("set 34 yaşında erkek bir mimar, İzmir, hafta sonu")[0], [])
        tam, _ = cevapla("set")
        self.assertRegex(tam, r"^set, bir (kadın|erkek)$")


class Birlestirme(unittest.TestCase):
    def test_cevaplar_cumleye_eklenir(self):
        tam, cevaplar = cevapla("kitap okuyor", "bir erkek", "kütüphanede", "boydan")
        self.assertEqual(tam, "bir erkek, kitap okuyor, kütüphanede, boydan")
        self.assertEqual(netles.secimler(cevaplar), {"mesafe": "boydan"})

    def test_oto_cumleye_karismaz(self):
        self.assertEqual(cevapla("kitap okuyor")[0], "kitap okuyor")

    def test_renk_ve_boy_giysinin_onune(self):
        tam, _ = cevapla("elbise giymiş bir kadın parkta", "", "kırmızı", "diz boyu")
        self.assertEqual(tam, "diz boyu kırmızı elbise giymiş bir kadın parkta")

    def test_ayni_kisi_ve_yeni_biri(self):
        _, cevaplar = cevapla("kitap okuyor", SECILI, son=True)
        self.assertEqual(netles.secilen_kod(cevaplar), "elif-1111")
        self.assertFalse(netles.yeni_kisi_mi(coz("kitap okuyor", son=True), cevaplar))
        tam, _ = cevapla("kız gülsün", "yeni biri", son=True)
        self.assertEqual(tam, "yeni bir kadın, kız gülsün")

    def test_kimse_olmasin_sorulari_bitirir(self):
        tam, cevaplar = cevapla("parkta", netles.KIMSESIZ, "yürüyor")
        self.assertEqual((tam, len(cevaplar)), ("parkta", 1))
        self.assertFalse(netles.yeni_kisi_mi(coz("parkta"), cevaplar))

    def test_taninmayan_yer(self):
        self.assertTrue(cevapla("bir kadın yürüyor", "lunapark")[0].endswith("yer: lunapark"))

    def test_yas_sayisi_denetime_girer(self):
        a = coz("kitap okuyor")
        tam, _ = netles.sor("kitap okuyor", a, {}, lambda soru, _: "15" if "yaş" in soru else "", detayli=True)
        with self.assertRaises(netles.yazar.kisi.Ret):
            netles.yazar.kisi.istek_denetle(tam)

    def test_soru_ayari(self):
        self.assertEqual([sohbet.gecerli("soru", d) for d in ("detayli", "kapali", "x")], ["detayli", "kapali", None])

    def test_duz_soran(self):
        girdiler = iter(["2", "", "o"])
        soran = netles.duz_soran(lambda _: next(girdiler), lambda *_: None)
        tam, cevaplar = netles.sor("kitap okuyor", coz("kitap okuyor"), {}, soran)
        self.assertEqual((tam, cevaplar), ("bir erkek, kitap okuyor", {"kim": "bir erkek"}))


if __name__ == "__main__":
    unittest.main()

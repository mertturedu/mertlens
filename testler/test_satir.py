import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kod"))
import satir

LISTE = (satir.Oneri("/ayar", "/ayar"), satir.Oneri("/ayarlar", "/ayarlar"), satir.Oneri("/set", "/set", bekler=True))


def yaz(s, tuslar):
    return [s.bas(t) for t in tuslar]


def yeni(gecmis=()):
    return satir.Satir(lambda m: [o for o in LISTE if o.tam.startswith(m.rstrip()) and " " not in m], gecmis)


class Duzenleme(unittest.TestCase):
    def test_oneriden_enter_calistirir(self):
        s = yeni()
        self.assertEqual(yaz(s, ["/", "a", "asagi", "gir"])[-1], True)
        self.assertEqual(s.metin, "/ayarlar")

    def test_tab_tamamlar_gondermez(self):
        s = yeni()
        self.assertEqual(yaz(s, ["/", "a", "sekme"])[-1], False)
        self.assertEqual(s.metin, "/ayar ")

    def test_yazi_isteyen_komut_enterla_beklemeye_gecer(self):
        s = yeni()
        self.assertEqual(yaz(s, ["/", "s", "gir"])[-1], False)
        self.assertEqual((s.metin, s.bas("gir")), ("/set ", True))

    def test_dosya_yolu_oldugu_gibi_gider(self):
        s = yeni()
        yaz(s, "/Users/x/a.png")
        self.assertEqual((s.oneriler(), s.bas("gir"), s.metin), ([], True, "/Users/x/a.png"))

    def test_silme_ve_imlec(self):
        s = yeni()
        yaz(s, [*"kırmızı elbise", "sozcuk_sil", *"kazak", "bas", "ileri_sil", "K", "son", "sil"])
        self.assertEqual(s.metin, "Kırmızı kaza")

    def test_gecmis_ve_taslak(self):
        s = yeni(["bir", "iki"])
        yaz(s, ["x", "yukari", "yukari"])
        self.assertEqual(s.metin, "bir")
        yaz(s, ["asagi", "asagi"])
        self.assertEqual(s.metin, "x")

    def test_esc_listeyi_kapatir(self):
        s = yeni()
        yaz(s, ["/", "kacis"])
        self.assertEqual(s.oneriler(), [])

    def test_dar_ucbirimde_imlec_alt_satira_iner(self):
        s = yeni()
        yaz(s, "a" * 8)
        _, imlec_satiri, imlec_sutunu, son = satir._cizim(s, [], 10)
        self.assertEqual((imlec_satiri, imlec_sutunu, son), (1, 0, 1))


if __name__ == "__main__":
    unittest.main()

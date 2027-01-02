"""Sonucu değiştiren söz ve sayılar kurallar.py'de kalsın."""

import ast
import sys
import unittest
from pathlib import Path

KOD = Path(__file__).resolve().parents[1] / "kod"
sys.path.insert(0, str(KOD))
import kurallar

MODULLER = "netles secim sartlar atif eslik tarif yazar kisi poz senaryo yonetmen cekim isik ciz uret yuz yuz_aktar referans kamera dogal".split()
# yol, adres, alan adı ve ekran yazısı gibi sonucu değiştirmeyenler
IZINLI = {
    "ciz": {"KISILER", "TEK", "ISTEKLER", "URET", "KARE_ALANLARI", "TURKCE", "YARDIM"},
    "kisi": {"ALANLAR", "KARE_ALANLARI", "SART_ALANLARI"},
    "senaryo": {"KADRAJLAR"},
    "yazar": {"ADRES", "ACILIS_SURESI", "YANIT_SURESI", "_ACICI"},
    "netles": {"KIMSESIZ", "KAYITLI", "_KISI", "_SEHIRLER", "_YER"},
    "uret": {"os.environ['HF_HUB_OFFLINE']", "os.environ['HF_HUB_DISABLE_TELEMETRY']"},
    "yuz": {"BULMA_MODELI", "TANIMA_MODELI"},
    "referans": {"AD"},
}


def _agac(ad):
    return ast.parse((KOD / f"{ad}.py").read_text(encoding="utf-8")).body


class TekYer(unittest.TestCase):
    def test_modullerde_kural_sabiti_yok(self):
        for ad in MODULLER:
            for dugum in _agac(ad):
                if not isinstance(dugum, (ast.Assign, ast.AnnAssign)):
                    continue
                hedef = ast.unparse(dugum.targets[0] if isinstance(dugum, ast.Assign) else dugum.target)
                degerli = any(isinstance(d, ast.Constant) and isinstance(d.value, (str, int, float)) for d in ast.walk(dugum.value))
                with self.subTest(modul=ad, sabit=hedef):
                    self.assertFalse(degerli and hedef not in IZINLI.get(ad, ()), "kurallar.py'ye yazılmalı")

    def test_kurallarda_ad_iki_kez_tanimlanmaz(self):
        adlar = [h.id for d in _agac("kurallar") if isinstance(d, ast.Assign) for h in d.targets if isinstance(h, ast.Name)]
        self.assertEqual(sorted({a for a in adlar if adlar.count(a) > 1}), [])

    def test_yas_sinirlari(self):
        self.assertEqual((kurallar.ASGARI_YAS, kurallar.RESIT_YAS), (23, 18))


if __name__ == "__main__":
    unittest.main()

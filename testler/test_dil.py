import ast
import sys
import unittest
from pathlib import Path

KOD = Path(__file__).resolve().parents[1] / "kod"
sys.path.insert(0, str(KOD))
import arayuz
import dil
import kurallar
import netles
import platform_
import sohbet


def metinler():
    """Ekrana çevrilerek yazılan bütün Türkçe sözler."""
    bulunan = set()
    for yol in KOD.glob("*.py"):
        for dugum in ast.walk(ast.parse(yol.read_text(encoding="utf-8"))):
            if isinstance(dugum, ast.Call) and getattr(dugum.func, "id", getattr(dugum.func, "attr", "")) == "t" and dugum.args:
                if isinstance(ilk := dugum.args[0], ast.Constant) and isinstance(ilk.value, str):
                    bulunan.add(ilk.value)
    bulunan |= {a for _, a in sohbet.AYARLAR.values()} | {a for d in sohbet.DEGERLER.values() for a in d.values() if a}
    bulunan |= set(sohbet.KOMUTLAR.values()) | set(arayuz.AD.values()) | {g for g, _ in arayuz.GRUPLAR}
    bulunan |= set(arayuz.ETIKET.values()) | set(arayuz.KISI_ETIKETI.values()) | {arayuz.YAZ, platform_.BU_BILGISAYAR}
    bulunan |= {getattr(kurallar, a) for a in dir(kurallar) if a.endswith("NEDENI")}
    for cumle in ("kitap okuyor", "bisiklet", "bir kadın", "elbise giymiş biri", "arkadaşlarıyla bir adam", "set", "kahve içiyor parkta"):
        a = netles.coz(cumle)
        for alan, soru, secenekler in netles.sirayla(a, {"biri": "bir kadın"}, detayli=True):
            if alan not in ("renk", "boy"):
                bulunan.add(soru)
            bulunan |= {e for _, e in secenekler}
    for yer in (netles._YER_GENEL, netles._EYLEM_GENEL, *[y for _, y in netles._YER_EYLEME_GORE], *[e for _, e in netles._EYLEM_YERE_GORE]):
        bulunan |= {e for _, e in netles._secenek(*yer)}
    bulunan |= {e for _, e in netles._secenek(*(e for _, e in netles._NESNEDEN))}
    return bulunan


class Ceviri(unittest.TestCase):
    def test_her_sozun_ingilizcesi_var(self):
        # aynı kalan sözler: ayar değerleri ve özel adlar
        ayni = {"English", "normal", "23-30", "30-45", "Türkçe", "Dil / Language", "Türkçe arayüz", "English interface"}
        self.assertEqual(sorted(metinler() - set(dil.EN) - ayni), [])

    def test_ingilizcede_fazla_yer_tutucu_yok(self):
        import re

        for turkce, ingilizce in dil.EN.items():
            with self.subTest(turkce=turkce):
                self.assertLessEqual(set(re.findall(r"\{\w+\}", ingilizce)), set(re.findall(r"\{\w+\}", turkce)))


if __name__ == "__main__":
    unittest.main()

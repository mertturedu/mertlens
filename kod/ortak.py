import contextlib
import hashlib
import os
import sys
import time
from pathlib import Path

from dil import t
import gpu_durumu
import platform_

KOK = Path(__file__).resolve().parents[1]
CIKTI = KOK / "cikti"
MODELLER = KOK / "base"
KILIT = Path(os.environ.get("MERTLENS_KILIT") or KOK / ".gpu.kilit")
ASGARI_BOS_YUZDE = platform_.ASGARI_BOS_YUZDE
EN_FAZLA_BEKLEME = 2 * 60 * 60
YOKLAMA_ARALIGI = 1
HABER_ARALIGI = 60


def bellek_durumu():
    return platform_.bellek_durumu()


def bellek_uygun():
    baski, bos = bellek_durumu()
    return baski == 1 and bos >= ASGARI_BOS_YUZDE


def sira_al():
    kilit = open(KILIT, "a")
    basla = time.monotonic()
    son = time.monotonic() + EN_FAZLA_BEKLEME
    bekleniyor = False
    haber = 0
    while True:
        if bellek_uygun():
            if os.environ.get("SIRA") == "gpu":  # sira.py kilidi bizim adımıza tutuyor
                return kilit
            if platform_.kilitle(kilit):
                if bellek_uygun():
                    if bekleniyor:
                        print(t("Sıra alındı ({sn} sn bekledi).", sn=int(time.monotonic() - basla)), flush=True)
                    return kilit
                platform_.birak(kilit)
        if time.monotonic() >= haber:
            gecen = int((time.monotonic() - basla) // 60)
            print(t("Ekran kartı (GPU) dolu, bekleniyor ({gecen} dk; en fazla 2 saat).", gecen=gecen) + "\n  "
                  f"{gpu_durumu.neden(*bellek_durumu(), ASGARI_BOS_YUZDE, KILIT)}", flush=True)
            bekleniyor = True
            haber = time.monotonic() + HABER_ARALIGI
        if time.monotonic() >= son:
            sys.exit(t("2 saat içinde GPU sırası ya da yeterli boş bellek bulunamadı."))
        time.sleep(YOKLAMA_ARALIGI)


@contextlib.contextmanager
def gpu_sirasi():
    kilit = sira_al()
    try:
        yield
    finally:
        platform_.kilit_kapat(kilit)


def kilit_bos():
    if not KILIT.exists():
        return True
    with open(KILIT, "a") as kilit:
        if not platform_.kilitle(kilit):
            return False
        platform_.birak(kilit)
    return True


def sha256(yol):
    with open(yol, "rb") as dosya:
        return hashlib.file_digest(dosya, "sha256").hexdigest()

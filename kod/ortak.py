import contextlib
import fcntl
import hashlib
import os
import re
import subprocess
import sys
import time
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
CIKTI = KOK / "cikti"
MODELLER = KOK / "base"
KILIT = Path(os.environ.get("MERTLENS_KILIT") or KOK / ".gpu.kilit")
ASGARI_BOS_YUZDE = 55
EN_FAZLA_BEKLEME = 2 * 60 * 60
YOKLAMA_ARALIGI = 1


def bellek_durumu():
    baski = subprocess.check_output(["sysctl", "-n", "kern.memorystatus_vm_pressure_level"], text=True)
    ozet = subprocess.check_output(["memory_pressure", "-Q"], text=True)
    bos = re.search(r"free percentage:\s*(\d+)%", ozet)
    return int(baski), int(bos.group(1))


def bellek_uygun():
    baski, bos = bellek_durumu()
    return baski == 1 and bos >= ASGARI_BOS_YUZDE


def sira_al():
    kilit = open(KILIT, "a")
    basla = time.monotonic()
    son = time.monotonic() + EN_FAZLA_BEKLEME
    bekleniyor = False
    while True:
        if bellek_uygun():
            if os.environ.get("SIRA") == "gpu":  # sira.py kilidi bizim adımıza tutuyor
                return kilit
            try:
                fcntl.flock(kilit, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                pass
            else:
                if bellek_uygun():
                    if bekleniyor:
                        print(f"Sıra alındı ({int(time.monotonic() - basla)} sn bekledi).", flush=True)
                    return kilit
                fcntl.flock(kilit, fcntl.LOCK_UN)
        if not bekleniyor:
            print("GPU sırası ve yeterli boş bellek bekleniyor (başka bir GPU işi ya da dolu bellek; en fazla 2 saat)...", flush=True)
            bekleniyor = True
        if time.monotonic() >= son:
            sys.exit("2 saat içinde GPU sırası ya da yeterli boş bellek bulunamadı.")
        time.sleep(YOKLAMA_ARALIGI)


@contextlib.contextmanager
def gpu_sirasi():
    kilit = sira_al()
    try:
        yield
    finally:
        kilit.close()


def kilit_bos():
    if not KILIT.exists():
        return True
    with open(KILIT, "a") as kilit:
        try:
            fcntl.flock(kilit, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return False
    return True


def sha256(yol):
    with open(yol, "rb") as dosya:
        return hashlib.file_digest(dosya, "sha256").hexdigest()

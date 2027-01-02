"""Ekran kartı beklenirken kullanıcıya neyin tuttuğunu söyler."""

import os
import re
import subprocess
import sys

from dil import t

BIRIM = {"K": 1 / 1024**2, "M": 1 / 1024, "G": 1}


def _calistir(*komut):
    try:
        return subprocess.run(komut, capture_output=True, text=True, timeout=15).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def surec_adi(pid):
    satir = _calistir("ps", "-o", "command=", "-p", str(pid)).strip()
    if not satir:
        return t("bilinmeyen süreç")
    betik = re.search(r"([^/\s]+\.py)\b", satir)
    program = satir.split()[0].rsplit("/", 1)[-1]
    return f"{program} {betik.group(1)}" if betik else program


def kilidi_tutanlar(kilit):
    pidler = [int(p) for p in _calistir("lsof", "-t", str(kilit)).split() if p.isdigit()]
    return [p for p in pidler if p != os.getpid()]


def bellek_yiyenler(adet=3):
    """[(pid, GB)]; yalnız macOS, ekran kartı belleği de sayılır."""
    if sys.platform != "darwin":
        return []
    cikti = _calistir("top", "-l", "1", "-o", "mem", "-n", str(adet), "-stats", "pid,mem")
    satirlar = re.findall(r"(?m)^(\d+)\*?\s+([\d.]+)([KMG])[+-]?\s*$", cikti)
    return [(int(pid), float(boy) * BIRIM[birim]) for pid, boy, birim in satirlar][-adet:]


def neden(baski, bos, gereken, kilit):
    satirlar = []
    tutanlar = kilidi_tutanlar(kilit)
    if tutanlar:
        satirlar.append(t("Ekran kartı sırasında (çizen ya da bekleyen): ") + ", ".join(f"{surec_adi(p)} (no {p})" for p in tutanlar))
    if bos < gereken or baski != 1:
        satirlar.append(t("Bellek dolu: boş %{bos}, çizim için en az %{gereken} gerekli.", bos=bos, gereken=gereken))
        yiyen = [f"{surec_adi(p)} {gb:.1f} GB" for p, gb in bellek_yiyenler()]
        if yiyen:
            satirlar.append(t("En çok bellek kullanan: ") + ", ".join(yiyen))
    return "\n  ".join(satirlar) or t("Ekran kartı sırası başka bir işte.")

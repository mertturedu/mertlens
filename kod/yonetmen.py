import re
import zlib
from kurallar import (
    YONETMEN_KIYAFETLER as KIYAFETLER,
    YONETMEN_AYAKTA as AYAKTA,
    YONETMEN_OTURAN as OTURAN,
    YONETMEN_AYAKTA_SAHNE as AYAKTA_SAHNE,
    YONETMEN_OTURAN_SAHNE as OTURAN_SAHNE,
    YONETMEN_MESAFELER as MESAFELER,
    YONETMEN_YARIM_AN as YARIM_AN,
    YONETMEN_BOYDAN as BOYDAN,
    YONETMEN_BOY_ISTER as _BOY_ISTER,
    YONETMEN_OTURMA_YERI as _OTURMA_YERI,
    YONETMEN_DURAGAN as _DURAGAN,
    YONETMEN_BAKISLAR as BAKISLAR,
    YONETMEN_PORTRE_BAKISLARI as PORTRE_BAKISLARI,
    YONETMEN_EYLEM_BAKISI as _EYLEM_BAKISI,
    YONETMEN_KADRAJLAR as KADRAJLAR,
    YONETMEN_ISIKLAR as ISIKLAR,
    YONETMEN_CEVRELER as CEVRELER,
    YONETMEN_KAPANIS as KAPANIS,
    YONETMEN_ISTENEN as _ISTENEN,
    YONETMEN_POZ as _POZ,
    YONETMEN_IFADE as _IFADE,
    YONETMEN_MESAFE as _MESAFE,
    YONETMEN_OTURMA_SOZU,
    YONETMEN_HAREKET_AYIRICI,
    YONETMEN_BAKIS_AYIRICI,
    KISI_BASTAKI_OZNE,
)


def kiyafet_sec(anahtar, sira):
    """Plan kıyafet yazmadıysa referanstaki giysi her kareye kopyalanmasın."""
    return KIYAFETLER[(zlib.crc32(str(anahtar).encode()) + sira) % len(KIYAFETLER)]


def duragan(hareket):
    metin = re.sub(KISI_BASTAKI_OZNE, "", str(hareket or "")).strip(" .")
    return all(_DURAGAN.match(p.strip(" .")) for p in re.split(YONETMEN_HAREKET_AYIRICI, metin) if p.strip(" ."))


def durus(hareket, sahne, anahtar, sira, portre):
    """Durağan hareketi poz verilmemiş bir duruşla değiştirir, iş yapılan kareye yarım kalmış an ekler."""
    metin = re.sub(KISI_BASTAKI_OZNE, "", str(hareket or "")).strip(" .")
    if not duragan(metin):
        return metin if portre else f"{metin}, {YARIM_AN}"
    oturuyor = bool(re.search(YONETMEN_OTURMA_SOZU, metin)) or (not metin and bool(_OTURMA_YERI.search(sahne or "")))
    havuz = OTURAN if oturuyor else AYAKTA
    if not portre:
        havuz += OTURAN_SAHNE if oturuyor else AYAKTA_SAHNE
    return havuz[(zlib.crc32(str(anahtar).encode()) + sira) % len(havuz)]


def mesafe_sec(anahtar, sira, hareket=""):
    if _BOY_ISTER.search(hareket or ""):
        return BOYDAN
    return MESAFELER[(zlib.crc32(str(anahtar).encode()) // 7 + sira) % len(MESAFELER)]


def bakis_sec(hareket, anahtar, sira, portre):
    """Göz ve ağız yapılan işi izler; iş yoksa havuzdan sırayla."""
    if not portre:
        for iz, bakis in _EYLEM_BAKISI:
            if re.search(rf"(?i)\b(?:{iz})\b", hareket or ""):
                return bakis
    havuz = PORTRE_BAKISLARI if portre else BAKISLAR
    return havuz[(zlib.crc32(str(anahtar).encode()) // 3 + sira) % len(havuz)]


def yonlendir(anahtar, sira):
    """Aynı kişinin kareleri havuzlarda sırayla ilerler, böylece tekrar etmez."""
    kayma = zlib.crc32(str(anahtar).encode())
    havuzlar = {"bakis": BAKISLAR, "kadraj": KADRAJLAR, "isik": ISIKLAR, "cevre": CEVRELER}
    return {ad: havuz[(kayma // (n + 1) + sira) % len(havuz)] for n, (ad, havuz) in enumerate(havuzlar.items())}


def arindir(istek, hareket):
    """Kullanıcı istemediyse modelin eklediği bakış, gülümseme ve kadraj sözlerini atar."""
    if _ISTENEN.search(istek or ""):
        return hareket
    parcalar = re.split(YONETMEN_BAKIS_AYIRICI, str(hareket or ""))
    return ", ".join(p.strip(" .") for p in parcalar if p.strip(" .") and not _POZ.search(p))


def ifade_var(hareket):
    return bool(_IFADE.search(hareket or ""))


def mesafe_var(hareket):
    return bool(_MESAFE.search(hareket or ""))

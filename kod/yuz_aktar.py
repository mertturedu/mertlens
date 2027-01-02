"""Stüdyonun çizdiği sahnede yalnız yüz bölgesini, yine stüdyonun çizdiği portredeki yüzle değiştirir."""

import re

import cv2
import numpy as np
from PIL import Image

import kurallar
import platform_
import yuz
from kurallar import (
    AKTAR_KENAR as KENAR,
    AKTAR_KAT as KAT,
    AKTAR_DENEMELER as DENEMELER,
    AKTAR_ARKA_SINIRI as ARKA_SINIRI,
    AKTAR_DAR_PAY as DAR_PAY,
    AKTAR_MERCEKTE as _MERCEKTE,
    AKTAR_GOZ_ASAGIDA as GOZ_ASAGIDA,
    AKTAR_DONUK_BAS as DONUK_BAS,
    AKTAR_GOZ_KAZANCI as GOZ_KAZANCI,
    AKTAR_ISTEM,
    AKTAR_KISI,
    AKTAR_ORTADAKI,
    AKTAR_MERCEGE_BAKIS,
    AKTAR_AYNI_NOKTAYA,
    AKTAR_GOZLUK,
    AKTAR_KIRPIM_DIKEY,
    AKTAR_DAR_KAYMA,
    AKTAR_MASKE_EKSEN,
    AKTAR_MASKE_KENAR_PAYI,
    AKTAR_MASKE_YUMUSATMA,
    AKTAR_RENK_SINIRI,
    AKTAR_ISIK_SINIRI,
    AKTAR_ISIK_EKSEN,
    AKTAR_ISIK_YUMUSATMA,
    AKTAR_GOZ_YAMASI,
    AKTAR_GOZ_YUMUSATMA,
    AKTAR_NOKTA_OLCEKLERI,
    AKTAR_MASKE_DIKEY,
    AKTAR_ASIL_DIKEY,
    AKTAR_ISIK_DIKEY,
    AKTAR_BAS_DISI,
    AKTAR_FARK_BULANIKLIGI,
)


def istem(gozluklu, kalabalik=False, sahne=""):
    """Görsel modeli adı geçen şeyi çizdiği için gözlük yalnız gözlüklü kişide anılır."""
    tutulan = AKTAR_GOZLUK if gozluklu else ""
    kim = AKTAR_ORTADAKI if kalabalik else AKTAR_KISI
    # "aynı noktaya" denince model bakışı merceğin üstüne kaydırabiliyor
    bakis = AKTAR_MERCEGE_BAKIS if _MERCEKTE.search(sahne) else AKTAR_AYNI_NOKTAYA
    return AKTAR_ISTEM.format(kim=kim, bakis=bakis, tutulan=tutulan)


def kirp(sahne, hedef, kimlik=None, konum="", adet=0, kat=KAT):
    """Yüz çevresini 768'lik kare olarak yazar; yüzün sahnedeki yerini döndürür, yüz yoksa None."""
    resim = yuz.oku(kurallar.referans_denetle(str(sahne)))
    bulunan = yuz.en_buyuk_yuz(resim) if kimlik is None else yuz.asil_yuz(resim, kimlik, konum, adet)
    if bulunan is None:
        return None
    x, y, gen, yuk = bulunan[:4]
    kenar = int(min(round(kat * max(gen, yuk)), *resim.shape[:2]))
    sol = int(np.clip(x + gen / 2 - kenar / 2, 0, resim.shape[1] - kenar))
    ust = int(np.clip(y + yuk * AKTAR_KIRPIM_DIKEY - kenar / 2, 0, resim.shape[0] - kenar))
    parca = resim[ust : ust + kenar, sol : sol + kenar]
    yontem = cv2.INTER_CUBIC if kenar < KENAR else cv2.INTER_AREA
    platform_.resim_yaz(hedef, cv2.resize(parca, (KENAR, KENAR), interpolation=yontem))
    return sol, ust, kenar


def daralt(kaynak, hedef):
    with Image.open(kaynak) as ac:
        gen, yuk = ac.size
        kutu = (int(gen * DAR_PAY), int(yuk * (DAR_PAY - AKTAR_DAR_KAYMA)), int(gen * (1 - DAR_PAY)), int(yuk * (1 - DAR_PAY - AKTAR_DAR_KAYMA)))
        ac.crop(kutu).resize((gen, yuk), Image.Resampling.LANCZOS).save(hedef)
    return hedef


def _maske(bulunan, kenar):
    """Baş bölgesinin tamamı: model başı biraz döndürünce eski yüzün kenarı dışarıda kalmasın."""
    x, y, gen, yuk = bulunan[:4]
    maske = np.zeros((kenar, kenar), np.float32)
    merkez, eksen = (int(x + gen / 2), int(y + yuk * AKTAR_MASKE_DIKEY)), (int(gen * AKTAR_MASKE_EKSEN[0]), int(yuk * AKTAR_MASKE_EKSEN[1]))
    cv2.ellipse(maske, merkez, eksen, 0, 0, 360, 1.0, -1)
    pay = max(3, int(kenar * AKTAR_MASKE_KENAR_PAYI))
    maske[:pay] = maske[-pay:] = 0
    maske[:, :pay] = maske[:, -pay:] = 0
    return cv2.GaussianBlur(maske, (0, 0), max(1.0, gen * AKTAR_MASKE_YUMUSATMA))


def _ortadaki(bulunan, kenar):
    """Kırpım asıl yüze göre kurulur; yanındakinin yüzü daha büyük olabilir."""
    return min(bulunan, key=lambda y: (y[0] + y[2] / 2 - kenar / 2) ** 2 + (y[1] + y[3] / 2 - kenar * AKTAR_ASIL_DIKEY) ** 2, default=None)


def _renk_esle(yeni, asil):
    a, b = (cv2.cvtColor(r, cv2.COLOR_BGR2LAB).astype(np.float32) for r in (asil, yeni))
    for kanal in range(3):
        oran = float(np.clip(a[..., kanal].std() / max(b[..., kanal].std(), 1e-3), *AKTAR_RENK_SINIRI))
        b[..., kanal] = (b[..., kanal] - b[..., kanal].mean()) * oran + a[..., kanal].mean()
    return cv2.cvtColor(np.clip(b, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)


def _isik_esle(yeni, asil, bulunan):
    """Yüzün parlaklığını ve karşıtlığını sahnedeki yüzünkine çeker; renge dokunmaz."""
    x, y, gen, yuk = bulunan[:4]
    merkez, eksen = (int(x + gen / 2), int(y + yuk * AKTAR_ISIK_DIKEY)), (int(gen * AKTAR_ISIK_EKSEN[0]), int(yuk * AKTAR_ISIK_EKSEN[1]))
    ic = np.zeros(yeni.shape[:2], np.float32)
    cv2.ellipse(ic, merkez, eksen, 0, 0, 360, 1.0, -1)
    a, b = (cv2.cvtColor(r, cv2.COLOR_BGR2LAB).astype(np.float32) for r in (asil, yeni))
    secili, eski = ic > 0, b[..., 0].copy()
    oran = float(np.clip(a[..., 0][secili].std() / max(eski[secili].std(), 1e-3), *AKTAR_ISIK_SINIRI))
    hedef = (eski - eski[secili].mean()) * oran + a[..., 0][secili].mean()
    b[..., 0] = eski + (hedef - eski) * cv2.GaussianBlur(ic, (0, 0), gen * AKTAR_ISIK_YUMUSATMA)
    return cv2.cvtColor(np.clip(b, 0, 255).round().astype(np.uint8), cv2.COLOR_LAB2BGR)


# yalnız asıl kişinin eylemi: arka planda gazete okuyan biri aktarımı kapatmamalı
def goz_asagida(kare):
    return bool(GOZ_ASAGIDA.search(" ".join(str(kare.get(alan) or "") for alan in ("hareket", "sart", "cekim"))))


def arka_farki(yeni, asil, maske):
    """Baş dışındaki alanın ne kadar yeniden çizildiği."""
    dis = maske < AKTAR_BAS_DISI
    a, b = (cv2.GaussianBlur(cv2.cvtColor(r, cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), AKTAR_FARK_BULANIKLIGI) for r in (yeni, asil))
    fark = a - b
    return float(np.abs(fark[dis] - np.median(fark[dis])).mean())


def _noktalar(resim):
    """Tek ölçekte göz noktası kayabiliyor; birkaç ölçeğin ortancası alınır, yüz yoksa None."""
    bulunan = []
    for boy in AKTAR_NOKTA_OLCEKLERI:
        y = yuz.en_buyuk_yuz(cv2.resize(resim, (boy, boy)))
        if y is not None:
            bulunan.append(y[4:10].reshape(3, 2) * resim.shape[0] / boy)
    return np.median(bulunan, axis=0) if bulunan else None


def bas_donuk(noktalar):
    sag, sol, burun = noktalar
    ara = sol - sag
    return abs(float(np.dot(burun - (sag + sol) / 2, ara))) > DONUK_BAS * float(np.dot(ara, ara))


def goz_geri(asil, yeni):
    """İnik gözü ve kapağı zeminden geri koyar; baş dönükse None."""
    a, b = _noktalar(asil), _noktalar(yeni)
    if a is None or b is None or bas_donuk(a):
        return None
    ara = float(np.linalg.norm(b[1] - b[0]))
    aci = float(np.degrees(np.arctan2(b[1][1] - b[0][1], b[1][0] - b[0][0])))
    sonuc = yeni.astype(np.float32)
    for eski, simdi in zip(a[:2], b[:2]):
        kay = np.float32([[1, 0, simdi[0] - eski[0]], [0, 1, simdi[1] - eski[1]]])
        tasinan = cv2.warpAffine(asil, kay, (yeni.shape[1], yeni.shape[0]), flags=cv2.INTER_LANCZOS4)
        yama = np.zeros(yeni.shape[:2], np.float32)
        eksen = (int(ara * AKTAR_GOZ_YAMASI[0]), int(ara * AKTAR_GOZ_YAMASI[1]))
        cv2.ellipse(yama, (int(simdi[0]), int(simdi[1])), eksen, aci, 0, 360, 1.0, -1)
        yama = cv2.GaussianBlur(yama, (0, 0), max(1.0, ara * AKTAR_GOZ_YUMUSATMA))
        halka = (yama > 0.05) & (yama < 0.6)
        fark = np.median(yeni[halka].astype(np.float32) - tasinan[halka], axis=0)
        sonuc = sonuc * (1 - yama[..., None]) + np.clip(tasinan + fark, 0, 255) * yama[..., None]
    return sonuc.round().astype(np.uint8)


def kazandirdi(kimlik, zemin, son):
    once, sonra = yuz.benzerlik(kimlik, zemin), yuz.benzerlik(kimlik, son)
    return once is None or (sonra is not None and sonra - once >= GOZ_KAZANCI)


def yapistir(sahne, cizilen, yer, hedef, goz_inik=False):
    """Çizilen baş bölgesini sahneye yumuşak kenarla oturtur; yüz yoksa ya da arka plan değiştiyse False."""
    resim = yuz.oku(sahne)
    sol, ust, kenar = yer
    asil = resim[ust : ust + kenar, sol : sol + kenar].copy()
    yeni = np.array(Image.fromarray(yuz.oku(cizilen)).resize((kenar, kenar), Image.Resampling.LANCZOS))
    a = _ortadaki(yuz.ayri_yuzler(asil), kenar)
    if a is None or yuz.en_buyuk_yuz(yeni) is None:
        return False
    maske = _maske(a, kenar)
    if arka_farki(yeni, asil, maske) > ARKA_SINIRI:
        return False
    karisim = maske[..., None]
    yeni = _isik_esle(_renk_esle(yeni, asil), asil, a)
    if goz_inik:
        yeni = goz_geri(asil, yeni)
        if yeni is None:
            return False
    resim[ust : ust + kenar, sol : sol + kenar] = (yeni * karisim + asil * (1 - karisim)).round().astype(np.uint8)
    platform_.resim_yaz(hedef, resim)
    return True

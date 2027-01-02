"""Stüdyonun çizdiği sahnede yalnız yüz bölgesini, yine stüdyonun çizdiği portredeki yüzle değiştirir."""

import re

import cv2
import numpy as np
from PIL import Image

import kurallar
import platform_
import yuz

KENAR = 768
KAT = 2.2
# model bazen sahne yerine portreyi çizer; o zaman başka kırpım ve tohum denenir
# (kırpım katı, sıkı kimlik kırpımı mı, tohum farkı)
DENEMELER = ((KAT, False, 0), (KAT, True, 0), (1.7, True, 1))
ARKA_SINIRI = 20.0
# portrenin arkası görünmeyince model onu sahnenin yerine koyamıyor
DAR_PAY = 0.2
_MERCEKTE = re.compile(r"\b(?:on|into|at|to) the (?:camera )?lens\b")


def istem(gozluklu, kalabalik=False, sahne=""):
    """Görsel modeli adı geçen şeyi çizdiği için gözlük yalnız gözlüklü kişide anılır."""
    tutulan = "glasses, " if gozluklu else ""
    kim = "the person in the middle of image 1" if kalabalik else "the person in image 1"
    # "aynı noktaya" denince model bakışı merceğin üstüne kaydırabiliyor
    bakis = "look straight into the camera lens as in image 1" if _MERCEKTE.search(sahne) else "look at the same spot"
    return (
        f"Image 1 is a photo. Give {kim} the facial identity of the person in image 2: the same eye shape and "
        "colour, eyebrows, nose, face shape and jaw as image 2. "
        f"The face and expression come from image 1: the eyes {bakis}, the eyelids are open just as far, "
        "and the brows, lips and jaw stay in the same position. Image 2 supplies the shape of the features. "
        "Keep the head angle, hair, "
        f"{tutulan}lighting, colours and background of image 1."
    )


def kirp(sahne, hedef, kimlik=None, konum="", adet=0, kat=KAT):
    """Yüz çevresini 768'lik kare olarak yazar; yüzün sahnedeki yerini döndürür, yüz yoksa None."""
    resim = yuz.oku(kurallar.referans_denetle(str(sahne)))
    bulunan = yuz.en_buyuk_yuz(resim) if kimlik is None else yuz.asil_yuz(resim, kimlik, konum, adet)
    if bulunan is None:
        return None
    x, y, gen, yuk = bulunan[:4]
    kenar = int(min(round(kat * max(gen, yuk)), *resim.shape[:2]))
    sol = int(np.clip(x + gen / 2 - kenar / 2, 0, resim.shape[1] - kenar))
    ust = int(np.clip(y + yuk * 0.55 - kenar / 2, 0, resim.shape[0] - kenar))
    parca = resim[ust : ust + kenar, sol : sol + kenar]
    yontem = cv2.INTER_CUBIC if kenar < KENAR else cv2.INTER_AREA
    platform_.resim_yaz(hedef, cv2.resize(parca, (KENAR, KENAR), interpolation=yontem))
    return sol, ust, kenar


def daralt(kaynak, hedef):
    with Image.open(kaynak) as ac:
        gen, yuk = ac.size
        kutu = (int(gen * DAR_PAY), int(yuk * (DAR_PAY - 0.03)), int(gen * (1 - DAR_PAY)), int(yuk * (1 - DAR_PAY - 0.03)))
        ac.crop(kutu).resize((gen, yuk), Image.Resampling.LANCZOS).save(hedef)
    return hedef


def _maske(bulunan, kenar):
    """Baş bölgesinin tamamı: model başı biraz döndürünce eski yüzün kenarı dışarıda kalmasın."""
    x, y, gen, yuk = bulunan[:4]
    maske = np.zeros((kenar, kenar), np.float32)
    merkez, eksen = (int(x + gen / 2), int(y + yuk * 0.5)), (int(gen * 0.9), int(yuk * 0.82))
    cv2.ellipse(maske, merkez, eksen, 0, 0, 360, 1.0, -1)
    pay = max(3, int(kenar * 0.04))
    maske[:pay] = maske[-pay:] = 0
    maske[:, :pay] = maske[:, -pay:] = 0
    return cv2.GaussianBlur(maske, (0, 0), max(1.0, gen * 0.09))


def _ortadaki(bulunan, kenar):
    """Kırpım asıl yüze göre kurulur; yanındakinin yüzü daha büyük olabilir."""
    return min(bulunan, key=lambda y: (y[0] + y[2] / 2 - kenar / 2) ** 2 + (y[1] + y[3] / 2 - kenar * 0.45) ** 2, default=None)


def _renk_esle(yeni, asil):
    a, b = (cv2.cvtColor(r, cv2.COLOR_BGR2LAB).astype(np.float32) for r in (asil, yeni))
    for kanal in range(3):
        oran = float(np.clip(a[..., kanal].std() / max(b[..., kanal].std(), 1e-3), 0.8, 1.25))
        b[..., kanal] = (b[..., kanal] - b[..., kanal].mean()) * oran + a[..., kanal].mean()
    return cv2.cvtColor(np.clip(b, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)


def _isik_esle(yeni, asil, bulunan):
    """Yüzün parlaklığını ve karşıtlığını sahnedeki yüzünkine çeker; renge dokunmaz."""
    x, y, gen, yuk = bulunan[:4]
    merkez, eksen = (int(x + gen / 2), int(y + yuk * 0.54)), (int(gen * 0.45), int(yuk * 0.5))
    ic = np.zeros(yeni.shape[:2], np.float32)
    cv2.ellipse(ic, merkez, eksen, 0, 0, 360, 1.0, -1)
    a, b = (cv2.cvtColor(r, cv2.COLOR_BGR2LAB).astype(np.float32) for r in (asil, yeni))
    secili, eski = ic > 0, b[..., 0].copy()
    oran = float(np.clip(a[..., 0][secili].std() / max(eski[secili].std(), 1e-3), 0.85, 1.2))
    hedef = (eski - eski[secili].mean()) * oran + a[..., 0][secili].mean()
    b[..., 0] = eski + (hedef - eski) * cv2.GaussianBlur(ic, (0, 0), gen * 0.08)
    return cv2.cvtColor(np.clip(b, 0, 255).round().astype(np.uint8), cv2.COLOR_LAB2BGR)


# aktarım yere ya da işe bakan gözü kaldırıyor, sonradan yamamak yüzü bozuyor
GOZ_ASAGIDA = re.compile(r"(?i)\b(?:looking closely|looking down|eyes down|eyelids lowered|head bowed|reading (?:a|the)|eyes on (?:it|the page|the steps))\b")

# yalnız asıl kişinin eylemi: arka planda gazete okuyan biri aktarımı kapatmamalı
def goz_asagida(kare):
    return bool(GOZ_ASAGIDA.search(" ".join(str(kare.get(alan) or "") for alan in ("hareket", "sart", "cekim"))))


def arka_farki(yeni, asil, maske):
    """Baş dışındaki alanın ne kadar yeniden çizildiği."""
    dis = maske < 0.02
    a, b = (cv2.GaussianBlur(cv2.cvtColor(r, cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 6) for r in (yeni, asil))
    fark = a - b
    return float(np.abs(fark[dis] - np.median(fark[dis])).mean())


# burnu göz ortasından bu kadar (göz arasına oranla) kayan baş dönüktür; göz yaması oturmuyor
DONUK_BAS = 0.3
GOZ_KAZANCI = 0.05


def _noktalar(resim):
    """Tek ölçekte göz noktası kayabiliyor; birkaç ölçeğin ortancası alınır, yüz yoksa None."""
    bulunan = []
    for boy in (256, 320, 448, 512, 640):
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
        eksen = (int(ara * 0.30), int(ara * 0.17))
        cv2.ellipse(yama, (int(simdi[0]), int(simdi[1])), eksen, aci, 0, 360, 1.0, -1)
        yama = cv2.GaussianBlur(yama, (0, 0), max(1.0, ara * 0.05))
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

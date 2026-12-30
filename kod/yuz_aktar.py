"""Stüdyonun çizdiği sahnede yalnız yüz bölgesini, yine stüdyonun çizdiği portredeki yüzle değiştirir."""

import cv2
import numpy as np
from PIL import Image

import kurallar
import yuz

KENAR = 768
KAT = 2.2
def istem(gozluklu, kalabalik=False, ifade=""):
    """Görsel modeli adı geçen şeyi çizdiği için gözlük yalnız gözlüklü kişide anılır."""
    tutulan = "glasses, " if gozluklu else ""
    kim = "the person in the middle of image 1" if kalabalik else "the person in image 1"
    return (
        f"Image 1 is a photo. Give {kim} the facial identity of the person in image 2: the same eye shape and "
        "colour, eyebrows, nose, face shape and jaw as image 2. "
        f"{f'The face shows {ifade}, as in image 1. ' if ifade else 'The expression stays as in image 1. '}"
        "Keep the head angle, gaze, hair, "
        f"{tutulan}lighting, colours and background of image 1."
    )


def kirp(sahne, hedef, kimlik=None, konum="", adet=0):
    """Yüz çevresini 768'lik kare olarak yazar; yüzün sahnedeki yerini döndürür, yüz yoksa None."""
    resim = yuz.oku(kurallar.referans_denetle(str(sahne)))
    bulunan = yuz.en_buyuk_yuz(resim) if kimlik is None else yuz.asil_yuz(resim, kimlik, konum, adet)
    if bulunan is None:
        return None
    x, y, gen, yuk = bulunan[:4]
    kenar = int(min(round(KAT * max(gen, yuk)), *resim.shape[:2]))
    sol = int(np.clip(x + gen / 2 - kenar / 2, 0, resim.shape[1] - kenar))
    ust = int(np.clip(y + yuk * 0.55 - kenar / 2, 0, resim.shape[0] - kenar))
    parca = resim[ust : ust + kenar, sol : sol + kenar]
    yontem = cv2.INTER_CUBIC if kenar < KENAR else cv2.INTER_AREA
    cv2.imwrite(str(hedef), cv2.resize(parca, (KENAR, KENAR), interpolation=yontem))
    return sol, ust, kenar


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


def yapistir(sahne, cizilen, yer, hedef):
    """Çizilen baş bölgesini sahneye yumuşak kenarla oturtur; çizimde yüz yoksa False."""
    resim = yuz.oku(sahne)
    sol, ust, kenar = yer
    asil = resim[ust : ust + kenar, sol : sol + kenar].copy()
    yeni = np.array(Image.fromarray(yuz.oku(cizilen)).resize((kenar, kenar), Image.Resampling.LANCZOS))
    a = _ortadaki(yuz.ayri_yuzler(asil), kenar)
    if a is None or yuz.en_buyuk_yuz(yeni) is None:
        return False
    karisim = _maske(a, kenar)[..., None]
    yeni = _isik_esle(_renk_esle(yeni, asil), asil, a)
    resim[ust : ust + kenar, sol : sol + kenar] = (yeni * karisim + asil * (1 - karisim)).round().astype(np.uint8)
    cv2.imwrite(str(hedef), resim)
    return True

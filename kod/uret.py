import argparse
import contextlib
import io
import json
import os
import re
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

from dil import t
import ilerleme
import int8
import kurallar
import motor
import ortak
import platform_
import yuz_aktar
from kurallar import ASGARI_YAS
from PIL import Image

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"

KIPLER = {
    "portre": {
        "klasor": "z-image-turbo-q8",
        "model": "mflux-community/z-image-turbo-mflux-q8",
        "temel_model": "z-image-turbo",
        "adim": 8,
    },
    "temel": {
        "klasor": "z-image-base-q8",
        "model": "mflux-community/z-image-base-mflux-q8",
        "temel_model": "z-image",
        "adim": 30,
    },
    "sahne": {
        "klasor": "flux2-klein-4b-q8",
        "model": "mflux-community/flux2-klein-4b-mflux-q8",
        "temel_model": "flux2-klein-4b",
        "adim": 4,
    },
    "yuz": {
        "klasor": "flux2-klein-4b-q8",
        "model": "mflux-community/flux2-klein-4b-mflux-q8",
        "temel_model": "flux2-klein-4b",
        "adim": 4,
    },
}
REFERANSLI = ("sahne", "yuz")
CIZIM_ORANI = 1
TEMEL_KILAVUZ = 4.0
IKINCI_GECIS_GUCU = 0.5


def tam_sayi(deger):
    return type(deger) is int


def guvenli_ad(deger):
    return isinstance(deger, str) and re.fullmatch(r"[\w-]+", deger) is not None


def guvenli_klasor(deger):
    return isinstance(deger, str) and all(guvenli_ad(parca) for parca in deger.split("/"))


def referans_hatalari(istek):
    referanslar = istek["referanslar"]
    if not isinstance(referanslar, list) or not all(isinstance(r, str) and r for r in referanslar):
        return ["'referanslar' dosya yollarından oluşan bir liste olmalı"]
    if istek["model"] not in REFERANSLI:
        return ["'referanslar' yalnız 'sahne' ve 'yuz' kipinde kullanılır"] if referanslar else []
    if not referanslar:
        return ["'sahne' kipinde 'referanslar' zorunlu"]
    hatalar = []
    for referans in referanslar:
        try:
            kurallar.referans_denetle(referans)
        except ValueError as hata:
            hatalar.append(str(hata))
    return hatalar


def istek_oku(yol):
    try:
        istek = json.loads(yol.read_text(encoding="utf-8"))
    except (OSError, ValueError) as hata:
        sys.exit(f"İstek dosyası okunamadı: {hata}")
    if not isinstance(istek, dict):
        sys.exit("İstek dosyası bir JSON nesnesi olmalı.")

    hatalar = []
    if not guvenli_ad(istek.get("ad")):
        hatalar.append("'ad' eksik ya da geçersiz")
    if "klasor" in istek and not guvenli_klasor(istek["klasor"]):
        hatalar.append("'klasor' cikti/ altında göreli bir yol olmalı")
    kip = istek.setdefault("model", "portre")
    istek.setdefault("referanslar", [])
    if kip in tuple(KIPLER):
        istek.setdefault("adim", KIPLER[kip]["adim"])
        hatalar += referans_hatalari(istek)
    else:
        hatalar.append("'model' 'portre', 'temel', 'sahne' ya da 'yuz' olmalı")
    for alan in ("genislik", "yukseklik"):
        if not tam_sayi(istek.get(alan)) or istek[alan] <= 0 or istek[alan] % 16:
            hatalar.append(f"'{alan}' 16'nın katı olan pozitif bir tam sayı olmalı")
    if not tam_sayi(istek.get("adim")) or istek["adim"] <= 0:
        hatalar.append("'adim' pozitif bir tam sayı olmalı")

    kisiler = istek.get("kisiler")
    if not isinstance(kisiler, list) or not kisiler:
        kisiler = []
        hatalar.append("'kisiler' boş ya da eksik")
    gorulen = set()
    for sira, kisi in enumerate(kisiler, 1):
        if not isinstance(kisi, dict):
            hatalar.append(f"{sira}. kişi bir JSON nesnesi değil")
            continue
        kimlik = kisi.get("id")
        ad = f"{sira}. kişi ({kimlik})"
        if not guvenli_ad(kimlik):
            hatalar.append(f"{ad}: 'id' eksik ya da geçersiz")
        elif kimlik in gorulen:
            hatalar.append(f"{ad}: 'id' tekrar ediyor")
        else:
            gorulen.add(kimlik)
        if not tam_sayi(kisi.get("tohum")) or kisi["tohum"] < 0:
            hatalar.append(f"{ad}: 'tohum' eksik ya da geçersiz")
        if not kurallar.yas_gecerli_mi(kisi.get("yas")):
            hatalar.append(f"{ad}: 'yas' eksik ya da {ASGARI_YAS}'ten küçük")
        if not isinstance(kisi.get("prompt"), str) or not kisi["prompt"].strip():
            hatalar.append(f"{ad}: 'prompt' eksik")
        else:
            try:
                kurallar.prompt_denetle(kisi["prompt"])
            except kurallar.Ret as ret:
                hatalar.append(f"{ad}: {ret}")
        if kip == "yuz":
            try:
                kurallar.referans_denetle(str(kisi.get("zemin") or ""))
            except ValueError as hata:
                hatalar.append(f"{ad}: {hata}")

    if hatalar:
        sys.exit("İstek reddedildi:\n  " + "\n  ".join(hatalar))
    return istek


def cikti_klasoru(istek):
    return ortak.CIKTI / istek.get("klasor", istek["ad"])


def hedef_yolu(istek, kisi):
    return cikti_klasoru(istek) / f"{kisi['id']}-t{kisi['tohum']}.png"


def model_klasoru(kip):
    if motor.ad() != "mflux":
        return motor.klasor(kip)
    return ortak.MODELLER / KIPLER[kip]["klasor"]


def model_hazir(klasor):
    if motor.ad() != "mflux":
        return motor.hazir(klasor)
    try:
        for bolum in ("transformer", "text_encoder", "vae"):
            dizin = json.loads((klasor / bolum / "model.safetensors.index.json").read_text())
            if not all((klasor / bolum / parca).is_file() for parca in set(dizin["weight_map"].values())):
                return False
    except (OSError, ValueError, KeyError):
        return False
    return all((klasor / "tokenizer" / ad).is_file() for ad in ("tokenizer.json", "tokenizer_config.json"))


def model_surumu(klasor):
    if motor.ad() != "mflux":
        return motor.surum(klasor)
    for bilgi in sorted(klasor.glob(".cache/huggingface/download/**/*.metadata")):
        return bilgi.read_text().split("\n", 1)[0].strip()
    kurulum = (ortak.KOK / "kur.sh").read_text(encoding="utf-8")
    satir = re.search(rf"^\s*(?:dis_)?indir \S+ (\S+) {re.escape(klasor.name)}(?:\s|$)", kurulum, re.M)
    return satir.group(1) if satir else None


def deneme(istek, kisiler):
    print("İstek geçerli.")
    for kisi in kisiler:
        hedef = hedef_yolu(istek, kisi)
        durum = "atlanacak (var)" if hedef.exists() else "üretilecek"
        print(f"  {kisi['id']}: {durum} -> {hedef.relative_to(ortak.KOK)}")
    baski, bos = ortak.bellek_durumu()
    uygunluk = "uygun" if baski == 1 and bos >= ortak.ASGARI_BOS_YUZDE else "uygun değil"
    print(f"Bellek: baskı düzeyi {baski}, boş %{bos} ({uygunluk})")
    print(f"GPU kilidi: {'boş' if ortak.kilit_bos() else 'dolu'} ({ortak.KILIT})")
    klasor = model_klasoru(istek["model"])
    print(f"Model: {'hazır' if model_hazir(klasor) else 'eksik'} ({klasor})")


def kaydet(sonuc, istek, kisi, saniye):
    hedef = hedef_yolu(istek, kisi)
    kip = KIPLER[istek["model"]]
    bilgi = {
        "sentetik": True,
        "model": kip["model"],
        "temel_model": kip["temel_model"],
        "model_surumu": model_surumu(model_klasoru(istek["model"])),
        "tohum": kisi["tohum"],
        "adim": istek["adim"],
        "genislik": istek["genislik"],
        "yukseklik": istek["yukseklik"],
        "prompt": kisi["prompt"],
        "referanslar": istek["referanslar"],
        "kisi": {k: v for k, v in kisi.items() if k not in ("prompt", "tohum")},
        "sure_saniye": saniye,
        "zaman": datetime.now().astimezone().isoformat(timespec="seconds"),
    }
    bilgi.update(motor.kunye(istek["model"]))
    # PNG en son yerine konur: yarım kalan bir çalışma görseli "var" saydırmaz.
    with tempfile.TemporaryDirectory(dir=hedef.parent) as gecici:
        taslak = Path(gecici) / hedef.name
        sonuc.save(path=taslak)
        bilgi["sha256"] = ortak.sha256(taslak)
        hedef.with_suffix(".json").write_text(json.dumps(bilgi, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(taslak, hedef)


class IkiGecis:
    """Temel model yerleşimi çizer, hızlı model onun üstünden büyük bölümünü yeniden çizer; ikisi aynı anda bellekte durmaz."""

    def __init__(self):
        self.izleyiciler = []
        self.callbacks = self

    def register(self, izleyici):
        self.izleyiciler.append(izleyici)

    def _yukle(self, kip):
        model = z_image_yukle(kip)
        for izleyici in self.izleyiciler:
            model.callbacks.register(izleyici)
        return model

    def generate_image(self, width, height, **secenekler):
        with tempfile.TemporaryDirectory() as gecici:
            ilk = Path(gecici) / "ilk.png"
            model = self._yukle("temel")
            model.generate_image(width=width, height=height, **secenekler).image.save(ilk)
            del model
            motor.bellek_bosalt()
            model = self._yukle("portre")
            genislik, yukseklik = cizim_boyu("portre", width, height)
            sonuc = model.generate_image(
                seed=secenekler["seed"], prompt=secenekler["prompt"], num_inference_steps=KIPLER["portre"]["adim"],
                width=genislik, height=yukseklik, image_path=ilk, image_strength=IKINCI_GECIS_GUCU,
            )
            del model
            motor.bellek_bosalt()
        return Hazir(sonuc.image.resize((width, height), Image.Resampling.LANCZOS))


def model_yukle(kip):
    if kip == "temel":
        return IkiGecis()
    if kip == "portre":
        return z_image_yukle(kip)
    if motor.ad() != "mflux":
        return motor.yukle(kip)
    from mflux.models.common.config.model_config import ModelConfig

    yol = str(model_klasoru(kip))
    if kip in REFERANSLI:
        from mflux.models.flux2.variants import Flux2KleinEdit

        return Flux2KleinEdit(model_config=ModelConfig.flux2_klein_4b(), model_path=yol)


def z_image_yukle(kip):
    if motor.ad() != "mflux":
        return motor.yukle(kip)
    from mflux.models.common.config.model_config import ModelConfig
    from mflux.models.z_image.variants.z_image import ZImage

    yol = str(model_klasoru(kip))

    if kip == "temel":
        return ZImage(model_config=ModelConfig.z_image(), model_path=yol)
    return int8.uygula(ZImage(model_config=ModelConfig.z_image_turbo(), model_path=yol))


def referans_girdisi(istek):
    if istek["model"] not in REFERANSLI:
        return {}
    try:
        return {"image_paths": [kurallar.referans_denetle(r) for r in istek["referanslar"]]}
    except ValueError as hata:
        sys.exit(f"İstek reddedildi: {hata}")


def yuz_aktarimi(model, istek, kisi, girdi):
    """Çizilmiş sahnede yalnız yüzü değiştirir; sahnede ya da sonuçta yüz yoksa None."""
    zemin = kurallar.referans_denetle(kisi["zemin"])
    if kisi.get("goz_koru"):
        with Image.open(zemin) as resim:
            return Hazir(resim.convert("RGB"))
    with tempfile.TemporaryDirectory(dir=cikti_klasoru(istek)) as gecici:
        kirpim, son, dar = (Path(gecici) / f"{ad}.png" for ad in ("kirpim", "son", "dar"))
        kimlik = girdi["image_paths"][0]
        for sira, (kat, dar_mi, fark) in enumerate(yuz_aktar.DENEMELER):
            # mflux var olan dosyanın üstüne yazmaz; her deneme ayrı ad ister
            cizilen = Path(gecici) / f"yuz-{sira}.png"
            yer = yuz_aktar.kirp(zemin, kirpim, girdi["image_paths"][0], kisi.get("konum", ""), kisi.get("adet", 0), kat)
            if yer is None:
                return None
            model.generate_image(
                seed=kisi["tohum"] + fark, prompt=kisi["prompt"], num_inference_steps=istek["adim"],
                width=yuz_aktar.KENAR, height=yuz_aktar.KENAR,
                image_paths=[kirpim, yuz_aktar.daralt(kimlik, dar) if dar_mi else kimlik, *girdi["image_paths"][1:]],
            ).save(path=cizilen)
            if yuz_aktar.yapistir(zemin, cizilen, yer, son, kisi.get("goz_inik", False)):
                break
        else:
            # inik göz yamalanamadıysa ya da kazanç yoksa bakışı doğru olan zemin kalır
            son = None
        if kisi.get("goz_inik") and (son is None or not yuz_aktar.kazandirdi(kimlik, zemin, son)):
            son = zemin
        if son is None:
            return None
        with Image.open(son) as resim:
            return Hazir(resim.copy())


class Hazir:
    def __init__(self, resim):
        self.resim = resim

    def save(self, path):
        self.resim.save(path, exif=kurallar.sentetik_exif())


def cizim_boyu(kip, genislik, yukseklik):
    """Oran 1: kullanıcı doğrudan hedef boyda çizilen görünümü seçti."""
    oran = CIZIM_ORANI if kip == "portre" else 1
    return tuple(round(boy * oran / 16) * 16 for boy in (genislik, yukseklik))


def ciz_kucult(model, istek, **secenekler):
    hedef = (istek["genislik"], istek["yukseklik"])
    genislik, yukseklik = cizim_boyu(istek["model"], *hedef)
    if istek["model"] == "temel":
        secenekler["guidance"] = TEMEL_KILAVUZ
    sonuc = model.generate_image(width=genislik, height=yukseklik, **secenekler)
    if (genislik, yukseklik) == hedef:
        return Hazir(sonuc.image)
    return Hazir(sonuc.image.resize(hedef, Image.Resampling.LANCZOS))


def metni_onden_kodla(model, kip, kisiler):
    """İstemler çizimden önce kodlanır, metin kodlayıcı bellekten bırakılır; görüntü değişmez."""
    if motor.ad() != "mflux":
        return
    istemler = dict.fromkeys(k["prompt"] for k in kisiler)
    # mflux önbelleği 32 istem tutar; fazlasında kodlayıcı gerekir
    if kip == "portre" and hasattr(model, "_encode_prompts") and len(istemler) <= 32:
        for istem in istemler:
            model._encode_prompts(prompt=istem, negative_prompt=None, guidance=0.0)
    elif kip in REFERANSLI and hasattr(model, "_encode_prompt_pair"):
        import mlx.core as mx

        gommeler = {i: model._encode_prompt_pair(prompt=i, negative_prompt=" ", guidance=1.0) for i in istemler}
        mx.eval([g for cift in gommeler.values() for g in cift if g is not None])
        model._encode_prompt_pair = lambda *, prompt, **_: gommeler[prompt]
    else:
        return
    model.text_encoder = None
    motor.bellek_bosalt()


def uret(istek, kisiler, sure):
    with ortak.gpu_sirasi():
        baslangic = time.monotonic()
        kalanlar = [k for k in kisiler if not hedef_yolu(istek, k).exists()]
        if not kalanlar:
            print(t("Beklerken tüm görseller üretilmiş."))
            return
        girdi = referans_girdisi(istek)

        motor.hazirla()
        tur = {"portre": "Portre", "temel": "Kaliteli kare", "sahne": "Sahne", "yuz": "Yüz"}[istek["model"]]
        tur = t(tur)
        with ilerleme.Asama(t("{tur} modeli yükleniyor", tur=tur), gecici=True), contextlib.redirect_stdout(io.StringIO()):
            model = model_yukle(istek["model"])
            metni_onden_kodla(model, istek["model"], kalanlar)
        izleyici = ilerleme.AdimIzleyici()
        if hasattr(model, "callbacks"):
            model.callbacks.register(izleyici)
        cikti_klasoru(istek).mkdir(parents=True, exist_ok=True)

        for sira, kisi in enumerate(kalanlar, 1):
            if sure is not None and time.monotonic() - baslangic >= sure:
                print(t("Süre doldu; {n} görsel sonraki çalıştırmaya kaldı.", n=len(kalanlar) - sira + 1))
                break
            basla = time.monotonic()
            hangisi = t("(kimlik)") if kisi["id"] == "00" else t("(kare {no})", no=kisi["id"])
            with ilerleme.Asama(t("{tur} çiziliyor", tur=tur) + f" {sira}/{len(kalanlar)} {hangisi}") as asama:
                izleyici.asama = asama
                sonuc = yuz_aktarimi(model, istek, kisi, girdi) if istek["model"] == "yuz" else ciz_kucult(
                    model,
                    istek,
                    seed=kisi["tohum"],
                    prompt=kisi["prompt"],
                    num_inference_steps=istek["adim"],
                    **girdi,
                )
            saniye = round(time.monotonic() - basla, 1)
            if sonuc is None:
                print(t("  Kare {no}: sahnede yüz seçilemedi.", no=kisi["id"]))
                continue
            kaydet(sonuc, istek, kisi, saniye)


def main():
    ayristirici = argparse.ArgumentParser(description="İstek dosyasındaki kişiler için görsel üretir.")
    ayristirici.add_argument("istek", type=Path)
    ayristirici.add_argument("--sadece", metavar="id1,id2")
    ayristirici.add_argument(
        "--sure", type=float, metavar="SANIYE", help="sıra alındıktan bu kadar sonra yeni görsele başlama"
    )
    ayristirici.add_argument("--deneme", action="store_true")
    secenek = ayristirici.parse_args()

    istek = istek_oku(secenek.istek)
    kisiler = istek["kisiler"]
    if secenek.sadece is not None:
        secilen = {s.strip() for s in secenek.sadece.split(",") if s.strip()}
        bilinmeyen = secilen - {k["id"] for k in kisiler}
        if bilinmeyen or not secilen:
            sys.exit(f"--sadece içinde bilinmeyen ya da boş id: {', '.join(sorted(bilinmeyen))}")
        kisiler = [k for k in kisiler if k["id"] in secilen]

    if secenek.deneme:
        deneme(istek, kisiler)
        return

    yapilacaklar = [k for k in kisiler if not hedef_yolu(istek, k).exists()]
    if len(yapilacaklar) < len(kisiler):
        print(f"Üretilecek: {len(yapilacaklar)}, atlanan (var): {len(kisiler) - len(yapilacaklar)}")
    if not yapilacaklar:
        return
    klasor = model_klasoru(istek["model"])
    if not model_hazir(klasor):
        sys.exit(f"Model eksik: {klasor}. Önce kur.sh tamamlanmalı.")
    platform_.oncelik_dusur()
    uret(istek, yapilacaklar, secenek.sure)


if __name__ == "__main__":
    main()

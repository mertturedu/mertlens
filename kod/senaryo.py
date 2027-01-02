"""Tek kişi için birbirini tutan 12 karelik set: gün akışı, yer, giysi, duruş, kadraj, ışık ve arkadaş."""

import random
import re

import eslik
import isik as isik_durumu
import kisi
import sartlar
import secim
from kurallar import sade
from kurallar import (
    SENARYO_ADET as ADET,
    SENARYO_KIMLIK_EYLEMI as KIMLIK_EYLEMI,
    SENARYO_KADRAJ_SIRASI as KADRAJ_SIRASI,
    SENARYO_SAATLER as SAATLER,
    SENARYO_TEMALAR as TEMALAR,
    SENARYO_KIYI as _KIYI,
    SENARYO_VAPUR as _VAPUR,
    SENARYO_HAVALAR as _HAVALAR,
    SENARYO_KIYAFET as _KIYAFET,
    SENARYO_ISLER as _ISLER,
    SENARYO_GULUS as _GULUS,
    SENARYO_HAFIF as _HAFIF,
    SENARYO_SAKIN as _SAKIN,
    SENARYO_UYKULU as _UYKULU,
    SENARYO_SAHNELER as _SAHNELER,
    SENARYO_AKISLAR as _AKISLAR,
    SENARYO_YERDE as _YERDE,
    SENARYO_CEKIMLER as _CEKIMLER,
    SENARYO_MANZARA as _MANZARA,
    SENARYO_SAKIN_YOL as SAKIN_YOL,
    SENARYO_COCUKLU_YER as _COCUKLU_YER,
    SENARYO_SET_IZI as _SET_IZI,
    SENARYO_SET_SOZU as _SET_SOZU,
    SENARYO_ICIN as _ICIN,
    SENARYO_TEMA_IZLERI as _TEMA_IZLERI,
    SENARYO_YURUR as _YURUR,
    SENARYO_MERCEK as _MERCEK,
    SENARYO_MERCEGE_EN_COK as MERCEGE_EN_COK,
    SENARYO_BOS_BAKIS as _BOS_BAKIS,
    SENARYO_ELDEKI as _ELDEKI,
    SENARYO_SESLENILMIS as _SESLENILMIS,
    SENARYO_ARKADASA as _ARKADASA,
    SENARYO_CANLI_IFADELER as _CANLI_IFADELER,
    SENARYO_ADAYLAR,
    SENARYO_EKLEME,
    SENARYO_ON_IKI,
    SENARYO_KISI_EKI,
    SENARYO_RASTGELE_TEMALAR,
    SENARYO_HAVA_PAYI,
    SENARYO_TEMA_GIYSISI,
    SENARYO_AKSAM_ISIGI,
    SENARYO_EYLEM_ARALIGI,
    SENARYO_SELFIE_EYLEMI,
    SENARYO_ELDEKINE_BAKIS,
    SENARYO_TELEFONA_BAKIS,
    SENARYO_RAHAT_DURUS,
    SENARYO_SELFIE_KADRAJI,
    KISI_SELFIE_IZI,
    SENARYO_ARKA_IZI,
    SENARYO_BASTAKI_EDAT,
    SENARYO_TELEFON_IZI,
)

KADRAJLAR = secim.MESAFELER | {"selfie": SENARYO_SELFIE_KADRAJI}


def _cekim_adaylari(poz, kadraj, sahne):
    """Çekim sahneyle çelişmesin."""
    manzara = bool(_MANZARA.search(sahne))
    if kadraj == "selfie":
        if isik_durumu.icerisi(sahne):
            return SENARYO_ADAYLAR["selfie_ic"]
        return (*SENARYO_ADAYLAR["selfie"], *(SENARYO_ADAYLAR["selfie_manzara"] if manzara else ()))
    if kadraj == "yakin":
        return SENARYO_ADAYLAR["yakin"]
    if poz.startswith("masada"):
        return SENARYO_ADAYLAR["masa"]
    if isik_durumu.icerisi(sahne):
        return SENARYO_ADAYLAR["ic"]
    if poz in ("basamakta", "merdivende"):
        return SENARYO_ADAYLAR["basamak"]
    if poz.startswith("yuruyen"):
        return SENARYO_ADAYLAR["yuruyen"]
    bank = SENARYO_ADAYLAR["bank"] if "bench" in sahne else ()
    return (*SENARYO_ADAYLAR["durus"], *(SENARYO_ADAYLAR["durus_manzara"] if manzara else ()), *bank)


def set_istegi(metin):
    duz = sade(metin)
    if re.search(SENARYO_EKLEME, duz):
        return False
    return bool(_SET_IZI.search(duz) or re.search(SENARYO_ON_IKI, duz))


def istek_ayikla(metin):
    """(planlayıcıya gidecek metin, istenen tema ya da None); set ve adet sözleri çıkarılır."""
    duz = sade(metin)
    tema = next((ad for ad, iz in _TEMA_IZLERI if re.search(iz, duz)), None)
    kalan = _ICIN.sub(" ", _SET_SOZU.sub(" ", metin))
    kalan = " ".join(kalan.split()).strip(" ,.:")
    if not kisi.yaslar(kalan) and not sartlar.INSAN.search(sade(kalan)):
        kalan = f"{kalan}{SENARYO_KISI_EKI}".lstrip(", ")
    return kalan, tema


def _is_bilgisi(meslek):
    duz = sade(meslek or "")
    return next(alanlar for iz, *alanlar in _ISLER if re.search(iz, duz))


def _uygun(ad, sehir):
    etiket = _SAHNELER[ad][6].split()
    return ("kiyi" not in etiket or sehir in _KIYI) and ("vapur" not in etiket or sehir in _VAPUR)


def _yuruyor(ad):
    return bool(_YURUR.search(_SAHNELER[ad][4]))


def _sec_sahneler(tema, sehir, rastgele):
    """Art arda yer ve duruş tekrarlamaz; bir sahne iki kez kullanılmaz."""
    secilen = []
    for adaylar in _AKISLAR[tema]:
        uygun = [a for a in adaylar.split() if _uygun(a, sehir)]
        rastgele.shuffle(uygun)

        def ceza(ad):
            yer, _, _, poz, *_ = _SAHNELER[ad]
            onceki = [_SAHNELER[a] for a in secilen[-2:]]
            return (
                bool(onceki) and yer == onceki[-1][0],
                _yuruyor(ad) and any(map(_yuruyor, secilen)),
                bool(onceki) and poz == onceki[-1][3],
                ad in secilen,
                any(poz == o[3] for o in onceki),
                sum(_SAHNELER[a][3] == poz for a in secilen),
            )

        secilen.append(min(uygun, key=ceza))
    return secilen


def _isik(hava, saat, sahne):
    """İçeride gündüz ışığını ışık modülü seçer; dışarıda gün boyu aynı hava."""
    if saat == "aksam":
        return SENARYO_AKSAM_ISIGI
    return "" if isik_durumu.icerisi(sahne) else _HAVALAR[hava][saat]


def _yalin(ingilizce):
    """Kalabalığı çocuk çağrıştıran yerin yerine sakin, yalnız yetişkinli karşılığı yazılır."""
    yer = re.sub(SENARYO_BASTAKI_EDAT, "", ingilizce)
    return SAKIN_YOL if _COCUKLU_YER.search(yer) else yer


def _sozler(istenenler, tur):
    return list(dict.fromkeys(o["ingilizce"] for o in istenenler if o["tur"] == tur))


def _hedefli_bakis(hareket, arkadasli, sira, rastgele, telefon_var):
    if arkadasli:
        return rastgele.choice(_ARKADASA)
    nesne = _ELDEKI.search(hareket)
    if nesne and sira % 2:
        return SENARYO_ELDEKINE_BAKIS.format(nesne=nesne[1])
    if not nesne and "hand" not in hareket and not telefon_var:
        return SENARYO_TELEFONA_BAKIS
    return rastgele.choice(_SESLENILMIS)


def _canlandir(kareler, eylemler, rastgele):
    """İlk kare dışında: her kareye ayrı ifade, hedefsiz ve tekrarlanan mercek bakışına görünen bir hedef."""
    ifadeler = rastgele.sample(_CANLI_IFADELER, len(_CANLI_IFADELER))
    mercek = 0
    for sira, (kare, ifade) in enumerate(zip(kareler[1:], ifadeler), 1):
        kare["ifade"] = ifade
        hareket = kare["hareket"]
        # arkadan görünen karede bakış görünmez
        if hareket in eylemler or KISI_SELFIE_IZI in kare["kadraj"] or SENARYO_ARKA_IZI in hareket:
            continue
        arkadasli = bool(eslik.coz(kare["eslik"])[1])
        parcalar = [p for p in hareket.split(", ") if not _BOS_BAKIS.search(p) and (arkadasli or "friend" not in p or not p.startswith(("eyes", "head")))]
        bos = len(parcalar) < len(hareket.split(", "))
        kalan = ", ".join(parcalar) or SENARYO_RAHAT_DURUS
        fazla = False
        if not bos and _MERCEK.search(hareket):
            mercek += 1
            fazla = mercek > MERCEGE_EN_COK
        if fazla:
            kalan = _MERCEK.sub("", kalan).strip(" ,")
        if bos or fazla:
            kare["hareket"] = kare["eylem"] = f"{kalan}, {_hedefli_bakis(kalan, arkadasli, sira, rastgele, any(SENARYO_TELEFON_IZI in k["hareket"] for k in kareler if KISI_SELFIE_IZI not in k["kadraj"]))}"


def kur(plan, tohum, tema=None, istenenler=None, metin=""):
    """12 karelik set. plan: cinsiyet, sehir, meslek. Aynı girdiler aynı seti verir."""
    rastgele = random.Random(f"set|{tohum}")
    istenenler = plan.get("istenenler") or [] if istenenler is None else istenenler
    tema = tema or rastgele.choice(SENARYO_RASTGELE_TEMALAR)
    sehir = sade(plan.get("sehir") or "").strip()
    cinsiyet = "erkek" if sade(plan.get("cinsiyet") or "") in ("erkek", "male", "man") else "kadin"
    hava = rastgele.choice(SENARYO_HAVA_PAYI)
    is_adi, is_masa, is_saha, is_esya = _is_bilgisi(plan.get("meslek"))
    giysiler = {ad: rastgele.choice(havuz) for ad, havuz in _KIYAFET[cinsiyet].items()}
    gunluk = SENARYO_TEMA_GIYSISI[tema]
    yerler = [(_yalin(o["ingilizce"]), o["soz"]) for o in istenenler if o["tur"] == "mekan"]
    istenen_giysi = ", ".join(_sozler(istenenler, "kiyafet"))
    eylemler = [e for e in map(eslik.yanindasiz, _sozler(istenenler, "eylem")) if e]
    istenen_isik = ", ".join(_sozler(istenenler, "isik"))
    istenen_kadraj = ", ".join(_sozler(istenenler, "kadraj"))
    ifade_istegi = ", ".join(_sozler(istenenler, "ifade"))
    sart = ", ".join(_sozler(istenenler, "ozellik") + _sozler(istenenler, "esya"))
    yanindaki = eslik.istek(metin) if metin else None

    kareler = []
    evde = tema in ("hafta_sonu", "tatil")
    kullanilan = set()
    for sira, ad in enumerate(_sec_sahneler(tema, sehir, rastgele)):
        yer, baslik, sahne, poz, eylem, ifade, etiket = _SAHNELER[ad]
        etiket = etiket.split()
        kadraj = KADRAJ_SIRASI[sira]
        saat = "aksam" if tema == "aksam" else SAATLER[sira]
        doldur = {"is_masa": is_masa, "is_saha": is_saha, "is_esya": is_esya}
        sahne, eylem = sahne.format(**doldur), eylem.format(**doldur)
        baslik = baslik.format(is_adi=is_adi[0].upper() + is_adi[1:])
        arkadas = "ark" in etiket or "isark" in etiket

        # tek yer gün içine serpilir, birkaç yer sırayla dolaşılır
        if yerler and (len(yerler) > 1 or sira % 2 == 0):
            sahne, soz = yerler[(sira if len(yerler) > 1 else sira // 2) % len(yerler)]
            yer, baslik = f"istenen:{sahne}", soz
            if kadraj != "selfie":
                onceki = [k["poz"] for k in kareler[-1:]]
                poz, eylem = rastgele.choice([p for p in _YERDE[kadraj] if p[0] not in onceki])
            else:
                poz, eylem = "selfie", SENARYO_SELFIE_EYLEMI
        if eylemler and sira % SENARYO_EYLEM_ARALIGI == 1:
            eylem = eylemler[sira // SENARYO_EYLEM_ARALIGI % len(eylemler)]

        # ev giysisi yalnız günün başında, evden çıkana kadar
        evde = evde and "ev" in etiket and not yer.startswith("istenen:")
        kiyafet = istenen_giysi or giysiler["ev" if evde else gunluk]

        tur = "is" if "isark" in etiket else "arkadas"
        kac = 1 if arkadas and sira else 0
        if yanindaki:
            tur, kac = yanindaki[0], yanindaki[1] if kac else 0
        eslik_alani = f"{tur}:{kac}" if kac else ""

        # ilk kare yüz örneği olur: elde tutulan şey ve eller sonraki karelere kopyalanıyor
        if sira == 0:
            poz, eylem = "ayakta", KIMLIK_EYLEMI

        isik = istenen_isik or _isik(hava, saat, sahne)
        if sira == 0 and istenen_kadraj:
            kadraj_metni = KADRAJLAR["yakin"]
        else:
            kadraj_metni = istenen_kadraj or KADRAJLAR[kadraj]
        cekim = ""
        adaylar = [a for a in _cekim_adaylari(poz, kadraj, sahne) if a not in kullanilan]
        if adaylar and sira and not (istenen_kadraj or eylemler or kac):
            kullanilan.add(ad_cekim := rastgele.choice(adaylar))
            secilen_cekim, yeni_eylem, yeni_ifade = _CEKIMLER[ad_cekim]
            cekim = secilen_cekim.format(kim="man" if cinsiyet == "erkek" else "woman")
            eylem = yeni_eylem or eylem
            ifade = yeni_ifade or ifade
        kareler.append({
            "cekim": cekim,
            "baslik": baslik, "sahne": sahne, "kiyafet": kiyafet, "hareket": eylem, "eylem": eylem,
            "sart": sart, "ifade": ifade_istegi or ifade, "kadraj": kadraj_metni, "isik": isik,
            "eslik": eslik_alani, "poz": poz,
        })  # fmt: skip
    if not ifade_istegi:
        _canlandir(kareler, eylemler, rastgele)
    return kareler

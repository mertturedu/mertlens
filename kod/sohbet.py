"""ciz start: ayarlar, komutlar, öneriler ve ekrana yazılanlar."""

import difflib
import json
import os
import sys

import arayuz
import dil
import fotograf
import goster
import ilerleme
import platform_
import satir
from dil import t
from kurallar import (
    VARSAYILAN_AYARLAR,
)

try:
    import readline
except ImportError:
    readline = None

# ad: (varsayılan, ne işe yarar)
AYARLAR = {
    "dil": (VARSAYILAN_AYARLAR["dil"], "Menülerin ve mesajların dili"),
    "mekan": (VARSAYILAN_AYARLAR["mekan"], "Fotoğraf nerede çekilsin"),
    "kisi": (VARSAYILAN_AYARLAR["kisi"], "Karede toplam kaç kişi olsun"),
    "mesafe": (VARSAYILAN_AYARLAR["mesafe"], "Kişi ne kadar yakından çekilsin"),
    "adet": (VARSAYILAN_AYARLAR["adet"], "Yeni istekte kaç fotoğraf çizilsin (1-8)"),
    "oran": (VARSAYILAN_AYARLAR["oran"], "Fotoğrafın biçimi"),
    "kalite": (VARSAYILAN_AYARLAR["kalite"], "Boyut ve hız"),
    "stil": (VARSAYILAN_AYARLAR["stil"], "Fotoğrafın havası"),
    "sahne": (VARSAYILAN_AYARLAR["sahne"], "Aynı yüz sonraki karelere nasıl taşınsın"),
    "dogal": (VARSAYILAN_AYARLAR["dogal"], "Telefonla çekilmiş gibi işle"),
    "yuz": (VARSAYILAN_AYARLAR["yuz"], "Yeni kişi için ayrı yüz portresi çiz"),
    "soru": (VARSAYILAN_AYARLAR["soru"], "Yazdığında eksik olanı çizmeden önce sor"),
    "onay": (VARSAYILAN_AYARLAR["onay"], "Çizmeden önce planı gösterip onay iste"),
    "ac": (VARSAYILAN_AYARLAR["ac"], "Bitince ne açılsın"),
    "onizleme": (VARSAYILAN_AYARLAR["onizleme"], "Fotoğrafı uçbirimin içinde de göster"),
    "tablo": (VARSAYILAN_AYARLAR["tablo"], "Bütün kareleri tek görselde topla"),
    "bilgi": (VARSAYILAN_AYARLAR["bilgi"], "Kişi kartı, plan ve sonuç listesini yaz"),
}
_ACIK_KAPALI = lambda acik, kapali: {"acik": acik, "kapali": kapali}  # noqa: E731
DEGERLER = {
    "dil": {"turkce": "Türkçe arayüz", "ingilizce": "English interface"},
    "kisi": {"oto": "uygulama seçer", "1": "yalnız bir kişi", "2": "iki kişi", "3": "üç kişi", "4": "dört kişi"},
    "mesafe": {"oto": "uygulama seçer", "yakin": "yüz ve omuzlar", "bel": "belden yukarı", "boydan": "baştan ayağa", "uzak": "geniş açı, kişi küçük"},
    "adet": {str(n): "" for n in range(1, 9)},
    "oran": {"kare": "1:1", "dikey": "telefon gibi dik", "yatay": "geniş"},
    "kalite": {"normal": "1024 px, önerilen", "hizli": "768 px, en hızlısı", "yuksek": "daha gerçek, kare başı birkaç dakika"},
    "stil": {"amator": "yakalanmış an, doğal", "sade": "düz, duran poz"},
    "sahne": {"yeni": "daha gerçek sahne", "klasik": "yüz daha sabit, sahne daha yapay"},
    "dogal": _ACIK_KAPALI("telefon fotoğrafı gibi", "modelden çıktığı gibi"),
    "yuz": _ACIK_KAPALI("yüz sonraki karelerde daha iyi korunur, birkaç kat yavaş", "tek çizim, en hızlısı"),
    "soru": {"acik": "yalnız eksik olanı sorar", "detayli": "saat, yaş ve yanındakini de sorar", "kapali": "hiç sormaz, hepsini kendi seçer"},
    "onay": _ACIK_KAPALI("\"Çizeyim mi?\" diye sorar", "hemen çizer"),
    "ac": {"foto": "yalnız yeni fotoğraf", "klasor": "kişinin klasörü", "kapali": "hiçbir şey açılmaz"},
    "onizleme": _ACIK_KAPALI("uçbirimde gösterir", "göstermez"),
    "tablo": _ACIK_KAPALI("tablo.jpg de yazılır", "yalnız fotoğraf"),
    "bilgi": _ACIK_KAPALI("ayrıntıları yazar", "yalnız fotoğraf"),
}
SECENEKLER = {ad: tuple(d) for ad, d in DEGERLER.items() if ad != "adet"}
AYAR_EN = {
    "dil": "language", "mekan": "place", "kisi": "people", "mesafe": "distance", "adet": "count", "oran": "ratio",
    "kalite": "quality", "stil": "style", "sahne": "method", "dogal": "phone", "yuz": "face", "soru": "questions",
    "onay": "approve", "ac": "open", "onizleme": "preview", "tablo": "sheet", "bilgi": "info",
}
KOMUTLAR = {
    "yardim": "ne yazabileceğini gösterir",
    "ayarlar": "bütün ayarlar, açıklamalarıyla",
    "ayar": "tek ayarı değiştir",
    "set": "tek kişinin 12 fotoğraflık seti",
    "dil": "arayüz dili: Türkçe ya da İngilizce",
    "mekan": "fotoğraf nerede çekilsin",
    "kisi": "karede kaç kişi olsun",
    "mesafe": "ne kadar yakından çekilsin",
    "soru": "eksik bilgi sorularını ayarla",
    "bilgi": "kişi kartı ve planı aç ya da kapat",
    "liste": "kayıtlı kişiler",
    "goster": "çizilen fotoğrafları göster",
    "ciktilar": "bütün çıktılar",
    "ac": "klasörü aç",
    "temizle": "ekranı temizle",
    "cik": "çık",
}
KOMUT_EN = {
    "yardim": "help", "ayarlar": "settings", "ayar": "setting", "set": "set", "dil": "language", "mekan": "place",
    "kisi": "people", "mesafe": "distance", "soru": "questions", "bilgi": "info", "liste": "list", "goster": "show",
    "ciktilar": "outputs", "ac": "open", "temizle": "clear", "cik": "quit",
}
_ESKI_KOMUT = {"sade": "bilgi"}
ORNEKLER = (
    "bir kız parkta kitap okuyor",
    "kitap okuyor  (eksikleri sorar)",
    "30 yaşında gözlüklü bir mimar, İzmir, 4 fotoğraf",
    "Deniz'e sahilde bir fotoğraf daha ekle",
    "3 numarayı yeniden yap, bu sefer gülsün",
    "(stüdyo karesini sürükle) düzenle: tişörtü kırmızı olsun",
    "kahve ve simit fotoğrafı, 2 tane",
    "sadece resim: uzaktan, parkta yürüyen bir adam",
    "son resimdeki kişiyi sahilde çiz",
)
SADE = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")


def _sade(metin):
    return metin.strip().translate(SADE).lower()


def komut_adi(ad):
    return KOMUT_EN[ad] if dil.ingilizce_mi() else ad


def ayar_adi(ad):
    return AYAR_EN[ad] if dil.ingilizce_mi() else ad


def _komut_coz(ad):
    ad = _sade(ad)
    return next((k for k, en in KOMUT_EN.items() if ad in (k, en)), _ESKI_KOMUT.get(ad, ad))


def _ayar_coz(ad):
    ad = _sade(ad)
    return next((k for k, en in AYAR_EN.items() if ad in (k, en)), ad)


def aciklama(ad, deger=None):
    """Ayarın ya da bir değerinin ekranda görünen açıklaması."""
    return t(AYARLAR[ad][1]) if deger is None else t(DEGERLER.get(ad, {}).get(str(deger), ""))


def ayarlari_oku(yol):
    ayarlar = {ad: deger for ad, (deger, _) in AYARLAR.items()}
    try:
        kayitli = json.loads(yol.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ayarlar
    for ad, deger in kayitli.items() if isinstance(kayitli, dict) else ():
        if ad in ayarlar and gecerli(ad, str(deger)) is not None:
            ayarlar[ad] = gecerli(ad, str(deger))
    return ayarlar


def gecerli(ad, deger):
    if ad == "mekan":
        deger = " ".join(deger.split())[:60]
        return ("oto" if _sade(deger) in ("oto", "auto") else deger) or None
    deger = _sade(deger)
    if ad == "adet":
        return int(deger) if deger.isdigit() and 1 <= int(deger) <= 8 else None
    secenekler = SECENEKLER.get(ad, ())
    if deger not in secenekler:
        deger = next((d for d in secenekler if dil.DEGER_EN.get(d) == deger), None)
    return deger


def uygula(ayarlar, secenek, ciz):
    secenek.adet = ayarlar["adet"]
    secenek.onay = ayarlar["onay"] == "acik"
    secenek.ac = ayarlar["ac"] != "kapali"
    secenek.klasor_ac = ayarlar["ac"] == "klasor"
    secenek.ham = ayarlar["dogal"] == "kapali"
    secenek.onizleme = ayarlar["onizleme"] == "acik"
    secenek.tablo = ayarlar["tablo"] == "acik"
    secenek.bilgi = ayarlar["bilgi"] == "acik"
    secenek.yuz_sabit = ayarlar["yuz"] == "acik"
    secenek.sor = ayarlar["soru"] != "kapali" and sys.stdin.isatty()
    secenek.detayli = ayarlar["soru"] == "detayli"
    secenek.secimler = {a: ayarlar[a] for a in ("mekan", "kisi", "mesafe")}
    ciz.BOYUT = ciz.HIZLI_BOYUT if ayarlar["kalite"] == "hizli" else ciz.TAM_BOYUT
    os.environ["STUDYO_DIL"] = ayarlar["dil"]
    os.environ["STUDYO_KALITE"] = ayarlar["kalite"]
    os.environ["STUDYO_ORAN"] = ayarlar["oran"]
    os.environ["STUDYO_STIL"] = ayarlar["stil"]
    os.environ["STUDYO_SAHNE"] = ayarlar["sahne"]


def yardim_goster():
    ilerleme.kutu(t("Ne yazabilirsin"), [*ORNEKLER, "", t("İstekleri Türkçe, düz cümleyle yaz. Ctrl-C süren işi durdurur.")])
    ilerleme.kutu(t("Komutlar"), [f"/{komut_adi(ad):<10} {t(yazi)}" for ad, yazi in KOMUTLAR.items()])


def ayarlari_goster(ayarlar):
    ilerleme.kutu(
        t("Ayarlar"),
        [f"{ayar_adi(ad):<10} {arayuz.etiket(ayarlar[ad]):<10} {aciklama(ad)}" for ad in AYARLAR],
        "pembe",
    )


def soru_mu(metin):
    sade = _sade(metin)
    return sade.endswith("?") or sade.startswith(("nasil", "ne yazabil", "ne yapabil", "neler"))


class Sohbet:
    def __init__(self, ciz, secenek):
        self.ciz = ciz
        self.secenek = secenek
        self.dosya = ciz.ortak.KOK / "ayarlar.json"
        self.ayarlar = ayarlari_oku(self.dosya)
        if getattr(secenek, "secili", None):
            self.ayarlar.update(secenek.secili)
        uygula(self.ayarlar, secenek, ciz)
        self.gecmis = []

    def karsila(self):
        arayuz.acilis(("bir kız parkta kitap okuyor", "kitap okuyor", "son resimde gömleği mavi olsun"))

    def istem(self):
        print("\n" + arayuz.durum_satiri(self.ayarlar))
        if not arayuz.etkilesimli():
            return input("› ").strip()
        metin = satir.oku(self.oneriler, self.gecmis).strip()
        if metin and metin != (self.gecmis[-1] if self.gecmis else ""):
            self.gecmis = [*self.gecmis, metin][-200:]
        return metin

    def oneriler(self, metin):
        """Yazılan "/" satırına uyan komut, ayar ya da değerler."""
        parcalar = metin[1:].split(" ")
        aranan = _sade(parcalar[-1])
        if len(parcalar) == 1:
            return [
                satir.Oneri(f"/{komut_adi(ad)}", f"/{komut_adi(ad)}", t(yazi), ad == "set")
                for ad, yazi in KOMUTLAR.items()
                if ad.startswith(aranan) or KOMUT_EN[ad].startswith(aranan)
            ]
        komut = _komut_coz(parcalar[0])
        bas = "/" + " ".join(parcalar[:-1]) + " "
        if komut == "ayar" and len(parcalar) == 2:
            return [
                satir.Oneri(bas + ayar_adi(ad), ayar_adi(ad), f"{aciklama(ad)}  [{arayuz.etiket(self.ayarlar[ad])}]", True)
                for ad in AYARLAR
                if ad.startswith(aranan) or AYAR_EN[ad].startswith(aranan)
            ]
        if komut == "ayar" and len(parcalar) == 3:
            return self._deger_onerileri(bas, _ayar_coz(parcalar[1]), aranan)
        if komut in ("mekan", "kisi", "mesafe", "soru", "dil") and len(parcalar) == 2:
            return self._deger_onerileri(bas, komut, aranan)
        if komut in ("goster", "ac") and len(parcalar) == 2:
            return [
                satir.Oneri(bas + k["kod"], k["kod"], f"{k['isim']}, {k['yas']}, {k.get('sehir', '')}")
                for k in reversed(self.ciz.kisileri_oku())
                if k["kod"].startswith(aranan)
            ]
        return []

    def _deger_onerileri(self, bas, ad, aranan):
        if ad == "mekan":
            degerler = {"oto": "uygulama seçer", "kafede": "", "parkta": "", "evde": "", "sahilde": ""}
        else:
            degerler = DEGERLER.get(ad, {})
        sonuc = []
        for deger, yazi in degerler.items():
            gorunen = deger if ad in ("mekan", "adet") else _sade(arayuz.etiket(deger))
            if gorunen.startswith(aranan) or deger.startswith(aranan):
                simdiki = "  ✓" if str(self.ayarlar[ad]) == deger else ""
                sonuc.append(satir.Oneri(bas + gorunen, arayuz.etiket(deger), t(yazi) + simdiki))
        return sonuc

    def cevir(self, metin):
        """İngilizce komut adını programın bildiği ada çevirir."""
        if not metin.startswith("/") or fotograf.var_mi(metin):
            return metin
        ad, bosluk, gerisi = metin[1:].partition(" ")
        return f"/{_komut_coz(ad)}{bosluk}{gerisi}"

    def komut(self, metin):
        """Sohbete özgü bir komutsa işler ve True döner."""
        if fotograf.var_mi(metin):
            return False
        if not metin.startswith("/"):
            if _sade(metin) in ("yardim", "help", "merhaba", "selam", "hello") or soru_mu(metin):
                yardim_goster()
                return True
            return False
        ad, *gerisi = metin[1:].split() or [""]
        ad = _komut_coz(ad)
        if not ad:
            yardim_goster()
        elif ad == "yardim":
            yardim_goster()
        elif (ad == "ayarlar" or (ad == "ayar" and len(gerisi) < 2)) and arayuz.etkilesimli():
            for ayar, deger in arayuz.ayar_paneli(self.ayarlar, SECENEKLER | {"adet": tuple(DEGERLER["adet"])}, aciklama):
                self._ayarla(ayar, str(deger))
        elif ad == "ayarlar" or (ad == "ayar" and len(gerisi) < 2):
            ayarlari_goster(self.ayarlar)
            print(t("  Değiştirmek için: /ayar <ad> <değer>   örn. /ayar kalite hizli"))
        elif ad == "ayar":
            self._ayarla(_ayar_coz(gerisi[0]), " ".join(gerisi[1:]))
        elif ad == "bilgi":
            self._ayarla("bilgi", gerisi[0] if gerisi else "acik" if self.ayarlar["bilgi"] == "kapali" else "kapali")
        elif ad == "dil":
            self._ayarla("dil", gerisi[0] if gerisi else "turkce" if self.ayarlar["dil"] == "ingilizce" else "ingilizce")
        elif ad == "soru":
            self._ayarla("soru", gerisi[0] if gerisi else "acik" if self.ayarlar["soru"] == "kapali" else "kapali")
        elif ad in ("mekan", "kisi", "mesafe") and gerisi:
            self._ayarla(ad, " ".join(gerisi))
        elif ad in ("mekan", "kisi", "mesafe") and arayuz.etkilesimli():
            secenekler = ["kafede", "parkta", "evde", "sahilde"] if ad == "mekan" else [d for d in SECENEKLER[ad] if d != "oto"]
            cevap = arayuz.sorular_sor([(ad, aciklama(ad), secenekler)])
            self._ayarla(ad, cevap.get(ad, "oto"))
        elif ad in ("mekan", "kisi", "mesafe"):
            print(f"  {ayar_adi(ad)} = {arayuz.etiket(self.ayarlar[ad])}. {aciklama(ad)}")
        elif ad == "temizle":
            print("\033[2J\033[H", end="")
        elif ad == "goster":
            self._goster(gerisi[0] if gerisi else "")
        elif ad == "ciktilar":
            self._ciktilar()
        elif ad == "cik":
            raise EOFError
        elif ad in ("liste", "ac", "set"):
            return False
        else:
            yakin = difflib.get_close_matches(ad, [komut_adi(k) for k in KOMUTLAR], 1)
            print(t("  Böyle bir komut yok.") + (t(" Şunu mu dedin: /{ad}", ad=yakin[0]) if yakin else t(" /yardim yaz.")))
        return True

    def _goster(self, aranan):
        aranan = _sade(aranan)
        for ad, yol in goster.tablolar(self.ciz.ortak.CIKTI):
            if aranan in _sade(ad):
                print(f"  {ad}: {yol.parent}")
                goster.resmi_goster(yol)
                return
        print(t("  Gösterilecek çıktı yok.") if not aranan else t("  '{ad}' bulunamadı. /ciktilar yaz.", ad=aranan))

    def _ciktilar(self):
        satirlar = [
            f"{ad:<24} {len(list(yol.parent.glob('[0-9]*-t*.*[gG]'))):>2} {t('fotoğraf')}"
            for ad, yol in goster.tablolar(self.ciz.ortak.CIKTI)
        ]
        ilerleme.kutu(t("Çıktılar (yeniden eskiye)"), satirlar or [t("Henüz çıktı yok.")], "yesil")

    def _ayarla(self, ad, deger):
        if ad not in AYARLAR:
            print(t("  Böyle bir ayar yok. Olanlar: {adlar}", adlar=", ".join(ayar_adi(a) for a in AYARLAR)))
            return
        yeni = gecerli(ad, deger)
        if yeni is None:
            olanlar = ", ".join(arayuz.etiket(d) for d in DEGERLER.get(ad, {}))
            print(t("  '{deger}' olmaz. Olanlar: {olanlar}", deger=deger, olanlar=olanlar))
            return
        self.ayarlar[ad] = yeni
        uygula(self.ayarlar, self.secenek, self.ciz)
        self.dosya.write_text(json.dumps(self.ayarlar, ensure_ascii=False, indent=2), encoding="utf-8")
        print(ilerleme.boya(f"  ✓ {ayar_adi(ad)} = {arayuz.etiket(yeni)}  · {aciklama(ad, yeni)}".rstrip(" ·"), "yesil"))

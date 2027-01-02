import atexit
import difflib
import json
import os
import sys

import arayuz
import fotograf
import goster
import ilerleme
import platform_

try:
    import readline
except ImportError:
    readline = None

AYARLAR = {
    "adet": (4, "Yeni istekte kaç fotoğraf (1-8)"),
    "kalite": ("normal", "normal, hizli (768 px) ya da yuksek (daha gerçek, yavaş)"),
    "stil": ("amator", "amator (yakalanmış an) ya da sade (düz poz)"),
    "sahne": ("yeni", "yeni (daha gerçek) ya da klasik (yüz daha sabit)"),
    "oran": ("kare", "kare, dikey (telefon gibi) ya da yatay"),
    "onay": ("acik", "Çizmeden önce planı gösterip sor"),
    "ac": ("acik", "Bitince klasörü Finder'da aç" if platform_.MAC else "Bitince klasörü aç"),
    "dogal": ("acik", "Telefon fotoğrafı işlemi"),
    "onizleme": ("acik", "Bitince fotoğraf tablosunu göster"),
    "bilgi": ("acik", "Kişi kartı, plan ve onay; kapali = yalnız resim"),
    "soru": ("acik", "Eksik bilgiyi çizmeden önce sor; kapali = hepsi oto"),
    "mekan": ("oto", "Nerede çekilsin: oto ya da yazı (/mekan deniz kenarı)"),
    "kisi": ("oto", "Karede kaç kişi: oto, 1, 2, 3, 4"),
    "mesafe": ("oto", "Ne kadar yakın: oto, yakin, bel, boydan, uzak"),
}
SECENEKLER = {"kisi": ("oto", "1", "2", "3", "4"), "mesafe": ("oto", "yakin", "bel", "boydan", "uzak"), "kalite": ("normal", "hizli", "yuksek"), "stil": ("amator", "sade"), "oran": ("kare", "dikey", "yatay"), "sahne": ("yeni", "klasik"), **{a: ("acik", "kapali") for a in ("onay", "ac", "dogal", "onizleme", "bilgi", "soru")}}
KOMUTLAR = {
    "yardim": "bu liste",
    "ayarlar": "ayarları göster",
    "ayar": "ayarı değiştir: /ayar adet 3",
    "set": "tek kişinin 12 fotoğraflık seti: /set 34 yaşında bir mimar",
    "sade": "yalnız resim kipi aç/kapat",
    "soru": "eksik bilgi sorularını aç/kapat",
    "mekan": "nerede çekilsin: /mekan çay bahçesi · /mekan oto",
    "kisi": "kaç kişi olsun: /kisi 2 · /kisi oto",
    "mesafe": "yakınlık: /mesafe uzak · /mesafe oto",
    "liste": "kayıtlı kişiler",
    "goster": "fotoğrafları göster: /goster ya da /goster <kod>",
    "ciktilar": "bütün çıktılar",
    "ac": "klasörü aç: /ac ya da /ac <kod>",
    "temizle": "ekranı temizle",
    "cik": "çık",
}
ORNEKLER = (
    "30 yaşında gözlüklü bir mimar, İzmir, 4 fotoğraf",
    "Bursa'da yaşayan kıvırcık saçlı bir veteriner: kafede, parkta, evde",
    "Deniz'e sahilde bir fotoğraf daha ekle",
    "3 numarayı yeniden yap, bu sefer gülsün",
    "(stüdyo karesini sürükle) bu kişinin parkta bir karesi",
    "(stüdyo karesini sürükle) düzenle: tişörtü kırmızı olsun",
    "kahve ve simit fotoğrafı, 2 tane",
    "sadece resim: uzaktan, parkta yürüyen bir adam",
    "son resimde gömleği mavi olsun",
    "son resimdeki kişiyi sahilde çiz",
)
SADE = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")


def _sade(metin):
    return metin.strip().translate(SADE).lower()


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
        return ("oto" if _sade(deger) == "oto" else deger) or None
    deger = _sade(deger)
    if ad == "adet":
        return int(deger) if deger.isdigit() and 1 <= int(deger) <= 8 else None
    return deger if deger in SECENEKLER.get(ad, ()) else None


def uygula(ayarlar, secenek, ciz):
    secenek.adet = ayarlar["adet"]
    secenek.onay = ayarlar["onay"] == "acik"
    secenek.ac = ayarlar["ac"] == "acik"
    secenek.ham = ayarlar["dogal"] == "kapali"
    secenek.onizleme = ayarlar["onizleme"] == "acik"
    secenek.sade = ayarlar["bilgi"] == "kapali"
    secenek.sor = ayarlar["soru"] == "acik" and sys.stdin.isatty()
    secenek.secimler = {a: ayarlar[a] for a in ("mekan", "kisi", "mesafe")}
    ciz.BOYUT = ciz.HIZLI_BOYUT if ayarlar["kalite"] == "hizli" else ciz.TAM_BOYUT
    os.environ["STUDYO_KALITE"] = ayarlar["kalite"]
    os.environ["STUDYO_ORAN"] = ayarlar["oran"]
    os.environ["STUDYO_STIL"] = ayarlar["stil"]
    os.environ["STUDYO_SAHNE"] = ayarlar["sahne"]


def durum(ayarlar):
    return (
        f"{ayarlar['adet']} fotoğraf · yer {ayarlar['mekan']} · kişi {ayarlar['kisi']} · mesafe {ayarlar['mesafe']}"
        " · /yardim"
    )


def yardim_goster():
    ilerleme.kutu("Ne yazabilirsin", [*ORNEKLER, "", "Türkçe, düz cümle yeter. Ctrl-C süren işi durdurur."])
    ilerleme.kutu("Komutlar", [f"/{ad:<9} {aciklama}" for ad, aciklama in KOMUTLAR.items()])


def ayarlari_goster(ayarlar):
    ilerleme.kutu(
        "Ayarlar", [f"{ad:<8} {ayarlar[ad]!s:<8} {aciklama}" for ad, (_, aciklama) in AYARLAR.items()], "pembe"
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

    def karsila(self):
        arayuz.acilis(("parkta kitap okuyan bir kadın", "sadece resim: uzaktan yürüyen bir adam", "son resimde gömleği mavi olsun"))
        if readline and sys.stdin.isatty():
            self._gecmis()

    def _gecmis(self):
        yol = self.ciz.ortak.KOK / ".gecmis"
        try:
            readline.read_history_file(yol)
        except OSError:
            pass
        atexit.register(lambda: readline.write_history_file(yol))
        adaylar = [f"/{ad}" for ad in KOMUTLAR] + [f"/ayar {ad}" for ad in AYARLAR]
        readline.set_completer(lambda metin, sira: ([a for a in adaylar if a.startswith(metin)] + [None])[sira])
        readline.set_completer_delims("")
        libedit = "libedit" in (readline.__doc__ or "")
        readline.parse_and_bind("bind ^I rl_complete" if libedit else "tab: complete")

    def istem(self):
        print("\n" + arayuz.durum_satiri(self.ayarlar))
        return input("› ").strip()

    def komut(self, metin):
        """Sohbete özgü bir komutsa işler ve True döner."""
        if fotograf.var_mi(metin):
            return False
        if not metin.startswith("/"):
            if _sade(metin) in ("yardim", "help") or soru_mu(metin):
                yardim_goster()
                return True
            return False
        ad, *gerisi = metin[1:].split() or [""]
        ad = _sade(ad)
        if not ad and arayuz.etkilesimli():
            ad = arayuz.menu("Komut seç", [(a, f"/{a:<9} {aciklama}") for a, aciklama in KOMUTLAR.items()], ozet=False)
            if ad is None:
                return True
            if ad == "cik":
                raise EOFError
            if ad == "set":
                print("  Örnek: /set 34 yaşında bir mimar, İzmir, hafta sonu")
                return True
            if ad in ("liste", "ac"):
                return self.komut_disari(ad)
        if ad == "yardim":
            yardim_goster()
        elif (ad == "ayarlar" or (ad == "ayar" and len(gerisi) < 2)) and arayuz.etkilesimli():
            secmeli = SECENEKLER | {"adet": tuple(str(n) for n in range(1, 9))}
            degisen = arayuz.ayar_paneli(
                {a: str(d) for a, d in self.ayarlar.items()}, secmeli, {a: aciklama for a, (_, aciklama) in AYARLAR.items()}
            )
            for ayar, deger in degisen:
                self._ayarla(ayar, deger)
        elif ad == "ayarlar" or (ad == "ayar" and len(gerisi) < 2):
            ayarlari_goster(self.ayarlar)
            print("  Değiştirmek için: /ayar <ad> <değer>   örn. /ayar kalite hizli")
        elif ad == "ayar":
            self._ayarla(_sade(gerisi[0]), " ".join(gerisi[1:]))
        elif ad == "sade":
            self._ayarla("bilgi", "acik" if self.ayarlar["bilgi"] == "kapali" else "kapali")
        elif ad in ("mekan", "kisi", "mesafe") and not gerisi and arayuz.etkilesimli():
            cevap = arayuz.sorular_sor([(ad, AYARLAR[ad][1], [a for a in SECENEKLER[ad] if a != "oto"] if ad != "mekan" else ["kafede", "parkta", "evde", "sahilde"])])
            self._ayarla(ad, cevap.get(ad, "oto"))
        elif ad in ("mekan", "kisi", "mesafe"):
            if gerisi:
                self._ayarla(ad, " ".join(gerisi))
            else:
                print(f"  {ad} = {self.ayarlar[ad]}. {AYARLAR[ad][1]}")
        elif ad == "soru":
            self._ayarla("soru", "acik" if self.ayarlar["soru"] == "kapali" else "kapali")
        elif ad == "temizle":
            print("\033[2J\033[H", end="")
        elif ad == "goster":
            self._goster(gerisi[0] if gerisi else "")
        elif ad == "ciktilar":
            self._ciktilar()
        elif ad in ("liste", "ac", "set"):
            return False
        else:
            yakin = difflib.get_close_matches(ad, KOMUTLAR, 1)
            print(f"  Böyle bir komut yok." + (f" Şunu mu dedin: /{yakin[0]}" if yakin else " /yardim yaz."))
        return True

    def komut_disari(self, ad):
        self.ciz.komut(ad, self.secenek, getattr(self.secenek, "son_kod", None))
        return True

    def _goster(self, aranan):
        aranan = _sade(aranan)
        for ad, yol in goster.tablolar(self.ciz.ortak.CIKTI):
            if aranan in _sade(ad):
                print(f"  {ad}: {yol.parent}")
                goster.resmi_goster(yol)
                return
        print("  Gösterilecek çıktı yok." if not aranan else f"  '{aranan}' bulunamadı. /ciktilar yaz.")

    def _ciktilar(self):
        satirlar = [
            f"{ad:<24} {len(list(yol.parent.glob('[0-9]*-t*.*[gG]'))):>2} fotoğraf"
            for ad, yol in goster.tablolar(self.ciz.ortak.CIKTI)
        ]
        ilerleme.kutu("Çıktılar (yeniden eskiye)", satirlar or ["Henüz çıktı yok."], "yesil")

    def _ayarla(self, ad, deger):
        if ad not in AYARLAR:
            print(f"  Böyle bir ayar yok. Olanlar: {', '.join(AYARLAR)}")
            return
        yeni = gecerli(ad, deger)
        if yeni is None:
            print(f"  '{deger}' olmaz. {AYARLAR[ad][1] if ad in ('adet', 'kalite', 'stil', 'oran', 'sahne', 'kisi', 'mesafe') else 'acik ya da kapali'}.")
            return
        self.ayarlar[ad] = yeni
        uygula(self.ayarlar, self.secenek, self.ciz)
        self.dosya.write_text(json.dumps(self.ayarlar, ensure_ascii=False, indent=2), encoding="utf-8")
        print(ilerleme.boya(f"  ✓ {ad} = {yeni}", "yesil"))

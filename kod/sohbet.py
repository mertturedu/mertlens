import atexit
import difflib
import json
import os
import sys

import fotograf
import goster
import ilerleme

try:
    import readline
except ImportError:
    readline = None

AYARLAR = {
    "adet": (4, "Yeni istekte kaç fotoğraf (1-8)"),
    "kalite": ("normal", "normal (1024 px) ya da hizli (768 px)"),
    "stil": ("amator", "amator (yakalanmış an) ya da sade (düz poz)"),
    "sahne": ("yeni", "yeni (daha gerçek) ya da klasik (yüz daha sabit)"),
    "oran": ("kare", "kare, dikey (telefon gibi) ya da yatay"),
    "onay": ("acik", "Çizmeden önce planı gösterip sor"),
    "ac": ("acik", "Bitince klasörü Finder'da aç"),
    "dogal": ("acik", "Telefon fotoğrafı işlemi"),
    "onizleme": ("acik", "Bitince fotoğraf tablosunu göster"),
    "eklenti": ("acik", "Portrede gerçekçilik eklentisi (LoRA)"),
}
SECENEKLER = {"kalite": ("normal", "hizli"), "stil": ("amator", "sade"), "oran": ("kare", "dikey", "yatay"), "sahne": ("yeni", "klasik"), **{a: ("acik", "kapali") for a in ("onay", "ac", "dogal", "onizleme", "eklenti")}}
KOMUTLAR = {
    "yardim": "bu liste",
    "ayarlar": "ayarları göster",
    "ayar": "ayarı değiştir: /ayar adet 3",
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
    ciz.BOYUT = ciz.HIZLI_BOYUT if ayarlar["kalite"] == "hizli" else ciz.TAM_BOYUT
    os.environ["STUDYO_ORAN"] = ayarlar["oran"]
    os.environ["STUDYO_STIL"] = ayarlar["stil"]
    os.environ["STUDYO_SAHNE"] = ayarlar["sahne"]
    os.environ["STUDYO_LORA"] = "0" if ayarlar["eklenti"] == "kapali" else "1"


def durum(ayarlar):
    return (
        f"{ayarlar['adet']} fotoğraf · {ayarlar['kalite']} · {ayarlar['stil']} · onay {ayarlar['onay']}"
        f" · eklenti {ayarlar['eklenti']} · /yardim"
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
        ilerleme.kutu(
            "✳ RESİM STÜDYOSU",
            ["Yazdığını çizer. Bu Mac'te, ücretsiz.", "", "Dene:  " + ORNEKLER[0], "Yardım: /yardim   Çıkış: /cik"],
            "pembe",
        )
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
        print("\n" + ilerleme.boya("  " + durum(self.ayarlar), "soluk"))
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
        if ad == "yardim":
            yardim_goster()
        elif ad == "ayarlar" or (ad == "ayar" and len(gerisi) < 2):
            ayarlari_goster(self.ayarlar)
            print("  Değiştirmek için: /ayar <ad> <değer>   örn. /ayar kalite hizli")
        elif ad == "ayar":
            self._ayarla(_sade(gerisi[0]), gerisi[1])
        elif ad == "temizle":
            print("\033[2J\033[H", end="")
        elif ad == "goster":
            self._goster(gerisi[0] if gerisi else "")
        elif ad == "ciktilar":
            self._ciktilar()
        elif ad in ("liste", "ac"):
            return False
        else:
            yakin = difflib.get_close_matches(ad, KOMUTLAR, 1)
            print(f"  Böyle bir komut yok." + (f" Şunu mu dedin: /{yakin[0]}" if yakin else " /yardim yaz."))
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
            print(f"  '{deger}' olmaz. {AYARLAR[ad][1] if ad in ('adet', 'kalite', 'stil', 'oran', 'sahne') else 'acik ya da kapali'}.")
            return
        self.ayarlar[ad] = yeni
        uygula(self.ayarlar, self.secenek, self.ciz)
        self.dosya.write_text(json.dumps(self.ayarlar, ensure_ascii=False, indent=2), encoding="utf-8")
        print(ilerleme.boya(f"  ✓ {ad} = {yeni}", "yesil"))

# MertLens

Bir kişiyi Türkçe yaz, o kişinin sıradan telefonla çekilmiş gibi duran birkaç fotoğrafını al. Kendi Mac'inde çalışır. Yapan: **Mert Türedü**.

[Örnekler](https://mertturedu.github.io/mertlens/) · [Hugging Face'te modeller](https://huggingface.co/mertturedu/mertlens) · [English](README.md)

![Üç kurgusal kişinin üretilmiş dokuz fotoğrafı](docs/samples/grid.jpg)

*Yukarıdaki kişilerin hepsi kurgusal ve üretilmiştir. Her satır tek kişidir.*

## Gerekenler

| | |
|---|---|
| Bilgisayar | Apple Silicon Mac. 24 GB bellekli M5 Pro'da denendi (en yüksek kullanım yaklaşık 12 GB); daha azı denenmedi. |
| Araçlar | [Homebrew](https://brew.sh), ardından `brew install uv ollama` |
| İndirme | yaklaşık 29 GB: 20 GB görsel modeli, 8 GB yerel dil modeli, 1 GB Python paketi |
| Hesap | erişim koşullarını bir kez kabul etmek için ücretsiz Hugging Face hesabı |

## 12 fotoğraflık setler

`/set 36 yaşında erkek bir mimar, İzmir` tek bir kurmaca yetişkini bütün bir gün boyunca çizer: farklı mekânlar, mesafeler, selfie türleri ve duruşlar.

![Tek bir kurmaca kişinin üretilmiş on iki karesi](docs/samples/set.jpg)

*Kurmaca ve üretilmiştir. Bu çizimde bilinen kusurlar: iki karede asıl kişinin tutacağı şeyi yanındaki tutuyor, bir yakın çekim daha yaşlı görünüyor.*

Kodda Linux ve Windows yolları da var (`kur.ps1`, `gereksinim-*.txt`). Gerçek Linux ya da Windows donanımında hiç çalıştırılmadı; görsel modellerini yalnız Mac kurulumu indiriyor.

## Kurulum

Önce [model sayfasını](https://huggingface.co/mertturedu/mertlens) aç, giriş yap ve koşulları kabul et. Sonra:

```bash
git clone https://github.com/mertturedu/mertlens && cd mertlens
uv venv --python 3.13 .venv && uv pip install --python .venv/bin/python -r gereksinim.txt
.venv/bin/hf auth login
sh kur.sh
```

## Kullanım

```bash
./ciz start
```

```
30 yaşında gözlüklü bir mimar, İzmir, 4 fotoğraf     yeni kişi, aynı yüzle 4 fotoğraf
Deniz'e sahilde bir fotoğraf daha ekle               kayıtlı kişiye yeni kare
3 numarayı yeniden yap, bu sefer gülsün              3. kareyi yeniden çizer
kahve ve simit fotoğrafı, 2 tane                     kişisiz görsel
```

"Son resim" gibi sözlerle bir sonraki istek en son çizilen fotoğraf üzerinde çalışır.

Komut ekranı açmadan tek satır: `./ciz "41 yaşında bir balıkçı, Trabzon, 3 fotoğraf"`.

`/` yazınca komutlar kısa açıklamalarıyla listelenir (↑↓ seç, Tab tamamla, Enter çalıştır). `/ayarlar` her ayarı ve her seçeneği açıklar. `/dil` menü ve mesajları Türkçe ya da İngilizce yapar; istekler Türkçe yazılır.

| Komut ekranında | |
|---|---|
| `/yardim` | neler yazılabilir |
| `/ayarlar` | bütün ayarlar, açıklamalarıyla |
| `/ayar adet 3` | kişi başı fotoğraf (1-8) |
| `/ayar kalite hizli` | daha küçük ve hızlı |
| `/ayar oran dikey` | telefon oranında (`kare` varsayılan, `yatay` da var) |
| `/ayar stil sade` | düz poz; `amator` (varsayılan) yakalanmış an çeker |
| `/mekan` `/kisi` `/mesafe` | nerede, kaç kişi, ne kadar yakın (`oto`, `yakin`, `bel`, `boydan`, `uzak`) |
| `/soru` | eksikleri sorma (`acik`, `detayli`, `kapali`) |
| `/liste` `/goster` `/ac` | kayıtlı kişiler, fotoğraflar, klasör |
| `/cik` | çık |

**Varsayılan olarak yalnız fotoğraf.** Yeni kişi tek çizimle yapılır (deneme Mac'inde 768 px'te yaklaşık 35 sn) ve biten fotoğraf açılır. Şunlar `/ayarlar`dan açılana kadar kapalıdır: ayrı yüz portresi (`yuz`: yüz sonra daha iyi korunur, birkaç kat yavaş), bütün kareleri toplayan tablo (`tablo`), kişi kartı ve plan (`bilgi`), çizmeden önce onay (`onay`).

**Yalnız eksik olanı sorar.** `bir kız parkta kitap okuyor` doğrudan çizilir; `kitap okuyor` kadın mı erkek mi, nerede diye sorar. Bu sorunun altında daha önce oluşturduğun kişiler de listelenir; birini seçersen aynı yüzle yeni fotoğraf çizilir. Enter seçimi oto bırakır.

Görseller `cikti/` klasörüne iner. Deneme Mac'inde 1024 piksellik üç fotoğraf yaklaşık 4 dakika sürdü (yeniden çizilen her kare yaklaşık bir dakika ekler).

## Kaliteli mod

```bash
KALITE=1 sh kur.sh        # bir kez, 6 GB daha
./ciz --kaliteli start    # ya da /ayar kalite yuksek
```

Sahne ve portreleri damıtılmamış Z-Image çizer (30 adım), sonra Z-Image Turbo yerleşimi koruyup sonucun büyük bölümünü yeniden çizer. Çok daha yavaş: kare başı birkaç dakika, üstüne yüz adımı; başka işler çalışan 24 GB'lık Mac'te 10 dakikayı bulabilir. Bu mod deneyseldir, yalnız birkaç kare gözle değerlendirildi.

## Ne anladığını gösterir

`bilgi` açıkken bir kutu, cümlenden aldığı her ayrıntıyı listeler; yanlışsa düzeltirsin. Uzun ve dağınık anlatım da olur; her karede ne olacağını ayrı ayrı söyleyebilirsin ("ilk fotoğrafta…, ikincide…").

## Çizdiği bir fotoğrafı ver

MertLens'in çizdiği bir kareyi (kopyası da olur) terminale sürükle ve ne istediğini yaz: `bu kişinin 3 farklı karesi: kafede, parkta, evde`. Dosya yalnız hangi kayıtlı kişi olduğunu bulmak için okunur; yeni kare o kişinin kendi portresinden çizilir. MertLens'in çizmediği fotoğraf reddedilir.

## Sahne kareleri

Sahnenin tamamını portre modeli çizer, sahne modeli yalnız yüzü portreye göre değiştirir. `/ayar sahne klasik` eski yola döner (yüz daha sabit, görünüm daha yapay).

Aynı karede değişiklik için `düzenle:` ile başla: `düzenle: tişörtü kırmızı olsun`. Aslı durur, sonuç `duzen/` klasörüne yazılır.

## Yanında birileri olan kareler

Bir setin bazı karelerinde kişi başkalarıyla görünür: `ailesi ve arkadaşlarıyla` yanındakileri belirler, mekânlar canlı seçilir. Portre her zaman tek kişiliktir, yanındakiler uydurma yetişkinlerdir.

![İki kurmaca kişinin kalabalık mekânlarda başkalarıyla altı karesi](docs/samples/groups.jpg)

Yanındakiler artık birlikte poz veriyor ya da ortak bir iş yapıyor. Son kör testte yapay zekâ hakemleri gerçek grup fotoğraflarına 10 üzerinden yaklaşık 9,6, önde gelen ürünlerin yayımlanmış örneklerine 2,3, MertLens karelerine 2,8 verdi ve üretilenlerin hiçbirini gerçek sanmadı. MertLens karelerinde en sık ipucu aşırı kazınmış cilt.

**Güncel ölçüm (Ocak 2027):** iki yapay zekâ hakem, gündelik mekânlarda 12 yeni sahnede gerçek fotoğraflara 10 üzerinden 9,5, MertLens karelerine 2,5 verdi ve üretilenlerin hepsini ayırdı. İstem, örnekleyici ve arka plan değişiklikleri puanı oynatmadı.

![Son kör testten sekiz kare, kurgusal kişiler](docs/samples/latest.jpg)

Işık artık sahneye göre yazılıyor: dışarıda alçak güneş, içeride pencere ışığı, akşam tavan lambası ya da dükkân vitrini, kapalı havada yumuşak ışık. Kör kıyasta sahibi, karar verdiği 12 çiftin 10'unda eski sabit cümleye yeğledi (p = 0,039, küçük örnek). Bu tarifle sabit sınav setinden sekiz sahne (her birinin ikinci tohumu, ayıklanmadan):

![Sabit sınav setinden sekiz üretilmiş kare, kurmaca kişiler](docs/samples/current.jpg)

Grup karelerinde asıl kişinin artık solda ya da ortada durması isteniyor, yüz o yerdeki yüze aktarılıyor ve yüz yanındakine giderse kare yeniden çiziliyor. Testleri geçiyor; yeni çizilen karelerde henüz denenmedi.

## Gerçeğe ne kadar yakın?

İlk bakışta iyi, ötesi kanıtlanmış değil. Yapay zekâ hakemleri (insan değil) kareleri kaynağını bilmeden, gerçek fotoğraflarla birlikte 0-10 arası puanladı. Son turda (iki hakem) gerçekler **9,6**, altı MertLens portresi **3,5** aldı; bir hakem altı karenin üçünü gerçek sandı, diğeri hiçbirini. Önceki sürümler 1,1-2,5 alıyordu. Bu tur yalnız sade arka planlı portreleri sınadı, sahne karelerini değil, ve altı kare çok az. Yazı, raf ya da kalabalık olan dolu mekânlar hâlâ kendini ele veriyor. Ayrıntı: [LESSONS.md](LESSONS.md).

## Kendin karar ver

Aynı dosya adlı karelerden oluşan iki klasörü, hangisinin hangisi olduğunu söylemeden yan yana gösterir:

```bash
.venv/bin/python deney/sinav/secici.py KLASOR_A KLASOR_B --ad tur1 --tekrar 2 --ac
```

Fotoğrafa daha yakın olanı seçersin, neyin rahatsız ettiğini ve hangisinin gerçek sanılacağını işaretlersin; sonunda işaret testi farkın şanstan büyük olup olmadığını söyler. `deney/sinav/` içinde 8 sahnelik sabit bir set (`sinav.json`) ve onu çizen `sinav_ciz.py <ad>` de var; iki ayar aynı istem ve tohumlarla kıyaslanır.

## İçindeki kurallar

Sonucu değiştiren her şey (sınırlar, prompt sözleri, listeler, eşikler, sayılar) `kod/kurallar.py` içindedir; dosyanın başında bölüm listesi vardır. Yazılan istekler ve çizim istek dosyaları diske bırakılmaz.

- Yalnız kurgusal yetişkinler. 23 yaş altı ve çocukla ilgili her istek reddedilir.
- Cinsel ya da çıplak görsel yok.
- Gerçek ya da ünlü kişi yok. Araç, birinin fotoğrafını yüz kaynağı olarak almaz.
- Her görselin üstverisine "sentetik" işareti yazılır. İşareti koru, görsellerin üretilmiş olduğunu söyle.

Kurallar `kod/kurallar.py` dosyasındadır. Kötüye kullanımı azaltır, imkânsız kılmaz.

## Lisans

Apache-2.0, telif 2026 Mert Türedü. Modeller sahiplerinindir; [NOTICE](NOTICE) içinde anılır.

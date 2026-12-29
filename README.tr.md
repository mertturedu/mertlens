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

Komut ekranı açmadan tek satır: `./ciz "41 yaşında bir balıkçı, Trabzon, 3 fotoğraf"`.

| Komut ekranında | |
|---|---|
| `/yardim` | yardım |
| `/ayar adet 3` | kişi başı fotoğraf (1-8) |
| `/ayar kalite hizli` | daha küçük ve hızlı |
| `/ayar oran dikey` | telefon oranında (`kare` varsayılan, `yatay` da var) |
| `/ayar stil sade` | düz poz; `amator` (varsayılan) yakalanmış an çeker |
| `/liste` `/goster` `/ac` | kayıtlı kişiler, fotoğrafları göster, klasörü aç |
| `/cik` | çık |

Görseller `cikti/` klasörüne iner. Deneme Mac'inde 1024 piksellik üç fotoğraf yaklaşık 4 dakika sürdü (yeniden çizilen her kare yaklaşık bir dakika ekler).

## Kaliteli mod

```bash
KALITE=1 sh kur.sh        # bir kez, 6 GB daha
./ciz --kaliteli start    # ya da /ayar kalite yuksek
```

Sahne ve portreleri damıtılmamış Z-Image çizer (30 adım), gündüz karelerine yandan ışık eklenir. Gözle bakınca varsayılandan belirgin biçimde daha az cilalı: düz cilt, sıradan odalar ve sokaklar. Çok daha yavaş: kare başı yaklaşık 3,5 dakika, üstüne yüz adımı. Yapay zekâ hakemleri az fark gördü (2,6'ya 2,3; gerçek fotoğraflar 9,8) ve yüz portreye daha az güvenilir benziyor. Bu mod deneyseldir: cilt ve kıyafet düz, boya gibi görünebilir; doku ve derinlik varsayılan modda daha iyidir.

## Ne anladığını gösterir

Çizmeden önce bir kutu, cümlenden aldığı her ayrıntıyı listeler; yanlışsa düzeltirsin. Uzun ve dağınık anlatım da olur; her karede ne olacağını ayrı ayrı söyleyebilirsin ("ilk fotoğrafta…, ikincide…").

## Çizdiği bir fotoğrafı ver

MertLens'in çizdiği bir kareyi (kopyası da olur) terminale sürükle ve ne istediğini yaz: `bu kişinin 3 farklı karesi: kafede, parkta, evde`. Dosya yalnız hangi kayıtlı kişi olduğunu bulmak için okunur; yeni kare o kişinin kendi portresinden çizilir. MertLens'in çizmediği fotoğraf reddedilir.

## Sahne kareleri

Sahnenin tamamını portre modeli çizer, sahne modeli yalnız yüzü portreye göre değiştirir. `/ayar sahne klasik` eski yola döner (yüz daha sabit, görünüm daha yapay).

Aynı karede değişiklik için `düzenle:` ile başla: `düzenle: tişörtü kırmızı olsun`. Aslı durur, sonuç `duzen/` klasörüne yazılır.

## Yanında birileri olan kareler

Bir setin bazı karelerinde kişi başkalarıyla görünür: `ailesi ve arkadaşlarıyla` yanındakileri belirler, mekânlar canlı seçilir. Portre her zaman tek kişiliktir, yanındakiler uydurma yetişkinlerdir.

![İki kurmaca kişinin kalabalık mekânlarda başkalarıyla altı karesi](docs/samples/groups.jpg)

Yanındakiler artık birlikte poz veriyor ya da ortak bir iş yapıyor. Son kör testte yapay zekâ hakemleri gerçek grup fotoğraflarına 10 üzerinden yaklaşık 9,6, önde gelen ürünlerin yayımlanmış örneklerine 2,3, MertLens karelerine 2,8 verdi ve üretilenlerin hiçbirini gerçek sanmadı. MertLens karelerinde en sık ipucu aşırı kazınmış cilt.

## Gerçeğe ne kadar yakın?

İlk bakışta iyi, ötesi kanıtlanmış değil. Yapay zekâ hakemleri (insan değil) kareleri kaynağını bilmeden, gerçek fotoğraflarla birlikte 0-10 arası puanladı. Son turda (iki hakem) gerçekler **9,6**, altı MertLens portresi **3,5** aldı; bir hakem altı karenin üçünü gerçek sandı, diğeri hiçbirini. Önceki sürümler 1,1-2,5 alıyordu. Bu tur yalnız sade arka planlı portreleri sınadı, sahne karelerini değil, ve altı kare çok az. Yazı, raf ya da kalabalık olan dolu mekânlar hâlâ kendini ele veriyor. Ayrıntı: [LESSONS.md](LESSONS.md).

## İçindeki kurallar

- Yalnız kurgusal yetişkinler. 23 yaş altı ve çocukla ilgili her istek reddedilir.
- Cinsel ya da çıplak görsel yok.
- Gerçek ya da ünlü kişi yok. Araç, birinin fotoğrafını yüz kaynağı olarak almaz.
- Her görselin üstverisine "sentetik" işareti yazılır. İşareti koru, görsellerin üretilmiş olduğunu söyle.

Kurallar `kod/kurallar.py` dosyasındadır. Kötüye kullanımı azaltır, imkânsız kılmaz.

## Lisans

Apache-2.0, telif 2026 Mert Türedü. Modeller sahiplerinindir; [NOTICE](NOTICE) içinde anılır.

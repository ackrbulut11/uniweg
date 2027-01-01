# B1: Kaynak indirme

Kod: `backend/app/sources/` · Liste: `data/sources.csv` · Testler: `test_downloader.py`, `test_source_list.py`, `test_fetch.py`

## Ne yapıyor

Girdi: `sources.csv`. Çıktı: sayfanın ham hali (`data/raw/<sha256>.html` veya `.pdf`) ve `snapshots` tablosunda bir satır.

1. `source_list.py` listeyi okur, hatalı satırda satır numarasıyla durur.
2. `downloader.py` önce `robots.txt`'e bakar, sonra sayfayı ister. Bütün istekler arasında en az 5 saniye var.
3. `fetch.py` SHA-256 özetini son sürümle karşılaştırır ve sonucu yazar.

| Sonuç | Anlamı |
|---|---|
| YENİ | İlk kez indirildi |
| DEĞİŞMEDİ | Aynı özet; yalnızca "son görülme" tarihi ilerler |
| DEĞİŞTİ | Yeni satır eklendi, eskisi duruyor |
| ELLE KAYDET | Site otomatik erişimi istemiyor |
| HATA | Bağlantı sorunu, 404 gibi; son iyi sürüm kullanılmaya devam eder |

## Elle kaydetme

Sayfayı tarayıcıda aç, `data/manual/` altına raporun söylediği adla kaydet (örneğin `frankfurt-informatik-regulations.pdf`) ve komutu yeniden çalıştır. Kontrol tarihi olarak dosyanın kaydedildiği tarih alınır, komutu çalıştırdığın gün değil.

## Neden böyle

- **SHA-256:** Dosyanın parmak izi. Tek bayt değişse özet tamamen değişir; iki sürümü karşılaştırmak için 64 karakter yeter.
- **Ham hali saklıyoruz**, çünkü B2'deki metin çıkarma hatalı çıkarsa sayfayı yeniden indirmeden düzeltebiliriz.
- **Protego kütüphanesi:** Python'un hazır `robotparser`'ı `/*view=` gibi yıldızlı kuralları anlamaz ve yasak sayfayı serbest sanabilir. TU Darmstadt'ın dosyasında bu kurallardan var.
- **Yönlendirmeler tek tek kontrol ediliyor.** İzinli bir adres, kapalı bir adrese ya da üniversite dışına yönlendirebilir.
- **`robots.txt` 403 verirse** standart serbest sayar; biz durup elle kaydetme istiyoruz.
- **Listeden çıkan kaynak silinmez**, `active = false` olur ve aramada kullanılmaz. Yönetmeliğin yeni sürümü yeni adresle gelince eski alıntılar yanlış linke kaymaz.

## Bilinen sınır

"DEĞİŞTİ" ham dosyaya bakar. Bazı siteler her istekte farklı gizli kod ürettiği için metin aynıyken de değişmiş görünebilir; FAU'nun başvuru sayfasında birkaç dakika arayla bunu gördük. Gerçek metin karşılaştırması B2'de.

## Alternatifi

Scrapy gibi hazır bir crawler. Binlerce sayfa için doğru seçim; 18 sabit link için fazla. Ayrıca crawler link takip eder, biz bilerek yalnızca listedeki sayfaları indiriyoruz.

## Mülakatta sorulabilir

- **`robots.txt` teknik bir engel mi?** Hayır, sitenin ricası. Uymak bizim seçimimiz.
- **Yeni sürüm gelince eskisini neden silmiyorsun?** Onaylanmış bir şartın alıntısı o sürümden geldi. Silersek kararın neye dayandığını gösteremeyiz.
- **Özet değişti; şart da değişti mi?** Kanıtlamaz, sayfanın herhangi bir baytı değişmiş olabilir. Özet aynıysa dosya da aynıdır.
- **Elle kaydedilen dosyanın kontrol tarihi neden kaydedildiği gün?** Sayfayı o gün gördük. Komutu çalıştırdığımız günü yazsaydık eski bilgi yeni görünürdü.
- **İnternete çıkmadan indirme nasıl test ediliyor?** `httpx.MockTransport` sahte cevap verir, saat ve `sleep` dışarıdan verilir; 5 saniyelik bekleme gerçekten beklenmeden ölçülür.

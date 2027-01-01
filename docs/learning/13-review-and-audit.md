# Kod denetimi ve not denetimi

## Ne yapıldı

Yazdığım kodu ve notları, onları yazmamış ayrı yapay zekâlara denetlettim. Biri backend'de hata aradı ve 12 tanesini çalışan örnekle kanıtladı. Öteki 103 notu kaynakla karşılaştırdı, 37'si eksikti. Bulguları kaynaktan ve testle doğrulayıp düzelttim.

## Öğretici hatalar

- **Alıntı bir sayının ortasında bitebiliyordu.** Kaynakta "180 ECTS" varken "18" diye biten alıntı da "kaynakta geçiyor" sayılıyordu. Alıntı artık sayının ortasında bitemez.
- **Gün ve ay ayrı ayrı aranıyordu.** "15 Mart - 31 Temmuz" yazan satır, "15 Temmuz" değerini de kanıtlamış görünüyordu. Artık gün ve ay birlikte aranıyor.
- **"1.500" bir buçuk okunabiliyordu.** Almanca ve Türkçede nokta binlik ayırır, artık 1500.
- **Şart olmayan dil, öteki dili kurtarıyordu.** "İngilizce ya da Almanca" kuralı yalnızca ikisi de gerçekten istenen diller için geçerli. Yoksa İngilizcesi eksik biri "tutuyor" görebilirdi.
- **Onay, alıntı kaynaktan silinse de kalıyordu.** Sayfa değişip cümle yok olunca değer artık tekrar "kontrol edilmedi" oluyor.

## Birden çok alıntı

Bazı şartların iki parçası sayfanın iki ayrı yerinde yazıyor (örneğin FAU'nun ek sınavı ve GRE'si). Önceden yalnızca ilk alıntı saklanıyordu. Artık her alıntı ayrı kontrol ediliyor ve ekranda hepsi görünüyor. Veritabanında `more_evidence` (jsonb) sütununda duruyorlar.

Alternatif: ayrı bir `quotes` tablosu. Alıntıya göre arama ya da birleştirme yapmıyoruz, hep değerle birlikte okunuyorlar. O yüzden sütun yetti.

## Migration uyarısı

`app.migrate`, 005 numaralı dosyanın uygulandıktan sonra değiştiğini söyleyip durdu. Dosyadan kurulan yeni bir veritabanını uygulamanınkiyle karşılaştırdım: sütunlar, index'ler ve kısıtlar aynıydı. Ancak ondan sonra kayıttaki parmak izini elle yeniledim. Bu kontrol yapılmadan parmak izi değiştirilmemeli. Asıl kural: uygulanmış migration'a dokunma, yenisini ekle.

## Bilinen açık

Cevapta yazıyla geçen Türkçe sayılar ("yüz seksen") denetlenmiyor.

## Mülakatta sorulabilir

- **Testler geçerken bu hatalar nasıl kaldı?** Testleri de kodu da aynı kişi yazınca aynı varsayımı ikisine de koyuyor. Dışarıdan bakan biri varsayımı sorguluyor.
- **Bulunan hatayı nasıl kapattın?** Önce hatayı gösteren bir test, sonra düzeltme, sonra bütün onaylı değerleri yeni kontrolden tekrar geçirdim. 101 değerin hepsi geçti.
- **Denetçi neden yeterli değil?** O da bir yapay zekâ. Bu yüzden söylediğini olduğu gibi almadım, kaynağa baktım.

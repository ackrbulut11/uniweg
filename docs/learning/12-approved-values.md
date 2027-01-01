# Onaylı değerler uygulamaya nasıl giriyor

## Ne yapıldı

8 master, 1 bachelor ve 1 doktora programının 97 şartı ve 2 ek sınav bilgisi, alıntısı ve linkiyle sonuç sayfasında görünüyor. Gemini hiç çalışmadı; değerler cevap anahtarından geldi.

Yol: `<derece>.yaml` (değer) + `<derece>-evidence.yaml` (alıntı ve not) → `app.approved` → veritabanı.

Komut her değer için şunlara bakar:

1. Alıntı, programın kaydettiğimiz sayfalarından birinde harfi harfine geçiyor mu?
2. Değerdeki sayı ve tarih alıntıda var mı?
3. Bu alan uygulamada zaten onaylı mı? Öyleyse değere dokunmaz, farklıysa söyler. Değer aynıysa yalnızca notu günceller.

Bir değer bile geçmezse hiçbiri yazılmaz (tek transaction). Yarısı yüklenmiş bir program, eksik olduğunu belli etmezdi.

## Yolda bulunan hata

Würzburg'un tablosunda "23.1.-15.3. (WS)/ end of Aug.-31.10. (SS)" yazıyor. Kontrol, satırda yazıyla bir ay adı ("Aug.") görünce bütün tarihlerin yazıyla olmasını bekliyordu ve doğru olan 23.1. tarihini reddediyordu. Artık "gün.ay." biçimindeki tarih, yanında başka ay adı olsa da kabul ediliyor.

## Soruların yakaladığı eksik not

Würzburg Informatik notu "2,5'ten kötü notta sınava çağrılırsın" diyordu. Ölçüm sorularından birinin cevabı bununla uyuşmadı: 2,6-3,0 arası not ve normal sürede biten lisans için sınav yok. Kaynak soruyu doğruladı, not düzeltildi. Aynı kaynağı iki ayrı kişinin okuması bu yüzden değerli; alıntı kontrolü eksik bir notu göremez.

## Dikkat

Anahtarı bir yapay zekâ okudu, master için ikincisi bağımsız okudu, sonra toplu onaylandı. İki model aynı cümleyi aynı şekilde yanlış anlayabilir. Mülakatta "elle etiketledim" deme; doğrusu bu.

## Alternatif

Değerleri Onay sayfasından tek tek girmek. Her alanı gerçekten okuturdu ama 80 alan için uzun sürerdi, ayrıca veritabanı silinince değerler de giderdi. Dosyada durunca git'te kalıyorlar ve tek komutla geri geliyorlar.

## LangChain'in payı

Yok. Bu yolda LLM çağrısı bulunmuyor.

## Mülakatta sorulabilir

- **Alıntı kontrolü neyi kanıtlamaz?** Cümlenin doğru yorumlandığını. Yalnızca cümlenin ve sayının kaynakta olduğunu kanıtlar.
- **Neden tek transaction?** Ya hepsi ya hiçbiri. Ortada kalan bir yükleme fark edilmez.
- **Gemini'yi bu anahtarla ölçersen ne ölçmüş olursun?** Gemini'nin, iki kez kontrol edilmiş başka bir yapay zekâ okumasıyla ne kadar uyuştuğunu. İnsan okumasıyla değil.
- **Kullanıcı neden "belirsiz" görüyor, değerler onaylı değil mi?** Onaylı olması, kaynağın net olduğu anlamına gelmez. Kaynak susuyorsa ya da koşullu yazıyorsa uygulama karar vermez.

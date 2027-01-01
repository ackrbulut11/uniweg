# Almanca, İngilizce, Türkçe

Kod: `frontend/src/i18n/`, `backend/app/language.py`, `config/translations/de.yaml`, `config/translations/en.yaml`

## Nasıl çalışıyor

1. Üstteki DE / EN / TR menüsü dili seçer, seçim `localStorage`'da kalır. İlk açan Almanca görür.
2. Tarayıcı her istekte `Accept-Language: de` gönderir.
3. Backend dili istek boyunca bir `ContextVar` içinde tutar. `t("Diploman var.")` o dildeki metni döndürür.
4. Koddaki Türkçe metin aynı zamanda anahtardır. Çevirisi yoksa Türkçesi görünür.

Dil seçmeyen komutlar ve ölçümler Türkçe çalışır, bu yüzden eski testler değişmedi.

## Kararlar

- **Eksik çeviri erken yakalanır.** Frontend'de `t()` yalnızca listede olan metni kabul eder; eksikse derleme hata verir. Backend'de `test_translations.py` koddaki bütün `t(...)` çağrılarını ve notları iki çeviri dosyasında arar.
- **Cümle parçalanmaz.** "{own} AKTS'n var, en az {needed} isteniyor." tek metindir, çünkü kelime sırası dilden dile değişir.
- **Alıntılar çevrilmez.** Alıntının değeri, sayfada harfi harfine bulunmasıdır.
- **Kararlar dile bakmaz.** Kurallar değerlerle çalışır; dil yalnızca sonucu anlatan cümleyi değiştirir. Arayüz de backend'den gelen metni karşılaştırmaz, ayrı alan kullanır (`is_absent`).
- **Sorular üç dilde anlaşılır.** `config/search.yaml` içindeki sözlüğe Almanca ve İngilizce kelimeler eklendi.
- **Onay ekranında değer yazma biçimi Türkçe kaldı** ("gerekmiyor", "sınır yok"). Onu okuyan kod tek bir biçim bilir.

## Mülakatta sorulabilir

- **Neden hazır bir i18n kütüphanesi yok?** Üç dil ve birkaç yüz metin için iki sözlük ve kısa bir fonksiyon yetiyor. Eksik metni TypeScript zaten buluyor.
- **Neden `ContextVar`, neden global değişken değil?** İstekler aynı anda çalışır. Global değişkende bir isteğin dili ötekine karışırdı.
- **Middleware neden düz ASGI?** Orada konan `ContextVar` değeri, FastAPI'nin endpoint'i çalıştırdığı thread'e de geçer. Bunu kontrol eden bir test var.
- **Notların çevirisi doğru mu?** Sayıların aynı kaldığını test kontrol eder, anlamı kontrol etmez. Metinleri bir yapay zekâ çevirdi; Almanca ve İngilizceyi bilen birinin okuması iyi olur.

# Yeni görünüm ve Keşfet sayfası

## Ne yapıldı

Bütün sayfalar Alman şehir tabelasının renklerine geçti: gri zemin, beyaz alanlar, siyah yazı, vurgu için sarı. Yeni bir sayfa eklendi: **Keşfet**.

- **Elek:** Dört sürgü var (not, Almanca, İngilizce, dönem ücreti). Her program, tutmadığı ilk sürgüde takılır. Sürgünün altındaki düğme, bir adım ilerlersen kaç programın açılacağını söyler.
- **Harita:** Sarı tabela sana uyan program olan şehir, üstü çizili tabela uymayan. Küçük kare, henüz programı eklenmemiş şehir.

## Nasıl çalışıyor

1. Sürgü yalnızca başka bir profil kurar (`frontend/src/explore.ts`). Örnek: Almanca yerine TestDaF 4.
2. Bu profil `/api/rank` adresine gider. Kararı yine backend'deki Python kuralları verir.
3. "+2" yazabilmek için her sürgünün bir adım iyisi de sorulur: şimdiki değer için 1, sürgüler için en çok 4 istek (`frontend/src/useRanks.ts`).
4. Fark, iki cevaptaki açık programlar karşılaştırılarak bulunur.

Denenen değerler kaydedilmez. Programlar sayfası da aynı denemeyi kullanır ve bunu yazar; "Profilime dön" ile biter.

## Kararlar

- **Karşılaştırma tarayıcıya taşınmadı.** Aynı kural iki dilde yazılsaydı biri değişince öteki yanlış kalırdı.
- **"Sana açık" = tutuyor + belirsiz.** Belirsiz olanı gizlemek, belki uygun bir programı saklamak olurdu.
- **Belgeler birbirine çevrilmez.** Profilinde DSH varsa sürgü DSH adımlarıyla gider, TestDaF'a dönmez.
- **AKTS sürgüsü kaldırıldı.** AKTS istediğin gibi seçtiğin bir şey değil, transkriptinde yazıyor; profilde duruyor.
- **Ücret basamaklı:** ücretsiz, en çok 300 €, 500 €, 1000 €, 1000 € üstü. Son basamak "fark etmez" ile aynı, bu yüzden ayrı yazılmadı. Karşılaştırmayı backend yapar (`max_tuition`). Kaynakta tutar yazmıyorsa sonuç "belirsiz".
- **Sürgüsü olmayan şart** (tarih, AKTS) "Diğer şartlar" altında görünür, program kaybolmaz.
- **Cevap gelmeden sayı yazılmaz.** "0 takıldı" yazsaydı sonuç sanılırdı.
- **Şehirler `config/cities.yaml` içinde.** Yalnızca harita kullanır. `sources.csv` içindeki bir üniversitenin şehri yoksa test hata verir.
- **Dil süzgeci konmadı.** Programın öğretim dili veride yok, tahmin edilmedi.
- **Listenin sekmesi, şehri ve seçili programı adreste durur** (`/programlar?sehir=Würzburg`). Profil adrese yazılmaz.

## GPA, Alman notu

Notunu kendi sisteminde yazarsın (GPA, yanında ölçeğiyle), Alman karşılığı hemen görünür. 3,15 (4'lük sistem, geçme notu 2) yaklaşık 2,28 eder: `1 + 3 × (4 − 3,15) / (4 − 2) = 2,275`. Buna Bavyera formülü denir; kesin hesabı üniversite yapar.

Ekrandaki sayı yalnızca göstermek için. Backend'e yazdığın not ve ölçeği gider, çeviriyi orada `Decimal` ile yeniden yapar. Ekrandaki 2,28 gönderilseydi yuvarlama yüzünden sınırdaki bir program yanlış çıkabilirdi.

## Sınav seçimi

Her dilde sınav seçilir: TestDaF, DSH, telc/Goethe/ÖSD; IELTS, TOEFL (iki ölçek), seviye belgesi. telc ve Goethe seviyeyle (B2, C1) karşılaştırılır, çünkü kaynaklar onları böyle istiyor.

"+1" yalnızca şart gerçekten tutuyorsa yazılır. İlk halde "IELTS 3,5 alırsan +1" çıkıyordu: FAU'nun sayfasında IELTS yazmadığı için şart "eksik"ten "belirsiz"e dönüyordu. Bu kazanç değil, artık ayrı yazılıyor.

## Tabelalar neden üst üste binmiyor

`frontend/src/map.ts`: enlem ve boylam piksele çevrilir. Her tabela için şehrin çevresindeki yerler denenir ve puanlanır: şehre yakın olan, başka tabelaya ve şehir noktasına değmeyen yer kazanır. İkinci turda tabelalar boş kalan yerlere biraz daha yaklaşır. İlk sürüm çakışan tabelaları birbirinden itiyordu; o da komşu şehirlerin noktalarını kapatıyordu. Çizgi, tabelayı şehrin yerine bağlar.

## Öğretici hata

Sayfa değişince başa kaydırmak için `useEffect(() => window.scrollTo(0, 0))` yazdım. Testler geçti, tarayıcıda sayfa bembeyaz kaldı. Ok fonksiyonu `scrollTo`'nun sonucunu döndürüyordu. Yeni Chrome'da bu bir Promise, React ise dönen değeri temizlik fonksiyonu sanıp çağırıyor. Test artık Promise döndüren bir `scrollTo` kullanıyor.

## Mülakatta sorulabilir

- **Sürgü hızlı oynatılırsa eski cevap yenisinin üstüne yazar mı?** Hayır. İstekten önce 150 ms beklenir; değer değişince eski isteğin cevabı yok sayılır.
- **Binlerce programda yine çalışır mı?** Her istek bütün programları yeniden hesaplar. Yavaşlarsa profilleri tek istekte toplayan bir endpoint eklenir.
- **Neden harita kütüphanesi yok?** Yakınlaştırma ya da sokak gerekmiyor. Bir dış çizgi ve yaklaşık 70 nokta için SVG yetiyor, dışarıya istek de gitmiyor.

# Kararlar

Aşama A'da benim verdiğim kararlar. Katılmadığın varsa söyle, değiştiririz.

## Sıralama

- **Onaysız değer hiçbir şeye karar veremez.** Yalnızca "tutuyor" değil, "eksik" ve "elendi" de diyemez. Yanlış çıkarılmış bir tarih programı listeden düşürürse sen de bakmazsın.
- **Not sınırında yuvarlama.** 3,05 → 2,425. Sınır 2,4 ise ham değer tutmuyor, tek ondalığa kesilince tutuyor. Üniversitelerin hangisini yaptığını kaynaktan bilmediğimiz için sonuç "belirsiz".
- **Not yetmezse "eksik".** Not sonradan zor değişir ama senin listende "elendi" yalnızca tarih, kapanma ve ücret için.
- **Dil belgeleri birbirine çevrilmiyor.** Kaynak "B2" diyor, sende TestDaF varsa sonuç "belirsiz". Tasarımdaki "Bu sonuç en az B2 sayılıyor" cümlesini bu yüzden koymadım. Resmi kaynaklı denklik tablosu B5'te eklenebilir.
- **Kaynak senin testini ayrıca yazıyorsa o sınır geçerli.** "TestDaF 4x4 veya DSH-2" isteniyor ve TestDaF'ın 4/3/4/3 ise sonuç "eksik".
- **VEYA grubunda yalnızca onaylı şartlar birbirinin yerine geçer.** Gruplamanın kendisi de yanlış çıkarılmış olabilir.
- **Tarih başka döneme aitse** "tahmini" ve "belirsiz". Geçmiş yılın tarihi kimseyi elemez. Bu yüzden 2027/28 tarihleri yayımlanana kadar gerçek programların çoğu "belirsiz" çıkacak; bu beklenen davranış.
- **AB içi ve dışı için ayrı son tarih** saklanabiliyor.
- **Ücretli program**, "yalnızca ücretsiz" seçilmediyse "tutuyor" kalır, ücret yazıyla gösterilir.
- **Alan eşleşmesi durumu değiştirmez.** Programın alanı seninkiyle eşleşmiyorsa yalnızca not düşülür.
- **"Bugün"** Almanya saatine göredir. Son gün dahildir.
- **TestDaF denemesi**, programın genel durumu aynı kalsa da değişen şartı ve kalan engeli gösterir.

## Veri

- **Derece alanları `config/degrees.yaml` içinde.** Kuralı henüz olmayan alanlar hep "belirsiz".
- **"Girilmedi" ile "kaynakta yok" ayrı** gösteriliyor.
- **Değer güncellenince eski satır silinmez**, `superseded_at` ile işaretlenir. Yeni değer yeniden onay ister.
- **Programın kapanması** ayrı bir alan (`availability`), yani o da alıntı ve onay ister.
- **ÖRNEK programlarda bazı değerler onaylı yüklenir**, yoksa "tutuyor" durumu hiç görünmezdi. Gerçek veride hiçbir değer onaylı başlamaz.
- **TAÜ bölümleri** fakülte sayfalarından alındı (1 Ocak 2027). 4'lük sistem, 2,0 geçme notu ve 240 AKTS senin verdiğin bilgi; resmi sayfadan doğrulanmadı. 100'lük sistemin geçme notu (50) yalnızca başlangıç değeridir, formda değiştir.

## Alıntı kontrolü

- Boşluk, satır sonu ve harfler arasındaki tire farkı yok sayılır. Rakamların yanındaki tire ve noktalama aynen aranır.
- Alıntı sayıyı ortadan bölemez: "umfasst 12", "umfasst 120" içinde sayılmaz.

## Teknik

- **LLM:** `gemini-3.8-flash`. Resmi sayfada stable ve ücretsiz katmanda. Sayfa, metin modellerinin kota sayılarını yazmıyor; hesabına özel sınırlar AI Studio'da. (Kontrol: 1 Ocak 2027)
- **LangChain 1.x.** Hazır zincirler yerine `prompt | model | parser` kullanıldı; adımlar görünür kalıyor. LangSmith izleme kodda kapalı, çünkü soruları dışarı gönderir.
- **Kaynaksız cevap gösterilmez.** Cevapta geçerli `[n]` yoksa ya da olmayan bir kaynak yazıyorsa kullanıcı "bulamadım" görür.
- **Port 5433**, bilgisayarda kurulu bir PostgreSQL ile çakışmasın diye.
- **Onay API'si** bağlantı adresine, `Host` ve `Origin` başlıklarına bakar. Yalnızca adrese bakmak yetmez: Vite proxy'sinden gelen herkes yerel görünür, kötü niyetli bir site de kendi tarayıcın üzerinden istek atabilir.
- **Embedding modelinin revision'ı sabit**, aynı metin hep aynı vektörü versin.
- **Vektör index'i yok.** Veri çok az; B6'da ölçüp karar vereceğiz.

## B1: Kaynaklar (1 Ocak 2027)

- **Würzburg KI yönetmeliği:** `KI-MA-120-20240516`. Arama motoru `xtAI-MA120-...` dosyasını da "Künstliche Intelligenz" diye gösteriyor, ama o "Artificial Intelligence & Extended Reality" adlı başka bir program.
- **Würzburg Informatik yönetmeliği:** 9. değişiklik (14 Kasım 2024). Üniversitenin yönetmelik listesindeki en yeni sürüm. Başvuru sayfasının İngilizcesi hâlâ 2021 sürümüne link veriyor.
- **TU Darmstadt yönetmeliğinin İngilizcesi** kullanılıyor. Bağlayıcı olan [Almanca PDF](https://www.informatik.tu-darmstadt.de/media/informatik/fb20_studium/formulare_und_dokumente/ordnungen/ordnungen_aiml/pruefungsordnung_aim_2023/ordnung_des_studiengangs_m_sc_artificial_intelligence_and_machine_learning_po_2023_14045082.de.pdf) makinece okunabilir metin içermiyor, yani alıntı kontrolü yapılamaz. Bu kaynaktan gelen değeri onaylarken Almancasına da bak.
- **Frankfurt yönetmeliği** "nichtamtliche Lesefassung", yani değişikliklerin işlendiği resmi olmayan okuma sürümü. Bağlayıcı metin 2019 yönetmeliği ve sonraki değişiklikler.
- **FAU yönetmeliğinin adresi** imza içeriyor (`sig=`). Üniversite imzayı değiştirirse indirme hata verir ve listedeki adres güncellenir.
- **Okul geneli kaynaklar** `program_id` sütununda `uni-...` adını taşır, `program` boş kalır.
- **Her (program, tür) çifti tek.** Elle kaydedilen dosyanın adı buradan geliyor.
- **Ham dosyalar git'e girmiyor**, çünkü içerik üniversitelere ait.
- **Tarayıcı kimliği** `uniweg/0.1` ve kişisel bilgi içermiyor.
- **Her istek yeni bağlantı açar.** TU Darmstadt, açık bağlantıyı 5 saniyelik bekleme sırasında kapattığı için ilk denemede hata aldık.

## B2: Metin çıkarma (1 Ocak 2027)

- **Alıntı kontrolü ve LLM aynı metni kullanır**: `source_versions.content`. Ham dosya değil.
- **Frankfurt'un şart metni görünen HTML'de değil**, sayfanın Next.js verisinde. Oradan okunuyor; site bu yapıyı değiştirirse metin kısalır ve B2 raporunda DEĞİŞTİ olarak görünür.
- **Linklerin adresi metne girmez**, yalnızca yazısı kalır.
- **Birleşik tablo hücreleri her satırda tekrarlanır.** Böylece "Informatik | VPD required" satırı tek başına anlamlı.
- **PDF'te satır sonunda bölünen kelimeler birleştirilir**, rakamlar asla.
- **Tablo çıkarma bir kelime bile kaybettirirse** o sayfanın düz metni kullanılır. Würzburg Informatik yönetmeliğinin üç sayfasında oldu.
- **300 karakterden kısa sayfa hata sayılır** (giriş ya da çerez ekranı olabilir), eski metin kalır.
- **Güncel metin `sources.current_version_id` ile işaretli.** Sayfa eski haline dönebilir, yani "en yeni satır" her zaman doğru değildir.

## B3 ve B4: Cevap anahtarı ve çıkarma (1 Ocak 2027)

- **Kontrol soruları kalktı.** Senin isteğinle; soru ve cevaplar öğrenme notlarında.
- **Cevap anahtarı YAML**, CSV değil. Excel "6.5" ya da "15.07" yazısını tarihe veya sayıya çevirebilir.
- **İki kaynak eklendi:** Würzburg'un ücret sayfası ve TU Darmstadt'ın uluslararası başvuru sayfası. Bu bilgiler listedeki sayfalarda geçmiyordu.
- **TU Darmstadt ve Frankfurt için AB dışı ücretini açıkça yazan merkezi bir resmi sayfa bulamadım.** Kaynak eklenmezse bu alan "kaynakta yok" olur ve iki program en iyi ihtimalle "belirsiz" çıkar.
- **Yılı yazmayan tarih** ("bis 15. Juli") hedef dönemin yılına yazılır ve yanında "(kaynakta yıl yazmıyor)" görünür. Onaylarsan şart tutuyor sayılır, son başvuru listede "tahmini" kalır.
- **Kış dönemi tarihleri** bir önceki Kasım'dan Ekim'e, yaz dönemi tarihleri bir önceki Haziran'dan Mayıs'a kadar o dönemin sayılır.
- **Listede olmayan alan AKTS'si** (örneğin veritabanı) şartı "yoruma açık" yapar ve notta yazar; sessizce atlanmaz.
- **"İngilizce veya Almanca"nın bir yarısı okunamazsa** öteki yarı da "yoruma açık" olur. Yoksa tek başına zorunlu şart gibi görünürdü.
- **Elle düzeltilen değer hemen onaylı sayılır**, çünkü kontrol eden sensin. Alıntı yine kaynakta geçmek zorunda.
- **Program başına tek LLM çağrısı.** En uzun prompt yaklaşık 133 bin karakter (Würzburg Informatik).

## B6: Arama (1 Ocak 2027)

- **Türkçe soru için LLM çevirisi değil sözlük** (`config/search.yaml`). Ek istek harcamıyor ve ölçülebiliyor. Anahtar gelince LLM çevirisiyle karşılaştırılabilir.
- **Soruda adı geçen üniversitenin dışındaki sayfalar aranmaz.** "Nürnberg" hem UTN hem FAU sayılır.
- **Okul geneli tablolarda yalnızca listedeki programların satırları aranır.** Başka bir bölümü soran "bulamadım" cevabı alır. Kaynak metin tam duruyor.
- **ÖRNEK programlar, gerçek sayfalar index'lenince aramada çıkmaz.**
- **Karşılaştırmada her üniversite kendi 5 parçasını getirir**, toplam en fazla 10.
- **HNSW index'i yok, GIN var.** Ölçümler `docs/learning/07-retrieval.md` içinde.
- **Ölçüm soruları taslak.** Hazırlayan, aramayı görmeyen iki ayrı yapay zekâ. B8'deki 50 soru ayrı olacak.

## B7: Kaynaklı cevaplar (1 Ocak 2027)

- **Cevabın her satırı ayrı denetlenir.** Kaynağı olmayan ya da sayısı, tarihi kaynağında geçmeyen satır silinir ve silindiği söylenir.
- **Onaylı değerler cevapta sayfa parçalarından önce gelir.** Onaysız değer cevaba girmez.
- **Çelişkiyi Python bulur, kararı kullanıcı verir.** Yalnızca konunun adını söyleyen cümlelere bakılır; yanlış alarmdansa bazı çelişkileri kaçırmayı seçtik.

## B8: Ölçüm (1 Ocak 2027)

- **50 soru onaylı.** 12'si en sona kadar çalıştırılmaz.
- **LLM hakemin yanında 20 cevabı sen puanlarsın.** Puanların yeni bir ölçümde silinmez.
- **Alıntının önünde cümle numarası olabilir** ("2Die Note"). Alıntı yine harfi harfine aynı olmalı; yalnızca önündeki rakam artık engel değil.

- **Reranker denendi, eklenmedi.** Hit@5 21/32'den 25/32'ye çıktı ama soru başına ortalama 49 saniye ekledi. Ayrıntı: `docs/learning/09-evaluation.md`.

## B5 ve B9: Sıralama kontrolü ve yeni programlar (1 Ocak 2027)

- **Cevap anahtarının taslağını senin isteğinle yapay zekâ yazdı** (`data/answer_key/*-taslak.md`). Ölçüm yalnızca asıl dosyayı (`master.yaml`) okur. Taslağı görmeyen ikinci bir yapay zekâ şartları baştan çıkardı; 88 cevabın 85'i aynı çıktı.
- **Master anahtarı 1 Ocak 2027'de toplu onaylandı.** Alan alan elle okunmadı. Bu yüzden Gemini'nin doğruluğu, insan okumasına değil, iki kez kontrol edilmiş yapay zekâ okumasına göre ölçülmüş olacak; sonucu yazarken bunu söyle.
- **Bachelor ve doktora anahtarı ile 50 soru da aynı gün toplu onaylandı.** Bunlarda ikinci bağımsız okuma yapılmadı. Alan listeleri de artık kesin (`draft: false`).
- **Saarbrücken'in son tarihi "yoruma açık" kaldı.** Taslakta 30.04.2027 yazıyordu, ama kaynak yalnızca "end of April" diyor. Alıntıda olmayan gün yazılmaz; not "Nisan sonu 2027" diyor.
- **Onaylı değerler `app.approved` ile uygulamaya yazılır.** Aynı alıntı kontrolünden geçer, biri bile geçmezse hiçbiri yazılmaz. Onay sayfasında zaten onaylı olan değere dokunmaz, farkı söyler; yalnızca notunu günceller.
- **Ek sınav ayrı bir alan** (`extra_exam`), örneğin FAU'da GRE. Kime gerektiğini Python bilemediği için hep "belirsiz" ve programı tek başına "tutuyor" yapmaz.
- **Nüanslar "Not" olarak görünür**, örneğin "üçüncü döneme kadar A2 Almanca". Notları yapay zekâ yazdı, kararı etkilemezler.
- **ÖRNEK programlar, o derecede gerçek program varsa listede çıkmaz.**
- **Küçük reranker da denendi, eklenmedi**: 24/32, soru başına 6 saniye. Fark 3 soru.
- **Frankfurt yönetmeliğini program indirmiyor**, çünkü sitenin robots.txt dosyası bunu istemiyor. Dosya senin isteğinle Chrome'da bir kez açılıp `data/manual/` altına kaydedildi.
- **PDF'te üstü çizili metin alınmaz.** Yürürlükten kalkmış kural demek.
- **30 günden eski kaynakta** "tekrar kontrol et" yazar. Değerin durumu değişmez, yalnızca uyarır.
- **Kassel (bachelor) ve Saarbrücken (doktora) öneri.** Beğenmezsen `data/sources.csv` satırları ve `config/search.yaml` girişi silinir.
- **Kassel için "C2" yazılmadı.** Sayfada C2 yalnızca Goethe için geçerli; yazılsaydı telc C1 Hochschule belgesi olan birine yanlışlıkla "eksik" denirdi.
- **Frankfurt'ta diploma çıkmadan başvuru "yoruma açık".** AKTS'nin %80'i ve kayıtlı bir bitirme tezi isteniyor. "Evet" yazınca uygulama "tutuyor" diyordu.

## Denetimden sonra (1 Ocak 2027)

- **Alıntısı kaynaktan kaybolan değerin onayı düşer** ve tekrar "kontrol edilmedi" görünür.
- **Bir değerin birden çok alıntısı olabilir.** Her biri ayrı kontrol edilir.
- **Onay sayfasında "tek başına zorunlu" kutusu var.** Dil şartının yerine öteki dil geçmiyorsa işaretlenir.
- Ayrıntı: `docs/learning/13-review-and-audit.md`.
- **Üniversite seçildikten sonra üniversite ve program adı aranmaz.** Hit@5 21/32'den 26/32'ye çıktı; %90 hedefi tutmadı. İki soruluk sözlük eklemesi alınmadı, çünkü soruya bakılarak yazılmıştı.
- **Yarım kalan LLM cevabı hata sayılır**, kaydedilmez.
- **İsteğe bağlı alan** ("Programın durumu"), yokluğu onaylanınca listeden kalkar.

## Yeni görünüm (2 Ocak 2027)

- **Renkler şehir tabelasından:** gri, beyaz, siyah; sarı yalnızca vurgu.
- **Keşfet ayrı bir sayfa**, listelerin yanında. Elek ve harita aynı denemeyi gösterir.
- **Yağmur efekti yok.** Denendi, beğenilmedi.
- **Denenen değerler kaydedilmez** ve profili değiştirmez.
- **Haritada uydurma program yok.** Programı eklenmemiş şehir küçük kare olarak durur.
- Ayrıntı: `docs/learning/14-explore-page.md`.

## Soru geçmişi ve diller (2 Ocak 2027)

- **Sorular ve cevaplar yalnızca tarayıcıda saklanır**, en çok 30 tane. Hesap ve kayıt yok; sunucu soruyu yazmaz.
- **Aynı soru modele ikinci kez gitmez**, kayıtlı cevap açılır. Ücretsiz katman günde 20 istek veriyor.
- **Site Almanca, İngilizce, Türkçe**; ilk açan Almanca görür, seçim tarayıcıda kalır.
- **Koddaki Türkçe metin çevirinin anahtarıdır.** Eksik çeviriyi frontend'de TypeScript, backend'de bir test yakalar.
- **Resmi alıntılar çevrilmez.** Çevrilseydi sayfadaki cümleyle karşılaştırılamazdı.
- **"Türk notu" yerine GPA**, her zaman ölçeğiyle birlikte.
- Ayrıntı: `docs/learning/15-question-history.md`, `docs/learning/16-languages.md`.

## Tasarım incelemesi (2 Ocak 2027)

- **Görünüm aynı kaldı, okunurluk düzeldi.** Eski ve yeni ekranlar Figma'da yan yana duruyor (taslak dosya, paylaşılmadı).
- **Keşfet:** her sürgü ve sonucu aynı satırda; boş satır artık dolu satır kadar yer kaplamıyor.
- **Harita:** tabela kendi şehrinin yanında durur, başka tabelayı ya da noktayı kapatmaz. Kırmızı çizgi adın arkasından geçer.
- **Telefon:** dokunulan yerler en az 44 px. Haritadaki tabelalar 28 px kaldı; büyütülürse üst üste biniyorlar.
- **Sınır:** 67 şehrin hepsinde program olursa telefonda tabelalar çakışır. O zaman yakınlaştırma ya da gruplama gerekir.

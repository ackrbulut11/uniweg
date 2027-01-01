# B6: Arama (retrieval)

Kod: `chunking.py`, `tables.py`, `query.py`, `retriever.py` (`backend/app/rag/`), `queries.py` içindeki `_HYBRID_SEARCH`, `config/search.yaml`
Ölçüm: `backend/app/evaluation/retrieval.py`, sorular `data/eval/`

## Akış

```text
"Würzburg yapay zekâ için VPD gerekli mi?"
   │ query.py: hangi üniversite, hangi program, hangi terimler
   ├─ vektör araması: anlamca en yakın 30 parça
   ├─ kelime araması: terimleri içeren en iyi 30 parça
   └─ RRF: iki listeyi sıraya göre birleştir ──> 5 parça
```

## Parçalar

1. `MarkdownHeaderTextSplitter` (LangChain) metni başlıklardan böler. Bir parça iki bölümü karıştırmaz.
2. 200 token'ı aşan bölümü `RecursiveCharacterTextSplitter` (LangChain) böler.
3. Bölünen tablonun sütun adları her parçada tekrarlanır. Yoksa "no VPD required | VPD required" satırının hangi sütunu anlattığı bilinmez.
   Tek başına 200 token'ı aşan satır ortadan kesilmez, hücreleri "Sütun: değer" diye yazılır. Yoksa kesilen hücreler yanlış sütun adının altına düşer.
4. Okul geneli tablolarda yalnızca bizim programların satırları index'lenir.
5. Embedding'e parçanın önüne üniversite, program ve başlık yolu da yazılır. "bis 15. Juli" tek başına neyin tarihi olduğunu söylemez.

## Neden iki arama

- **Vektör** anlamı yakalar: "son gün" ile "Bewerbungsfrist". Kısaltmalarda zayıf: VPD, TDN 4.
- **Kelime araması** tam tersi. Ama Türkçe "ücret", Almanca sayfada hiç geçmez.

Bu yüzden `config/search.yaml` içinde küçük bir sözlük var: ücret → Studiengebühren, tuition... Sorunun sözlükte olmayan kelimeleri (VPD, TestDaF) aynen aranır.

## RRF (reciprocal rank fusion)

Cosine distance ile `ts_rank` puanları karşılaştırılamaz, sıralar karşılaştırılabilir. Her parça, bulunduğu her listeden `1 / (60 + sıra)` puan alır. Kelime listesinin puanı iki kat sayılır, çünkü Türkçe soru ve Almanca sayfada daha güvenilir çıkan o (ayrıntı: aşağıda "Son iyileştirme").

Kelime listesinde bir kavram ne kadar nadirse o kadar ağır basar: `ln(parça sayısı / kavramı içeren parça sayısı)`. BM25'teki IDF'nin aynısı; PostgreSQL'in `ts_rank`'i bunu yapmaz.

## LangChain'in payı

`HybridRetriever(BaseRetriever)`: LangChain yalnızca arayüzü veriyor (`invoke(soru)` → `Document` listesi). İçindeki SQL bizim.

## Ölçüm

Hit@5: cevabı taşıyan parça ilk 5'te mi? Karşılaştırma sorularında iki tarafın parçası da ilk 5'te olmalı.

| Arama | Ayar seti (24) | Kontrol seti (24) |
|---|---|---|
| A aşaması: başlıksız parçalar, yalnızca vektör | 6 | 6 |
| Yeni parçalar, yalnızca vektör | 16 | 11 |
| + kelime araması | 19 | 17 |
| + üniversite seçimi (kelime araması olmadan) | 17 | 13 |
| **Hepsi** | **22** | **17** |

Kontrol setinde türlere göre: Almanca terim içeren soru 9/9, tamamen Türkçe soru 7/9, karşılaştırma 1/6. Kontrol setinde üniversite seçimi, kelime aramasının üstüne bir şey katmadı (17 ve 17); ayar setinde 19'u 22 yaptı.

**%90 hedefi tutmadı: kontrol setinde %71.** Ayar setindeki %92 iyimser, çünkü ayarları ona bakarak yaptık. Soruları aramayı görmeyen iki ayrı yapay zekâ hazırladı; sen henüz onaylamadın. Modele giden parçaların tamamına bakınca (karşılaştırmada en fazla 10) 18/24.

Kontrol setini üç kez çalıştırdık: ilk sürüm 18, karşılaştırmada her tarafa ayrı 5 yer verince yine 18, kod incelemesinde bulunan hatalar düzelince 17. İkinci değişikliğe ilk sonucu gördükten sonra karar verdik, yani bu set artık tam anlamıyla el değmemiş değil. Son ölçüm B8'de yeni sorularla yapılacak. Düşen sonucu geri almadık: düzeltilen hatalar gerçekti ve 24 soruda bir soruluk fark tesadüf olabilir.

### Değişiklikler tek tek (ayar seti)

| Değişiklik | Hit@5 | Karar |
|---|---|---|
| Başlangıç: yeni parçalar + kelime + üniversite seçimi | 16 | |
| "yüksek lisans"ın "lisans" sayılması düzeltildi | 16 | kaldı, hataydı |
| Kavram başına bir puan + nadirlik ağırlığı | 19 | kaldı |
| Tablolarda yalnızca bizim programlar | 21 | kaldı |
| Vektör sorgusuna sözlük terimlerini eklemek | 19 | alınmadı |
| RRF sabiti 1-60, aday sayısı 10-50 | 21 | fark yok, 60 ve 30 kaldı |
| Türkçe kelimeleri kökle değil aynen aramak | 22 | kaldı |
| İnceleme sonrası düzeltmeler (aşağıda) | 22 | kaldı, hataydı |

### Son iyileştirme (B8'den sonra)

Doğru parça neden altta kalıyordu:

- **Adlar konuyu bastırıyordu.** Würzburg'un her sayfasında "Informatik" yazar. Üniversite seçildikten sonra bu kelimeyi aramak bir şey ayırt etmez, yalnızca asıl konuyu (VPD, ücret) gölgeler. Artık adlar sayfayı seçer, ama aranmaz.
- **Türkçe ekler Almanca kelime oluyordu.** "VPD'den" içindeki "den" Almancada bir artikel. Kesme işaretinden sonrası artık atılıyor.
- **Uzun belge listeyi dolduruyordu.** Frankfurt'un 922 parçasının 897'si yönetmelikten. Bir kaynağın en iyi 3 parçası önce gelir, gerisi arkaya geçer.
- **Karşılaştırmada program yanlış üniversiteye yazılıyordu.**

| Set | Önce | Sonra |
|---|---|---|
| B8 soruları (32) | 21 (%66) | 26 (%81) |
| Ayar seti (24) | 22 | 23 |
| Kontrol seti (24) | 18 | 22 |

Kaybedilen soru yok. Ama bu sayı **iyimser**: yaklaşık 130 deneme aynı üç sete bakılarak yapıldı, yani kontrol seti de artık görülmüş sayılır. Temiz sayıyı yalnızca saklı 12 soru verecek. Hedef (%90) yine tutmadı.

5 yerine 8 parça getirilirse 28/32 oluyor, ama modele giden metin %54 uzuyor. Gemini çalışınca cevaba faydası ölçülüp karar verilecek.

### İncelemede bulunan hatalar

Ölçüm bunların hiçbirini göstermedi, kodu okuyan ikinci bir göz buldu:

- 1297 parçanın 95'i yalnızca tablo çizgisiydi (`| --- |`) ve bazı sorularda sayfayı çökertiyordu. Artık 767 parça var, hepsinde metin var.
- Yok sayılan "de" ve "mü", "deadline" ve "mülakat" kelimelerini de yutuyordu.
- "Goethe-Zertifikat" soran kişi Frankfurt sayfalarına gidiyordu, "FAU Nürnberg" UTN'yi de arıyordu.
- "Bilgisayar mühendisliği mezunu" Informatik programı sanılıyor, yapay zekâ programı aramadan çıkıyordu.

## Index'ler

Süreler 1297 parçayla ölçüldü, bütün sorgu veritabanında yaklaşık 4 ms. Bugün 767 parça var, yani sonuç değişmez.

- **GIN (kelimeler): var.** Kelimeden parçaya giden ters index. "VPD" için 1,74 ms yerine 0,02 ms. Çok geçen kelimede ("Bewerbung") PostgreSQL index'i kullanmaz, çünkü zaten tablonun büyük kısmını okuyacaktır.
- **HNSW (vektör): yok.** Tam arama yaklaşık 3 ms. 20 kat büyük kopyada HNSW 33 ms'yi 0,5 ms'ye indirdi, ama 30 sonuçtan 2'sini kaçırdı. On binlerce parçaya çıkınca yeniden bakılır.

### EXPLAIN ANALYZE nasıl okunur

`Seq Scan`: tablo baştan sona okundu. `Bitmap Index Scan on chunks_words`: önce index'ten satırlar bulundu. `actual time`: gerçek süre, `cost`: planlayıcının tahmini.

İlk yazdığımız sorguda index hiç kullanılmıyordu. Metin ve vektörler önce `WITH` ile geçici bir sonuca kopyalanıyordu, geçici sonucun index'i olmaz. Artık orada yalnızca id'ler var.

## Alternatifleri

- **Soruyu LLM'e çevirtmek:** sözlükte olmayan kelimeleri de kapsar, ama her soruda bir istek daha harcar. Gemini anahtarı gelince sözlükle karşılaştırılabilir.
- **Reranker:** ilk 30'u ikinci bir modelle yeniden sıralamak. CPU'da yavaş; karşılaştırma soruları düzelmezse denenebilir.
- **Daha büyük embedding modeli:** e5-small küçük bir model, Türkçe-Almanca eşleşmede zayıf kalan yer burası olabilir.

## Mülakatta sorulabilir

- **Neden yalnızca vektör araması değil?** Kontrol setinde tek başına 11/24, kelime aramasıyla 17/24.
- **RRF neden puanları toplamıyor?** İki puanın ölçeği farklı; normalleştirmek her sorguda başka davranır. Sıra her zaman karşılaştırılabilir.
- **Ayar setinde 22, kontrolde 17. Hangisini söylersin?** 17. Ayar setine bakarak karar verdik, yani o sayı kendi sorularımıza uydu.
- **HNSW neden yok?** Yaklaşık arama hız için doğruluktan verir. 3 ms'lik sorguda kazanacak bir şey yok.
- **Sözlük genişledikçe ne olur?** Elle bakım ister ve iki anlamlı kelimeler yanlış eşleşebilir ("not" hem puan hem İngilizce bir kelime).

## Almanca ve İngilizce sorular (2 Ocak 2027)

`config/search.yaml` içindeki sözlük artık üç dilde. Ayrı listeler yapmadım, çünkü site Almanca açılıyor ve Almanca ekranda Türkçe soru yazan da olacak.

Zor olan ortak kelimelerdi: "not" Türkçede puan, İngilizcede "değil". Böyle kelimeler yalnızca soruda açıkça yabancı bir kelime ("the", "ich") varsa yok sayılır. "noter" ise artık "not" sanılmıyor; iki kelime aynı başlıyorsa uzun olan geçerli.

24'er soruluk iki kontrol setinde Hit@5 değişmedi (23/24 ve 22/24). Almanca ve İngilizce için 62 soruluk test yalnızca konunun ve üniversitenin doğru anlaşıldığına bakıyor; bu dillerde Hit@5 ölçülmedi.

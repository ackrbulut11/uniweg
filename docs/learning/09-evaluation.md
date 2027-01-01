# B8: Ölçüm (evaluation)

Kod: `backend/app/evaluation/answers.py` · Sorular: `data/eval/questions.yaml`

```powershell
uv run python -m app.evaluation.answers           # 38 soru, günlük kullanım
uv run python -m app.evaluation.answers --final   # 50 sorunun hepsi, yalnızca en sonda
uv run python -m app.evaluation.answers --resume  # kota dolup yarıda kalan ya da cevaplanamayan sorulara devam
uv run python -m app.evaluation.answers --new     # yarım kalan ölçümü silip baştan başla
uv run python -m app.evaluation.answers --human   # senin puanların ile LLM hakemi karşılaştır
```

## Sorular

50 soru: 16 doğrudan, 12 tamamen Türkçe, 8 karşılaştırma, 8 belgede olmayan, 6 çelişkili ya da eski. 12'si `held_out`: en sona kadar çalıştırılmaz.

Soruları aramanın kodunu görmeyen ayrı bir yapay zekâ yazdı. Her alıntının kaynakta olduğunu Python kontrol ediyor, ama **cevapların doğruluğunu sen onaylayacaksın**: kontrol ettiğin soruya `approved: true` ekle.

## Ne ölçülüyor

| Ölçü | Soru | Hedef |
|---|---|---|
| Hit@5 | Cevabı taşıyan parça ilk 5'te mi? | %90 |
| Faithfulness | Cevaptaki cümleleri kaynak destekliyor mu? | 0,90 |
| Belgede yok → "bulamadım" | Cevap yoksa bunu söylüyor mu? | 7/8 |
| Cevabı varken "bulamadım" | Gereksiz yere çekiniyor mu? | hedef yok, izleniyor |

Son ölçü olmadan her şeye "bulamadım" diyen bir sistem iyi görünürdü.

Faithfulness'a bir LLM hakem puan verir. Hakeme de güvenilemeyeceği için 20 cevabı sen de puanlarsın (`data/eval/results/human_check.yaml`, hakemin kararı orada yazmaz) ve `--human` ikinizin ne kadar anlaştığını gösterir.

## İlk sonuç (1 Ocak 2027, onaysız 38 soru)

| Tür | Hit@5 |
|---|---|
| Doğrudan | 10/12 |
| Tamamen Türkçe | 6/9 |
| Karşılaştırma | 3/6 |
| Çelişkili ya da eski | 2/5 |
| **Toplam** | **21/32 (%66)** |

Belgede cevabı olmayan 6 soru Hit@5'e girmez. Cevapların kendisi ölçülmedi, çünkü API anahtarı yok.

**Hedef tutmadı, ama sebebi belli.** Doğru parça kaçıncı sıraya kadar bulunuyor:

| İlk kaç parça | 5 | 10 | 15 | 20 | 30 |
|---|---|---|---|---|---|
| Bulunan | 21/32 | 25/32 | 28/32 | 30/32 | 31/32 |

Arama doğru parçayı buluyor, ama yeterince üste koyamıyor. Sıradaki deney bu yüzden **reranker**: ilk 30 parçayı soruyla birlikte okuyan ikinci bir model yeniden sıralar. Sözlüğe kelime eklemek bu sorunu çözmez.

## Deney 1: reranker (`BAAI/bge-reranker-v2-m3`)

Tek değişiklik: aramanın getirdiği ilk 30 parçayı (karşılaştırmada 55-88) reranker yeniden sıraladı. Aynı 32 soru.

| Tür | Önce | Reranker ile |
|---|---|---|
| Doğrudan | 10/12 | 11/12 |
| Tamamen Türkçe | 6/9 | 7/9 |
| Karşılaştırma | 3/6 | 3/6 |
| Çelişkili ya da eski | 2/5 | 4/5 |
| **Toplam** | **21/32 (%66)** | **25/32 (%78)** |
| Ek süre, soru başına | yok | ortalama 49 saniye |

**Karar: uygulamaya eklenmedi.** Sıralama düzeliyor, ama bu bilgisayarın işlemcisinde (ekran kartı kullanılmadan, int8'e küçültülmüş modelle) bir cevap için bir dakikaya yakın beklemek gerekir. Süre, bilgisayar başka iş de yaparken ölçüldü; boşken de parça başına 1 saniyenin üzerindeydi. Ayrıca %90 hedefi yine tutmuyor.

Bu, sorunun sıralamada olduğunu doğruluyor.

## Deney 2: küçük reranker (`cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`)

Aynı parçalar, aynı 32 soru.

| Tür | Önce | Yalnızca reranker | İki sıralama birlikte |
|---|---|---|---|
| Doğrudan | 10/12 | 11/12 | 11/12 |
| Tamamen Türkçe | 6/9 | 6/9 | 7/9 |
| Karşılaştırma | 3/6 | 2/6 | 4/6 |
| Çelişkili ya da eski | 2/5 | 3/5 | 2/5 |
| **Toplam** | **21/32 (%66)** | **22/32 (%69)** | **24/32 (%75)** |

Ek süre soru başına ortalama 6 saniye (bilgisayar başka iş de yaparken).

**Karar: şimdilik eklenmedi.** En iyi sonuç 3 soruluk bir fark; 32 soruda bu tesadüf olabilir. "Birlikte" seçeneğini de sonuçlara bakarak seçmiş oluruz. Gemini çalışınca asıl soru ölçülecek: cevabın doğruluğu artıyor mu? Artıyorsa 6 saniyeye değer.

## Deney 3: modelsiz iyileştirme

Üniversite ve program adlarını aramadan çıkarmak, Türkçe ekleri atmak, kelime sırasını iki kat saymak ve bir kaynağın listeyi doldurmasını önlemek: **21/32'den 26/32'ye (%81)**. Ek süre yok. İki reranker'dan da iyi, üstelik bedava. Sayı iyimser, sebebi `07-retrieval.md` içinde.

**Karar: eklendi.**

## Yarım ya da boş cevap

Model cevabı keserse LangChain bunu normal metin gibi verir. Yarım kalmış bir "2.5" JSON'da "2" olarak okunabilir. Artık modelin "bitti" işareti yoksa cevap hata sayılır, hiçbir şey kaydedilmez. Ölçümde böyle bir soru yanlış değil "ölçülemedi" diye sayılır ve sayısı raporda yazar.

Kota dolarsa komutlar sunucunun istediği süre kadar bekler, en çok 3 kez dener. Soru sorma sayfası beklemez, hemen söyler.

## Ölçerken bulunan hata

Yönetmeliklerde cümle numarası cümleye yapışık yazılıyor: "2Die Sprachkenntnisse sind nachzuweisen". Alıntı kontrolü baştaki rakam yüzünden doğru alıntıyı reddediyordu. Kaynaklarda böyle 332 yer var; düzeltilmeseydi Gemini'nin yönetmeliklerden aldığı birçok doğru değer boşuna atılacaktı.

## Mülakatta sorulabilir

- **Neden 12 soru saklı?** Ayarları gördüğümüz sorulara göre yaparız. Hiç görmediğimiz sorular, sistemin yeni bir kullanıcıda nasıl çalışacağını söyler.
- **B6'da %71, burada %66. Hangisi doğru?** İkisi de küçük bir örnek; 24 ve 32 soruda birkaç soruluk fark tesadüf olabilir. Yeni set çelişkili soruları da içerdiği için daha zor.
- **LLM hakeme neden güveniyorsun?** Tek başına güvenmiyorum. 20 cevabı insan da puanlıyor; anlaşma düşükse hakemin sayısı kullanılmaz.
- **Recall@30 ile Hit@5 arasındaki fark ne anlatır?** Yüksek recall, düşük Hit@5: sorun bulmakta değil, sıralamada.

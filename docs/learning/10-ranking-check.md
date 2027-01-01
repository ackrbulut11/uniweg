# B5: Sıralamayı uydurma profillerle sınamak

## Ne yapıldı

30 uydurma master profili (15'i TAÜ dışından), `data/eval/profiles.yaml`. Her biri bir kuralın sınırına denk geliyor: tam 2,5 not, 2,515 not, 179 ve 180 AKTS, bir eksik matematik AKTS'si, 4-3-4-3 TestDaF, boş profil.

İki ayrı kontrol var:

| Kontrol | Programlar | Ne arıyor |
|---|---|---|
| ÖRNEK | 5 uydurma program, bütün şartları belli | Durum, elle yazılan beklentiyle aynı mı? |
| Gerçek | 10 gerçek program | Şartı tutmayan biri "tutuyor" görüyor mu? |

```powershell
cd backend
uv run python -m app.evaluation.ranking data/answer_key/master-taslak.yaml
```

Dosya adı verilmezse veritabanındaki onaylı değerler kullanılır.

## Sonuç (1 Ocak 2027, şartlar onaysız taslaktan)

| | Şartı tutmayan eşleşme | Yanlış "tutuyor" | Açıkça "eksik" ya da "elendi" |
|---|---|---|---|
| ÖRNEK programlar | 30 | 0 | 30 |
| Master, 8 program | 61 | 0 | 59 |
| Bachelor, 1 program | 3 | 0 | 3 |
| Doktora, 1 program | 2 | 0 | 2 |

Kalan 2 eşleşme "belirsiz": UTN sınav puanı istiyor, profilde ise yalnızca "B2" yazıyor.

Onaylı değerlerle (master, bachelor, doktora birlikte): 66 eşleşmede yanlış "tutuyor" 0, açıkça "eksik" ya da "elendi" 64.

Bu sayılar **kuralların** doğru çalıştığını gösterir, şartların doğru çıkarıldığını değil. Kuralları, beklentileri ve şart taslağını aynı yapay zekâ yazdı; aynı yanlış anlama üçünde de olabilir. Bağımsız kontrol senin onayın. Cevap anahtarı onaylanınca ve Gemini çalışınca yeniden ölçülecek.

**Görülen başka bir şey:** gerçek programların hiçbiri kimse için "tutuyor" olmadı. Her programda en az bir şart ya kaynakta yazmıyor ya da yoruma açık (örneğin Würzburg'da 2,5'ten kötü not elenmiyor, sınava giriyor). Uygulama bilmediğini söylediği için doğru davranış bu. Ama listede çok "belirsiz" göreceksin; asıl bilgi her şartın yanındaki açıklamada.

## Neden "tutuyor" hatası diğerlerinden önemli

"Belirsiz" ya da yanlış bir "eksik" seni kaynağa baktırır. Yanlış bir "tutuyor" ise boşa başvuru ve kaçan bir son tarih demek. Bu yüzden onaysız, eksik ya da yoruma açık tek bir şart programın "tutuyor" olmasını engeller.

## Alternatif

Rastgele yüzlerce profil üretmek (property-based testing) de olurdu. Ama o zaman beklenen sonucu yine kod hesaplardı ve aynı hatayı iki kez yapabilirdik. Burada beklentiler elle yazıldı.

## LangChain'in payı

Yok. Sıralama düz Python, LLM hiç çağrılmıyor.

## Mülakatta sorulabilir

- **Testin kendisi yanlışsa?** Beklentiler kod çalıştırılmadan, şartlar okunarak yazıldı. İkisi uyuşmazsa hangisinin yanlış olduğuna kaynakla bakılır.
- **Bugünün tarihi neden sabit?** "Son gün bugün" ve "dün geçti" durumları yarın da aynı sonucu versin diye (15 Ocak 2027).
- **Sıfır hata neyi kanıtlamaz?** Denenmemiş bir durumu ve yanlış çıkarılmış bir şartı. Girdi yanlışsa kural doğru çalışıp yanlış sonuç verir.

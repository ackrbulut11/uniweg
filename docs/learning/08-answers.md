# B7: Kaynaklı cevaplar

Kod: `backend/app/rag/ask.py`, `backend/app/rag/facts.py`, `backend/app/domain/claims.py`, `backend/app/domain/contradictions.py`

## Akış

```text
soru ──> onaylı tablodan ilgili değerler ─┐
     └─> sayfalardan parçalar (B6) ───────┴─> prompt ──> model
                                                          │ her satır: bir cümle + [kaynak no]
        gösterilen cevap <── Python kontrolleri <─────────┘
```

Model cevabı yazar, neyin gösterileceğine Python karar verir.

## Python'un yaptığı üç kontrol

1. **Kaynak:** Her satır var olan bir kaynağı göstermeli. Göstermiyorsa satır silinir.
2. **Sayı ve tarih:** Satırdaki sayı, tarih ve dil düzeyi, gösterdiği kaynakta geçmeli. "15 Temmuz" için kaynakta "15. Juli" ya da "15.07." aranır. Geçmiyorsa satır silinir ve kaç satır silindiği söylenir.
3. **Çelişki:** Onaylı değerle sayfadaki farklıysa ikisi de gösterilir. Hangisinin doğru olduğuna program karar vermez.

Geriye satır kalmazsa cevap "Bunu kayıtlı kaynaklarda bulamadım" olur.

## Onaylı tablo neden önce

Tablodaki değeri bir insan alıntısıyla karşılaştırdı, parçayı ise arama seçti. `config/search.yaml` içindeki `fields` listesi sorunun hangi alanla ilgili olduğunu söyler: "ücret" → `tuition_non_eu`. Yalnızca **onaylı** değerler girer. "Almanca veya İngilizce" gibi şartlarda satıra diğer seçenek de yazılır.

## Gerçek çıktı (ÖRNEK veriyle, A'nın sayfası deneme için değiştirildi)

```text
Soru: ÖRNEK A'da öğrenim ücreti ne kadar?
[1] Onaylı değer: Ücretsiz   "Studiengebühren werden nicht erhoben, ..."
Kaynaklar farklı söylüyor olabilir:
    Onaylı değer: Ücretsiz. Sayfada: "Die Studiengebühren betragen 900 Euro pro Semester." [4]
```

## Sınırları

- Sayı kontrolü cümlenin **anlamını** kontrol etmez. Kaynakta "180 ECTS" varken model "180 AKTS gerekmez" derse yakalanmaz. Bunu B8'deki faithfulness ölçümü gösterecek.
- Çelişki kontrolü altı konuya bakar: ücret, başvuru tarihleri, not, İngilizce, Almanca, toplam AKTS. Konunun adını söylemeyen cümleyi kaçırır. Her farklı sayıda uyarmak yerine bunu seçtik; yoksa uyarılar okunmaz hale gelir.
- Cevapların kalitesi Gemini ile henüz ölçülmedi. Testler sabit cevap veren sahte modelle çalışıyor.

## LangChain'in payı

`PROMPT | model | StrOutputParser()`: prompt'u doldurur, modele gönderir, cevabı düz metne çevirir. Kontrollerin hepsi kendi Python kodumuz.

## Alternatifleri

- **Structured output:** Model `{cümle, kaynaklar}` listesi döndürür, satır ayırmaya gerek kalmaz. Anahtarsız çalışan sahte model bunu desteklemiyor; satır başına bir cümle aynı işi görüyor.
- **İkinci bir LLM'e kontrol ettirmek:** Anlam hatalarını da yakalar, ama kendisi de yanılır ve her soruda bir istek daha harcar.

## Mülakatta sorulabilir

- **Hallucination'ı nasıl önlüyorsun?** Önlemiyorum, göstermeden önce yakalamaya çalışıyorum: kaynağı olmayan ya da sayısı kaynakta geçmeyen cümle silinir. Anlam hatası hâlâ mümkün, onu ölçmek gerekir.
- **Neden modele "emin değilsen söyleme" demek yetmiyor?** Prompt bir ricadır, garanti değildir. Python kontrolü her cevapta aynı şekilde çalışır.
- **Çelişkide neden birini seçmiyorsun?** Onaylı değer eskimiş, sayfa yeni olabilir; tersi de mümkün. Yanlış seçim başvuruyu kaçırtır.
- **Prompt injection'a karşı ne var?** Sayfa metni `<source>` etiketleri içinde, metin bu etiketi kapatamaz. Model yine de kanarsa kaynaksız satırlar silinir, modelin çağırabileceği bir araç da yok.

## Üç dilde cevap (2 Ocak 2027)

Prompt'ta yalnızca son kural değişir: cevap ekranın dilinde yazılır. Türkçe prompt harfi harfine aynı kaldı, bunu bir test kontrol ediyor.

Sayı kontrolü de üç dilde çalışır: "15. Juli 2027", "July 15, 2027", "2.5" ve "2,5". Bunu yaparken iki hata çıktı: İngilizce "2.5" 2 Mayıs sanılıyordu, "may" fiili de Mayıs ayı. İkisi de doğru satırları sildirirdi.

Almanca ve İngilizce cevapların kalitesi henüz ölçülmedi.

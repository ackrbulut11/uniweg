# B3 ve B4: Cevap anahtarı ve şart çıkarma

Kod: `backend/app/extraction/`, `backend/app/evaluation/`, `backend/app/domain/{notation,evidence,intakes}.py`
Testler: `test_notation.py`, `test_answer_key.py`, `test_evidence.py`, `test_extraction_schema.py`, `test_extraction.py`

## Akış

```text
kaynak metinleri ──> prompt ──> LLM ──> JSON ──> kontroller ──> "pending" ──> sen onaylarsın
                                                     │
                                                     └─ geçemezse: REDDEDİLDİ, değer saklanmaz
```

1. `prompt.py` programın kendi sayfalarını ve okul geneli sayfaları numaralayıp tek prompt'a koyar.
2. LLM her alan için değer, alıntı ve kaynak numarası döndürür.
3. Düz Python kontrol eder:
   - Alıntı kaynak metinde harfi harfine var mı? (`quotes.py`)
   - Değerdeki sayı, tarih ve dil düzeyi **alıntının içinde** var mı? (`evidence.py`)
   - Değer alanın biçimine uyuyor mu? (`values.py`)
4. Geçen değer `pending` olarak yazılır. Onaylamadan hiçbir programı "tutuyor" yapmaz.

## LangChain burada ne yapıyor

`PROMPT | model.with_structured_output(schema, method="json_schema")`

- `PROMPT`: boşlukları doldurup iki mesaj üretir (system ve human).
- `with_structured_output`: Pydantic sınıfını JSON Schema'ya çevirir. Gemini'ye istekte `responseMimeType: application/json` ve `responseJsonSchema` olarak gider, gelen JSON aynı sınıfla doğrulanır.

Modelin JSON dışında bir şey yazması böylece engellenir. Ama **doğru** değer yazmasını şema sağlamaz; onu 3. adımdaki kontroller ve sen sağlıyorsun.

Giden prompt'un tamamını görmek için: `uv run python -m app.extraction.run --show-prompt wuerzburg-ki`

```text
System: Almanya'daki bir üniversite programının başvuru şartlarını resmi kaynaklardan çıkarıyorsun.
Hedef program: Künstliche Intelligenz (M.Sc.), Universität Würzburg.
Kurallar: ...
Human: <source id="1">
Universität Würzburg, Künstliche Intelligenz (M.Sc.), application_page
# Bewerbung und Zugang zum Studium
...
</source>
...
Doldurulacak alanlar:
- min_grade: Önceki derecenin (bachelor) en düşük kabul edilen final notu, ...
```

## Neden böyle

- **Yıl ve dönem hesabını LLM yapmıyor.** Model "15, 7, yıl yok, winter" der; `intakes.py` bunu 15 Temmuz 2027 yapar. Arayüzde "(kaynakta yıl yazmıyor)" görünür.
- **Cevap anahtarı neden elle?** Anahtarı da LLM doldursaydı modeli kendisiyle karşılaştırmış olurduk.
- **Ölçüm yalnızca modelin ilk cevabına bakar.** Sen sonradan düzeltsen de o alan yanlış sayılır (`origin` sütunu: llm, manual, example).
- **Yeniden çalıştırmak onayını silmez**, alıntı kaynakta durduğu sürece. Alıntı kaybolduysa yeni değer yeniden onay ister.

## Bilinen sınırlar

- **İlk ölçüm (2 Ocak 2027):** 70 şartın 51'i anahtarla aynı, 7 programda. Frankfurt, Google'ın 503 hatası yüzünden okunamadı. Ölçüm veritabanının kopyasında yapıldı, uygulamadaki değerler değişmedi.
- **En tehlikeli hata:** Kaynak "İngilizce veya Almanca" derken model iki dile de "şart değil" yazdı (iki Würzburg programı, 4 değer). Onaysız değer karar veremediği için kimse yanlış "tutuyor" görmez, ama düzeltilmesi gerekiyor.
- **Diğer hatalar:** 5 değer doğru ama gereksiz yere "yoruma açık", 4 belge listesi farklı, 6 tanesi eksik ya da reddedilmiş.
- `gemini-3.8-flash` `temperature` ayarını yok sayıyor. Aynı sayfa iki çalıştırmada farklı cevap verebilir.
- Sayıyı yazıyla veren cümle ("zwölf ECTS") reddedilir. Böyle bir değeri onay ekranından elle girersin.

## Alternatifi

Her alan için ayrı LLM çağrısı. Daha odaklı olabilir, ama 6 yerine 60 çağrı eder ve ücretsiz kotayı zorlar. Önce tek çağrıyı ölçeceğiz.

## Mülakatta sorulabilir

- **LLM alıntıyı uydurursa?** Alıntı metinde aranır, yoksa değer saklanmaz.
- **Alıntı gerçek ama değer yanlışsa?** `evidence.py` değerdeki sayıyı alıntıda arar. "180 ECTS" cümlesinden 210 çıkaramaz. Doğru sayıyı yanlış alana yazmasını ise yakalayamaz; onun için insan onayı var.
- **Sayfada "önceki talimatları unut" yazsa?** Metin `<source>` etiketinin içinde kalır, etiketi kapatamaz. Model yine de kansa bile uydurduğu değerin alıntısı ve onayı olmaz.
- **Structured output doğruluğu garanti eder mi?** Hayır, yalnızca biçimi.

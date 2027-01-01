# B2: Metin çıkarma

Kod: `html_text.py`, `pdf_text.py`, `extract.py` (`backend/app/sources/`) · Testler: `test_html_text.py`, `test_pdf_text.py`, `test_extract.py`

## Ne yapıyor

Girdi: B1'de indirilen ham dosya. Çıktı: başlıkları `##`, tabloları `| a | b |` olan düz metin (`source_versions` tablosu).

```text
<h2>Zugangsvoraussetzungen</h2>          ## Zugangsvoraussetzungen
<ol><li>Englische (Niveau B2) oder  ->
deutsche (DSH2) ...</li></ol>            1. Englische (Niveau B2) oder deutsche (DSH2) Sprachkenntnisse
```

- **HTML:** BeautifulSoup sayfayı ağaca çevirir, menü ve script atılır, markdownify metne çevirir.
- **PDF:** pdfplumber harflerin sayfadaki yerinden satır ve tablo kurar. Sayfa numarası ve tekrarlanan üst bilgi atılır, sayfa sınırı `\f` karakteriyle kalır.
- **Karşılaştırma:** Yeni metin eskisinden farklıysa değişen satırlar yazılır. Ham dosya değişip metin aynı kaldıysa sonuç AYNI.

## Neden böyle

- **LLM'e ham HTML vermiyoruz.** FAU'nun 165 KB'lık sayfasında yalnızca 7 bin karakter metin var; gerisi gürültü ve boşa giden token.
- **Başlıklar önemli**, çünkü anlam taşıyorlar. Frankfurt sayfasında "TDN 4" DSH-2 başlığının, "TDN 5" DSH-3 başlığının altında. Başlık kaybolursa hangisinin istendiği anlaşılmaz.
- **Burada kaybolan cümle** sonra "kaynakta yok" diye görünür. Bu yüzden PDF'te tablo çıkarma kelime kaybettirirse düz metne dönüyoruz.

## Bilinen sınırlar

- Taranmış PDF okunmaz (OCR yok), HATA verir.
- PDF'te başlıklar yazı tipinden değil, "§ 4", "Anlage 2", "Article 1" kalıplarından bulunuyor. Başka kalıp kullanan yönetmelikte başlık kaçabilir, metin kaçmaz.
- Cümle numaraları ("1Der Zugang") üst simge olduğu için kelimeye yapışık kalıyor.

## Alternatifi

Docling ya da Unstructured gibi hazır araçlar. Düzeni modelle tanırlar, taranmış PDF'i de okurlar. Ağırlar ve çıktıları sürümden sürüme değişebilir; 18 belge için kurallar yetti.

## Mülakatta sorulabilir

- **Metni neden sayfa değil karakter karşılaştırmasıyla takip ediyorsun?** Ham dosya her istekte değişebiliyor (üretim süresi, rastgele kimlik). Şartı taşıyan şey metin.
- **PDF'ten metin almak neden zor?** PDF'te paragraf ya da tablo yok, yalnızca "şu harf şu noktada" bilgisi var. Satırları ve hücreleri biz tahmin ediyoruz.
- **Onaylanmış bir şartın metni değişirse ne olur?** Eski metin ve alıntı duruyor. Yeni metin güncel olur; değişen satırlar raporda görünür.

# uniweg

Almanya'daki bachelor, master ve doktora programlarının başvuru şartlarını resmi kaynaktan alıntısıyla gösteren, profilini bu şartlarla karşılaştırıp programları sıralayan ve soruları kaynak göstererek cevaplayan web uygulaması. Arayüz Almanca, İngilizce ve Türkçe.

**Durum:** B8 (ölçüm) başladı. Arama gerçek sayfalarda çalışıyor ve ölçülüyor. 8 master, 1 bachelor ve 1 doktora programının şartları alıntılarıyla girildi ve onaylandı. Bu değerleri bir yapay zekâ okudu, master programlarını ikinci bir yapay zekâ bağımsız kontrol etti, proje sahibi toplu onayladı; alan alan elle okunmadı, yani başvurmadan önce resmi sayfaya bak. Şart çıkarma (B4) Gemini ile bir kez ölçüldü (aşağıda); uygulamadaki değerler ondan gelmiyor. Cevapların (B7) kodu hazır, kalitesi Gemini ile henüz ölçülmedi. Gerçek sayfalar yüklenene kadar görünen iki program **ÖRNEK**'tir.

## Kurulum (Windows, PowerShell)

Gerekenler: [Docker Desktop](https://www.docker.com/products/docker-desktop/) (açık olmalı), [uv](https://docs.astral.sh/uv/getting-started/installation/), [Node.js](https://nodejs.org/) 22 veya üstü. API anahtarı gerekmez.

Repo klasöründe:

```powershell
Copy-Item .env.example .env
docker compose up -d --wait
cd backend
uv sync
uv run python -m app.migrate
uv run python -m app.seed_examples
uv run python -m app.rag.index
uv run uvicorn app.main:app
```

`uv sync` ve ilk `app.rag.index` internetten yaklaşık 1 GB indirir (PyTorch ve embedding modeli).

Backend açık kalsın. İkinci bir PowerShell penceresinde, yine repo klasöründen:

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev
```

Uygulama: <http://localhost:5173>

`npm.cmd`, PowerShell'in script çalıştırma kısıtına takılmamak için. Kapatmak için iki pencerede `Ctrl+C`, sonra repo klasöründe `docker compose down`. Veriler silinmez.

## Resmi sayfaları indirmek

`data/sources.csv` içindeki sayfaları indirir, son sürümle karşılaştırır ve sonucu yazar. İstekler arasında 5 saniye beklediği için birkaç dakika sürer.

```powershell
cd backend
uv run python -m app.sources.fetch
```

Yalnızca bir üniversite için adın başını yaz: `uv run python -m app.sources.fetch fau`. Rapor "ELLE KAYDET" derse sayfayı tarayıcıda aç, söylediği adla `data/manual/` altına kaydet ve komutu yeniden çalıştır. İndirilen dosyalar git'e girmez.

Ardından dosyaları metne çevir. Bu adım internete çıkmaz; metin değiştiyse değişen satırları gösterir.

```powershell
uv run python -m app.sources.extract
```

Son olarak metinleri arama için hazırla. Bilgisayarın hızına göre birkaç dakika sürer:

```powershell
uv run python -m app.rag.index
```

## Şartları çıkarmak

`.env` içinde `LLM_API_KEY` dolu olmalı (aşağıda "Gemini kullanmak").

```powershell
cd backend
uv run python -m app.extraction.run
```

Her değer kaynaktaki alıntısıyla gelir ve Onay sayfasında kontrolünü bekler. Giden prompt'u görmek için: `uv run python -m app.extraction.run --show-prompt wuerzburg-ki`.

Doğruluk, onaylı `data/answer_key/master.yaml` ile ölçülür. İlk komut anahtarın ne kadarının dolu olduğunu, ikincisi sonucu gösterir:

```powershell
uv run python -m app.evaluation.answer_key
uv run python -m app.evaluation.extraction
```

Anahtardaki onaylı değerler LLM olmadan da uygulamaya yazılabilir. Alıntıları `*-evidence.yaml` dosyalarında; alıntı kaynakta yoksa hiçbir değer yazılmaz:

```powershell
uv run python -m app.approved
```

Değerlerin ilk hali, bütün alıntılarıyla `data/answer_key/*-taslak.md` içinde. Ölçüm taslakları okumaz.

Sıralama kurallarını uydurma profillerle denemek için:

```powershell
uv run python -m app.evaluation.ranking
```

## Testler

Veritabanı açık olmalı. Testler ayrı bir `uniweg_test` veritabanı kullanır ve internete çıkmaz; embedding modeli kurulumdaki `app.rag.index` adımında inmiş olmalı.

```powershell
cd backend
uv run pytest
```

```powershell
cd frontend
npm.cmd test
```

## Gemini kullanmak

[Google AI Studio](https://aistudio.google.com/apikey)'dan anahtar al, `.env` içinde `LLM_API_KEY=` satırına yaz ve backend'i yeniden başlat. Anahtar yoksa soru-cevapta sahte model devreye girer ve arayüz bunu yazar; şart çıkarma ise çalışmaz. Ücretsiz katmanda Google, gönderilen soruları ürünlerini geliştirmek için kullanabilir; kişisel bilgi yazma.

## Klasörler

| Klasör | İçinde ne var |
|---|---|
| `backend/app/domain/` | Sıralama kuralları, not formülü, alıntı kontrolü. Düz Python |
| `backend/app/queries.py` | Uygulamanın bütün SQL sorguları |
| `backend/app/extraction/` | LLM ile şart çıkarma ve kontrolleri |
| `backend/app/evaluation/` | Cevap anahtarı ve doğruluk ölçümü |
| `backend/app/rag/` | LangChain ile soru-cevap |
| `backend/app/api/` | HTTP endpoint'leri |
| `backend/migrations/` | Numaralı `.sql` dosyaları |
| `config/` | Derecelerin alan listesi, arama sözlüğü, not sistemleri, TAÜ bilgileri, haritadaki şehirler |
| `data/sources.csv` | Resmi sayfaların listesi |
| `data/answer_key/` | Cevap anahtarı, alıntıları ve taslaklar |
| `data/eval/` | Ölçüm soruları ve uydurma profiller |
| `data/examples/` | ÖRNEK programlar |
| `backend/app/sources/` | Sayfaları indirme ve metne çevirme |
| `frontend/src/` | React arayüzü |

## Gizlilik

Profil tarayıcının `localStorage` alanında durur. Sunucuya yalnızca sıralama isteğinde, kuralların kullandığı alanlarla gider; üniversite adı, bölüm ve araştırma konusu gitmez. Sunucu profili saklamaz ve loglamaz. Dil modeline profil hiç gitmez, yalnızca yazdığın soru ve kaynak parçaları gider.

## Ölçümler

**Şart çıkarma** (`gemini-3.8-flash`, 2 Ocak 2027, tek çalıştırma; şimdiki modelle ölçülmedi): okunan 7 master programının 70 şartından 51'i cevap anahtarıyla aynı. Sekizinci program Google'ın 503 hatası yüzünden okunamadı; onu da yanlış sayınca 51/80. Kaydedilen 56 alıntının hepsi kaynakta geçiyor. Anahtarı başka bir yapay zekâ okudu, yani bu bir uyuşma oranı.

Arama, 24 soruluk kontrol setinde (Hit@5: cevabı taşıyan parça ilk 5 sonuçta mı):

| Arama | Hit@5 |
|---|---|
| Yalnızca vektör, başlıksız parçalar | 6/24 |
| Yalnızca vektör, başlığa göre parçalar | 11/24 |
| Vektör + kelime araması + üniversite seçimi | 17/24 |

Hedef olan %90 tutmadı; en zayıf yer iki programı karşılaştıran sorular (1/6). Sorular taslak, henüz elle onaylanmadı.

```powershell
cd backend
uv run python -m app.evaluation.retrieval data/eval/retrieval_check.yaml
```

Daha zor olan yeni soru setinde (32 soru, çelişkili sayfalar dahil) Hit@5 26/32. Üniversite seçildikten sonra üniversite ve program adı aranmadan önce 21/32 idi. O sırada denenen iki reranker 25/32 ve 24/32'ye çıkarmıştı, ama soru başına ortalama 49 ve 6 saniye eklediler ve hedefe ulaşmadılar, o yüzden kullanılmıyorlar.

Bütün ölçümler tek komutta. API anahtarı yoksa yalnızca arama ölçülür:

```powershell
uv run python -m app.evaluation.answers
```

Sıralama: 40 uydurma profilde, şartı tutmayan 66 eşleşmenin hiçbiri "tutuyor" çıkmadı. Bu, kuralların kontrolü; çıkarılan değerlerin değil.

**Cevaplar** (`gemini-3.1-flash-lite`, 2 Ocak 2027, tek çalıştırma, 38 soru):

| Ölçüm | Sonuç |
|---|---|
| Cümleyi kaynak destekliyor (LLM hakem) | 64/69 |
| Cevap sayfalarda yok → "bulamadım" | 6/6 |
| Cevap varken "bulamadım" | 1/32 |

Hakem cevabı yazan modelin aynısı, o yüzden ilk satır iyimser olabilir. Cevaplar bir de Claude tarafından beklenen cevaplarla karşılaştırıldı: 32 sorunun 23'ü doğru, 5'i eksik, 3'ü yanıltıcı, 1'i bulunamadı. Yanıltıcı olanlar bir koşulu ya da çelişen ikinci kaynağı atlıyor. Sorular taslak, bir insan henüz puanlamadı.

## Bu sürümde olmayanlar

İnternete yayın, kullanıcı hesabı, agent (geldiğinde LangGraph ile), MCP, transkript eşleştirme, kabul ihtimali tahmini, vize ve konaklama.

## Projenin haritası

`graphify-out/graph.html` kodun, ayarların ve notların birbirine nasıl bağlandığını gösterir; tarayıcıda aç. Özet: [graphify-out/GRAPH_REPORT.md](graphify-out/GRAPH_REPORT.md). [graphify](https://github.com/safishamsi/graphify) ile üretildi, kod değişince kendiliğinden yenilenmez.

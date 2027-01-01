# uniweg

Almanya'daki bachelor, master ve doktora programlarının başvuru şartlarını resmi kaynaktan alıntısıyla gösteren, profilini bu şartlarla karşılaştırıp programları sıralayan ve soruları kaynak göstererek cevaplayan web uygulaması.

**Durum:** B2 (metin çıkarma). Gerçek programların sayfaları indiriliyor ve metne çevriliyor ama şartları henüz girilmedi. Şartları dolu görünen iki program **ÖRNEK**'tir, gerçek üniversite değildir. Gerçek başvuru kararı için henüz kullanma.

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

## Gemini kullanmak (isteğe bağlı)

[Google AI Studio](https://aistudio.google.com/apikey)'dan anahtar al, `.env` içinde `LLM_API_KEY=` satırına yaz ve backend'i yeniden başlat. Anahtar yoksa sahte model devreye girer ve arayüz bunu yazar. Ücretsiz katmanda Google, gönderilen soruları ürünlerini geliştirmek için kullanabilir; kişisel bilgi yazma.

## Klasörler

| Klasör | İçinde ne var |
|---|---|
| `backend/app/domain/` | Sıralama kuralları, not formülü, alıntı kontrolü. Düz Python |
| `backend/app/queries.py` | Uygulamanın bütün SQL sorguları |
| `backend/app/rag/` | LangChain ile soru-cevap |
| `backend/app/api/` | HTTP endpoint'leri |
| `backend/migrations/` | Numaralı `.sql` dosyaları |
| `config/` | Derecelerin alan listesi, not sistemleri, TAÜ bilgileri |
| `data/sources.csv` | Resmi sayfaların listesi |
| `data/examples/` | ÖRNEK programlar |
| `backend/app/sources/` | Sayfaları indirme ve metne çevirme |
| `frontend/src/` | React arayüzü |
| `docs/` | Kararlar ve öğrenme notları |

## Gizlilik

Profil tarayıcının `localStorage` alanında durur. Sunucuya yalnızca sıralama isteğinde, kuralların kullandığı alanlarla gider; üniversite adı, bölüm ve araştırma konusu gitmez. Sunucu profili saklamaz ve loglamaz. Dil modeline profil hiç gitmez, yalnızca yazdığın soru ve kaynak parçaları gider.

## Ölçümler

Henüz ölçüm yok. Retrieval ve cevap kalitesi B8'de ölçülüp buraya yazılacak.

## Bu sürümde olmayanlar

İnternete yayın, kullanıcı hesabı, agent (geldiğinde LangGraph ile), MCP, transkript eşleştirme, kabul ihtimali tahmini, vize ve konaklama.

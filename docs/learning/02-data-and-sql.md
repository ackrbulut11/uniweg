# Veri modeli ve SQL katmanı

Kod: `backend/migrations/001_init.sql`, `backend/app/queries.py`, `migrate.py`, `requirements.py`

## Tablolar

```
programs ──< requirements >── source_versions >── sources
                                    │
                                    └──< chunks (metin + 384 boyutlu vektör)
```

- `source_versions`: sayfanın bir andaki metni. Sayfa değişince yeni satır gelir, eskisi durur.
- `requirements.value` **JSONB**: her alanın şekli farklı (not, tarih, dil seçenekleri). Şekli Pydantic modelleri denetler (`domain/values.py`).
- `CHECK` kuralı: değeri olan satırın alıntısı ve kaynağı da olmak zorunda. Kodda hata olsa bile veritabanı kabul etmez.

## Bir değer nasıl kaydedilir

`record_requirement()` tek giriş kapısıdır: alan var mı → değerin şekli doğru mu → alıntı kaynak metinde var mı → eski satırı kapat, yenisini `pending` yaz. Son iki adım tek transaction.

## Migration

`schema_migrations` tablosu hangi dosyanın çalıştığını ve SHA-256 özetini tutar. Her dosya kendi transaction'ında çalışır: yarıda kalırsa hiçbir iz bırakmaz. Çalışmış dosya değiştirilirse script hata verir; değişiklik için yeni numaralı dosya eklenir.

## SQL injection

Değerler sorguya `%s` ile gider; psycopg metni ve değeri PostgreSQL'e ayrı yollar. Değer hiçbir zaman komut olarak okunmaz. `test_sql_in_a_value_is_stored_as_plain_text` bunu dener.

## Alternatifi

SQLAlchemy + Alembic. Büyük ekipte ilişki yönetimini kolaylaştırır. Burada sorgu sayısı az ve vektör araması zaten düz SQL istiyor.

## Mülakatta sorulabilir

- Connection pool neden var? (Her istekte yeni bağlantı açmak pahalı; PostgreSQL'de her bağlantı ayrı bir process.)
- JSONB yerine her alana sütun açsaydın ne olurdu?
- `WHERE superseded_at IS NULL` koşullu unique index ne sağlıyor?

# Sıralama motoru

Kod: `backend/app/domain/` · Testler: `backend/tests/unit/test_rules.py`, `test_ranking.py`

## Ne yapıyor

Girdi: profil + programların şartları. Çıktı: her şart için durum ve neden, her program için tek durum, sıralı liste.

1. `evaluate()` tek şarta bakar. Önce onay durumunu, sonra değeri kontrol eder.
2. `_apply_alternatives()` VEYA gruplarında en iyi sonucu gruba yayar.
3. Programın durumu en kötü şartınkidir.
4. `rank()` duruma, sonra tarihe göre sıralar.

Örnek: 3,05 ortalama, 4'lük sistem → `1 + 3 × (4 − 3,05) / (4 − 2) = 2,425`. Sınır 2,5 ise tutuyor.

## Neden böyle

- **LLM karar vermiyor.** LLM aynı girdiye farklı cevap verebilir ve "2,425 ≤ 2,4" gibi sınırlarda yanılabilir. Python fonksiyonu test edilebilir.
- **`Decimal`, `float` değil.** `0.1 + 0.2 == 0.3` float'ta yanlıştır; sınır değerde bu, başvuru kaçırtır.
- **Veritabanı bilmiyor.** Fonksiyonlar saf: aynı girdi, aynı çıktı. Testler bu yüzden milisaniyeler sürüyor.

## Alternatifi

Şartları SQL'de karşılaştırmak ya da bir puanla sıralamak. Puan ("%82 uygun") nedeni gizler; tek eksik şart başvuruyu düşürür ama puanı az düşürür.

## Mülakatta sorulabilir

- Neden en kötü şart kazanıyor, ortalama değil?
- VEYA grubunda neden en iyisi kazanıyor?
- Onaysız değer neden "elendi" diyemiyor?
- `today` neden fonksiyona parametre olarak geliyor? (Test, tarihi sabitleyebilsin diye.)

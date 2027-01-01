# Soru geçmişi ve bekleme

Kod: `frontend/src/questions.ts`, `frontend/src/pages/AskPage.tsx`, `backend/app/api/ask.py`, `backend/app/rag/llm.py`

## Sorun neydi

Soru ve cevap sayfanın kendi state'inde duruyordu. React, sayfadan çıkınca o state'i siler. Cevap sunucudan gelse bile gösterilecek yer kalmıyordu.

## Çözüm

- State bir üst bileşene, `App`'e taşındı (`useQuestions`). Sayfalar değişir, `App` değişmez; istek arkada sürer.
- Her soru gönderildiği anda `localStorage`'a yazılır: soru, tarih, dil, cevap ya da hata. En çok 30 kayıt tutulur.
- Sayfa yenilenirse istek gerçekten kaybolur. Cevapsız kayıt bunu söyler ve "Tekrar sor" düğmesi koyar.
- Beklerken hareketli bir çubuk ve geçen saniye görünür. Yüzde yok, çünkü ne kadar kaldığını bilmiyoruz.

## Günlük hak

Gemini'nin ücretsiz katmanı günde 20 istek veriyor. Hak bitince Google bir bekleme süresi döndürür. `read_quota()` günlük hakkı dakikalık haktan ayırır, ekranda "yaklaşık 9 saat sonra" gibi bir cümle çıkar. Aynı soru yeniden yazılırsa istek gitmez, kayıtlı cevap açılır.

## Mülakatta sorulabilir

- **Neden veritabanına kaydedilmiyor?** Hesap yok ve soru kişisel olabilir. Tarayıcıda kalması, saklamadığımız veriyi korumak zorunda kalmamak demek.
- **Kayıtlı cevap eskimez mi?** Eskiyebilir. Bu yüzden sorulduğu tarih yazar ve "Yeniden sor" düğmesi vardır.
- **localStorage dolarsa?** En eski kayıtlar silinip yeniden denenir. Tarayıcı kaydetmeye izin vermiyorsa uygulama kayıtsız çalışır.
- **Hata neden ayrıntısız loglanıyor?** Sağlayıcının hata metni soruyu tekrar edebilir. Yalnızca hatanın türü yazılır.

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

Gemini'nin ücretsiz katmanında günlük istek sınırı var (`gemini-3.8-flash` için günde 20'ydi). Hak bitince Google bir bekleme süresi döndürür. `read_quota()` günlük hakkı dakikalık haktan ayırır, ekranda "yaklaşık 9 saat sonra" gibi bir cümle çıkar. Aynı soru yeniden yazılırsa istek gitmez, kayıtlı cevap açılır.

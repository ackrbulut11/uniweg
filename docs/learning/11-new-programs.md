# B9: Yeni üniversite ve yeni derece eklemek

## Ne yapıldı

| Program | Derece | Neden |
|---|---|---|
| OTH Regensburg, Informatik | Master | Listede vardı |
| TH Rosenheim, Informatik | Master | Listede vardı |
| Universität Kassel, Informatik | Bachelor | **Öneri.** NC yok; tarih, dil ve uni-assist sayfada açık |
| Saarbrücken Graduate School of Computer Science | Doktora | **Öneri.** Kendi başvuru süreci, burs ve tarih sayfada açık |

Eklemek için değişen yerler: `data/sources.csv` (sayfalar) ve `config/search.yaml` (soruda geçen adı). Bachelor ve doktoranın kendi alanları için `config/extraction.yaml` dosyasına, LLM'e sorulacak soru tarifi eklendi. Uygulama kodu değişmedi; yalnızca sabit program sayısı bekleyen iki test düzeltildi. Yeni sayfalar eski aramaları bozmadı: Hit@5 önce ve sonra 21/32 ve 22/24.

## Yolda bulunan hata: üstü çizili kurallar

TH Rosenheim yönetmeliği değişiklikleri işaretleyerek yayımlıyor: eski kural **üstü çizili**, yenisi kırmızı. PDF'ten metin alırken çizgi kayboluyor ve silinmiş kural geçerliymiş gibi görünüyordu. Alıntı kontrolü de bunu yakalayamaz, çünkü cümle dosyada gerçekten var.

Artık ortasından çizgi geçen harfler metne alınmıyor. Diğer 8 PDF'in metni değişmedi.

Ders: alıntı kontrolü "bu cümle kaynakta var mı" sorusunu cevaplar, "hâlâ geçerli mi" sorusunu değil. Son kontrolü bu yüzden insan yapıyor.

## Bilmen gerekenler

- **Rosenheim:** sınav muafiyeti yalnızca Alman üniversitesinden 2,5 ile. AB dışı öğrenciye dönem başına 500 €.
- **Kassel:** öğrenim ücreti olmadığını açıkça yazan resmi sayfa bulunamadı, o yüzden "kaynakta yok". FAU Informatik bachelor daha ayrıntılı ama AB dışına dönem başına 2.000 €.
- **Saarbrücken:** okulun kendi sayfası, master diploması olanlara IMPRS-TRUST programını daha uygun buluyor.
- **Bachelor ve doktorada bazı şartlar yazı** (lise diploması, burs). Python yazıyı karşılaştıramadığı için bunlar hep "belirsiz" çıkar.

## Alternatif

Her üniversite için ayrı bir scraper yazmak. Daha temiz alanlar verirdi, ama her site için kod ve bakım isterdi. Burada yeni üniversite birkaç satır veri.

## LangChain'in payı

Yeni metinler aynı index ve aynı zincirle çalışıyor, LangChain tarafında bir şey eklenmedi.

## Mülakatta sorulabilir

- **"Veriyle genişliyor" iddiasını nasıl kanıtladın?** Regensburg ve Rosenheim'ın commit'inde yalnızca `sources.csv` ve `search.yaml` var.
- **Üstü çizili metni nasıl buluyorsun?** PDF'te çizgi ayrı bir şekil. Yatay çizgi harflerin ortasından geçiyorsa ve boyunca harf varsa üstü çizilidir. Alt çizgi daha aşağıda, tablo çizgisinin boyunca harf yok.
- **Bu yöntem neyi kaçırır?** Taranmış PDF'i ve silinen yeri yalnızca renkle gösteren belgeyi.

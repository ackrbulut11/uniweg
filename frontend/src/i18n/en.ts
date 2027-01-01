import type { Text, Translation } from "./index";

// Turkish text in the code -> English. TypeScript reports a missing or unknown text.
export const en: Record<Text, Translation> = {
  // Words used on several pages
  "{count} program": ["{count} programme", "{count} programmes"],
  "{count} üniversite": ["{count} university", "{count} universities"],
  "{count} gün": ["{count} day", "{count} days"],
  "bugün": "today",
  "geçti": "passed",
  "{date} (tahmini)": "{date} (estimated)",
  "Almanca": "German",
  "İngilizce": "English",
  "Alman notu": "German grade",
  "GPA": "GPA",
  "Girilmedi": "Not entered",
  "Belge yok": "No certificate",
  "Karşılaştırılıyor.": "Comparing.",
  "Sana uyan program yok": "No programme fits you",
  "{universities}, {programs} sana açık olabilir":
    "{universities}, {programs} possibly open to you",

  // Status of a program or a requirement
  "Tutuyor": "Fits",
  "Belirsiz": "Unclear",
  "Eksik": "Missing",
  "Elendi": "Ruled out",
  "tutuyor": "fits",
  "belirsiz": "unclear",
  "eksik": "missing",
  "elendi": "ruled out",
  "Belirsiz: {count} şart": ["Unclear: {count} requirement", "Unclear: {count} requirements"],
  "Eksik: {labels}": "Missing: {labels}",
  "{count} tutuyor": ["{count} fits", "{count} fit"],
  "{count} belirsiz": "{count} unclear",
  "{count} eksik": "{count} missing",
  "{count} eliyor": ["{count} rules you out", "{count} rule you out"],
  "{count} şart tutuyor": ["{count} requirement fits", "{count} requirements fit"],
  "{count} şart belirsiz": ["{count} requirement unclear", "{count} requirements unclear"],
  "{count} şart eksik": ["{count} requirement missing", "{count} requirements missing"],

  // api.ts
  "Sunucuya ulaşılamıyor. Backend çalışıyor mu?":
    "The server cannot be reached. Is the backend running?",
  "İstek tamamlanamadı (hata {status}). Backend çalışıyor mu?":
    "The request failed (error {status}). Is the backend running?",

  // Profile
  "Profilin": "Your profile",
  "Yazdıkların yalnızca bu tarayıcıda saklanır. Sıralama için gereken değerler, isimsiz olarak gönderilir.":
    "What you enter is stored only in this browser. The values needed for the comparison are sent without your name.",
  "Hedef": "Goal",
  "Lise": "School",
  "Lisans": "Bachelor’s",
  "Lisans ve master": "Bachelor’s and master’s",
  "Araştırma": "Research",
  "Alan AKTS'si": "ECTS per subject area",
  "Ücret": "Fees",
  "Okuma": "Reading",
  "Dinleme": "Listening",
  "Yazma": "Writing",
  "Konuşma": "Speaking",
  "3 altı": "below 3",
  "TestDaF: okuma, dinleme, yazma, konuşma": "TestDaF: reading, listening, writing, speaking",
  "Alman notu {grade}": "German grade {grade}",
  "{ects} AKTS": "{ects} ECTS",
  "{count} alan": ["{count} subject area", "{count} subject areas"],
  "Danışman var": "Supervisor found",
  "Danışman yok": "No supervisor",
  "Vatandaşlık girilmedi": "Citizenship not entered",
  "AB vatandaşı": "EU citizen",
  "AB dışı": "Non-EU",
  "*{count}* / {total} program bu profille açık olabilir.":
    "*{count}* of {total} programmes may be open to you with this profile.",
  "Programları karşılaştır": "Compare programmes",
  "Keşfet’te dene": "Try it in Explore",
  "Bu tarayıcıdaki profilin silinsin mi?": "Delete your profile in this browser?",
  "Profili sil": "Delete profile",
  "Şunlar okunamadı, sıralamada kullanılmaz: {problems}.":
    "These entries could not be read and are not used: {problems}.",
  "Evet": "Yes",
  "Hayır": "No",
  "Boş": "Not stated",
  "Seç": "Please choose",
  "Almanya'da hangi dereceye başvuracaksın?": "Which degree are you applying for in Germany?",
  "{count} program kayıtlı": ["{count} programme recorded", "{count} programmes recorded"],
  "Bu derecede henüz program yok": "No programmes for this degree yet",
  "Hangi not sistemi?": "Which grading system?",
  "Başka": "Other",
  "En iyi not": "Best grade",
  "Geçme notu": "Lowest passing grade",
  "*Alman notuyla yaklaşık {grade}* (Bavyera formülü, kesin hesabı üniversite yapar)":
    "*About {grade} as a German grade* (Bavarian formula, the university does the exact conversion)",
  "Diplomanın ülkesi": "Country of the diploma",
  "Diploma türü": "Type of diploma",
  "Lise notu": "School leaving grade",
  "Üniversite sınavı veya yerleştirme": "University entrance exam or placement",
  "Lisans alanı": "Bachelor’s subject",
  "Master alanı": "Master’s subject",
  "Master notu (GPA)": "Master’s grade (GPA)",
  "Not ortalaması (GPA)": "Average grade (GPA)",
  "Araştırma konusu (gönderilmez)": "Research topic (not sent)",
  "Danışman buldun mu?": "Have you found a supervisor?",
  "Belge": "Certificate",
  "Almanca belgem yok": "No German certificate",
  "İngilizce belgem yok": "No English certificate",
  "telc, Goethe, ÖSD (seviye belgesi)": "telc, Goethe, ÖSD (level certificate)",
  "Seviye belgesi": "Level certificate",
  "TOEFL iBT, 0-120 ölçeği": "TOEFL iBT, 0-120 scale",
  "TOEFL iBT, 1-6 ölçeği": "TOEFL iBT, 1-6 scale",
  "DSH sonucu": "DSH result",
  "Seviye": "Level",
  "Sonucunu bölüm bölüm yaz, bazı okullar her bölüme ayrı bakıyor.":
    "Enter each section separately. Some universities look at every section.",
  "Daha yüksek bir sonucun neyi değiştireceğini *Keşfet sayfasında* deneyebilirsin.":
    "You can try what a higher result would change *on the Explore page*.",
  "Toplam puan": "Overall score",
  "İsteğe bağlı. Boş bıraktığın alanın şartı “belirsiz” çıkar.":
    "Optional. If you leave a subject area empty, its requirement is ‘unclear’.",
  "AB vatandaşı mısın?": "Are you an EU citizen?",
  "Dönem başına en çok ne ödersin?": "What is the most you would pay per semester?",
  "Ücretsiz": "No fees",
  "{amount} €": "€{amount}",
  "Fark etmez": "Any amount",
  "Senden daha fazla ücret alan programlar elenir. Dönem katkı payı ücret sayılmaz.":
    "Programmes that charge you more are ruled out. The semester contribution does not count as a tuition fee.",
  "Üniversite": "University",
  "Başka bir üniversite": "Another university",
  "Üniversitenin adı (gönderilmez)": "Name of the university (not sent)",
  "Bölüm": "Department",
  "Mezuniyette toplam AKTS": "Total ECTS at graduation",
  "Mezun oldun mu?": "Have you graduated?",
  "Şu ana kadar aldığın AKTS": "ECTS earned so far",

  // Profile entries that could not be read
  "Almanca: TestDaF'ın dört bölümünü de gir": "German: enter all four TestDaF sections",
  "İngilizce puanı": "English score",
  "Not ortalaması veya not sistemi": "Average grade or grading system",
  "Toplam AKTS": "Total ECTS",
  "Şu anki AKTS": "Current ECTS",
  "{area} AKTS": "ECTS in {area}",

  // Sliders
  "{level} belgesi": "{level} certificate",
  "Dönem ücreti": "Tuition fee per semester",
  "Yalnızca ücretsiz": "Only without fees",
  "En çok {amount} €": "At most €{amount}",
  "1000 € üstü de olur": "Over €1000 is fine too",

  // Explore
  "Keşfet": "Explore",
  "Elek": "Sieve",
  "Harita": "Map",
  "Görünüm": "View",
  "Ne sayılsın": "What to count",
  "Program say": "Count programmes",
  "Üniversite say": "Count universities",
  "{count} program sana açık olabilir.": [
    "{count} programme may be open to you.",
    "{count} programmes may be open to you.",
  ],
  "Kayıtlı {count} {degree} programı şartlarına göre eleniyor.": [
    "{count} recorded programme ({degree}) is sifted by its requirements.",
    "{count} recorded programmes ({degree}) are sifted by their requirements.",
  ],
  "Sürgüleri oynat, ne değiştiğini gör.": "Move the sliders and see what changes.",
  "{town}: {universities}, {programs} sana açık olabilir":
    "{town}: {universities}, {programs} possibly open to you",
  "{town}: sana uyan program yok": "{town}: no programme fits you",
  "Küçük kareler: henüz program eklenmemiş şehirler.":
    "Small squares: towns without a recorded programme so far.",
  "{count} programın şehri kayıtlı değil, haritada yok.": [
    "{count} programme has no recorded town and is not on the map.",
    "{count} programmes have no recorded town and are not on the map.",
  ],
  "Diğer şartlar": "Other requirements",
  "Tarih ve AKTS gibi, sürgüsü olmayan şartlar.":
    "Requirements without a slider, such as dates and ECTS.",
  "Kalanlar": "What is left",
  "*{count}* program kaldı": ["*{count}* programme left", "*{count}* programmes left"],
  "*{count}* tutuyor. Bütün şartlar net.": [
    "*{count}* fits. All requirements are clear.",
    "*{count}* fit. All requirements are clear.",
  ],
  "*{count}* belirsiz. En az bir şartı net değil.":
    "*{count}* unclear. At least one requirement is not clear.",
  "Sarı tabela bir adım uzağında: o şartta bir basamak ilerlersen açılır.":
    "Yellow signs are one step away: one step more in that requirement opens them.",
  "Listele": "Show as a list",
  "Haritayı büyüt": "Enlarge the map",
  "Değerlerini oynat, tabelalar değişsin": "Change your values and the signs change too",
  "Kendi notun": "Your grade",
  "{best} üzerinden": "out of {best}",
  "Hangi notla yazacaksın?": "Which grade will you enter?",
  "yaz": "grade",
  "{low} ile {high} arasında bir not yaz.": "Enter a grade between {low} and {high}.",
  "{language} sınavı": "{language} exam",
  "{name} {grade} olsaydı (Alman notu {german})": "{name} {grade} (German grade {german})",
  "En çok {amount} € ödersen": "If you pay up to €{amount}",
  "1000 € üstünü de ödersen": "If you also pay more than €1000",
  "{label} alırsan": "With {label}",
  "{label} ile {count} program yalnızca belirsiz olur.": [
    "{label}: {count} programme would only become unclear.",
    "{label}: {count} programmes would only become unclear.",
  ],
  "Bir adım fazlası yeni program açmıyor.": "One step more opens no new programme.",
  "Profilinde bu sınav yok. Denemek için sürgüyü oynat.":
    "This exam is not in your profile. Move the slider to try it.",
  "Profilinde bu değer yok.": "This value is not in your profile.",
  "Daha yükseği yok.": "There is no higher step.",
  "*{count}* takıldı": ["*{count}* is stopped here", "*{count}* are stopped here"],
  "ve {count} program daha": ["and {count} more programme", "and {count} more programmes"],
  "Tarih yok": "No date",
  "{city} listesini aç": "Open the list for {city}",
  "Son başvuruya ne kadar var?": "How long until the application deadline?",

  // Results
  "Programlar": "Programmes",
  "Hangi programlar": "Which programmes",
  "Sana açık": "Open to you",
  "Bir şart eksik": "One missing",
  "Hepsi": "All",
  "Yalnızca {city} (kaldır)": "Only {city} (remove)",
  "Profilinde okunamayan alan var, hesaba katılmadı: {problems}.":
    "Some entries in your profile could not be read and are not used: {problems}.",
  "Düzelt": "Correct them",
  "{degree} için henüz program yok.": "There are no programmes for {degree} yet.",
  "Hedefini değiştir": "Change your goal",
  "Bu sekmede program yok.": "There is no programme in this tab.",
  "ÖRNEK": "EXAMPLE",
  "Şehir yok": "No town",
  "Henüz girilmedi": "Not entered yet",
  "Listeye dön": "Back to the list",
  "Son başvuru: {date}": "Application deadline: {date}",
  "Bu program senin alanınla eşleşmiyor olabilir.": "This programme may not match your subject.",
  "Haritada göster": "Show on the map",
  "Soru sor": "Ask",
  "{value} (kontrol edilmedi)": "{value} (not checked)",
  "Not: {note}": "Note: {note}",
  "Kaynakta ne yazıyor?": "What does the source say?",
  "TestDaF hedefini bölüm bölüm dene": "Try a TestDaF goal section by section",
  "Bu sonucu alsaydın hangi programlarda ne değişirdi? Profilin değişmez.":
    "What would this result change, and for which programmes? Your profile stays the same.",
  "Hesapla": "Calculate",
  "Hiçbir programda bir şey değişmez.": "Nothing changes for any programme.",
  "yine {status}": "still {status}",
  "Kalan engel: {reason}": "What is still in the way: {reason}",

  // Review
  "Kontrol edilmedi": "Not checked",
  "Onaylandı": "Approved",
  "Reddedildi": "Rejected",
  "Onay": "Review",
  "Değeri düzelt": "Correct the value",
  "Doğru değer": "Correct value",
  "Yazım: {hint}": "In Turkish, written like this: {hint}",
  "Alıntı": "Quote",
  "Kaynaktan harfi harfine. İki alıntı gerekiyorsa araya boş satır koy. “kaynakta yok” yazdıysan boş kalabilir.":
    "Word for word from the source. Separate two quotes with an empty line. This may stay empty if the value is ‘kaynakta yok’ (not in the source).",
  "Bu şart tek başına zorunlu, yerine başkası geçmez":
    "This requirement is mandatory on its own, no other one replaces it",
  "Kaydet ve onayla": "Save and approve",
  "{count} değer kontrol bekliyor. Onaylamadığın değer bir programı tutturmaz.": [
    "{count} value is waiting for review. A value you have not approved never makes a programme fit.",
    "{count} values are waiting for review. A value you have not approved never makes a programme fit.",
  ],
  "Onaylananları gizle ({count})": "Hide approved values ({count})",
  "VEYA şartı: bunun yerine {alternatives} de yeterli sayılacak. Kaynakta gerçekten “veya” dendiğini kontrol et.":
    "OR requirement: {alternatives} will also count as sufficient instead. Check that the source really says ‘or’.",
  "veya": "or",
  "Bu şart için kaynakta bir ifade bulunmadı. Onaylarsan “kaynakta yok” kesinleşir.":
    "Nothing about this requirement was found in the source. If you approve this, ‘not in the source’ becomes final.",
  "Durumu: *{status}*": "Status: *{status}*",
  "Onayla": "Approve",
  "Reddet": "Reject",
  "Kararı geri al": "Undo the decision",

  // Ask
  "VPD nedir, ne zaman gerekir?": "What is a VPD and when do I need one?",
  "Diploma çıkmadan başvurabilir miyim?": "Can I apply before I have my degree certificate?",
  "Hangi programlar AB dışı öğrenciden ücret alıyor?":
    "Which programmes charge tuition fees for non-EU students?",
  "Cevap yalnızca kayıtlı sayfalardan gelir. Kaynakta yoksa “bulamadım” der.":
    "Answers come only from the stored pages. If they say nothing, the answer is ‘not found’.",
  "Sorun": "Your question",
  "Sor": "Ask",
  "Sorun bir dil modeline gönderilebilir. Adını, öğrenci numaranı veya notlarını yazma. Sorular ve cevaplar yalnızca bu tarayıcıda kaydedilir.":
    "Your question may be sent to a language model. Do not include your name, student number or grades. Questions and answers are stored only in this browser.",
  "Geçmiş sorular": "Earlier questions",
  "Bütün sorular ve cevaplar silinsin mi?": "Delete all questions and answers?",
  "Geçmişi sil": "Delete the history",
  "Soruldu: {date}": "Asked on {date}",
  "Bu soruyu daha önce sordun, kayıtlı cevap gösteriliyor.":
    "You have asked this before. This is the saved answer.",
  "Yeniden sor": "Ask again",
  "Tekrar sor": "Try again",
  "Cevap gelmeden sayfa kapandı ya da yenilendi.":
    "The page was closed or reloaded before the answer arrived.",
  "Yeni soru": "New question",
  "Bu soruyu sil": "Delete this question",
  "Ne sorabilirsin?": "What can you ask?",
  "Bir soru seç, kutuya yazılsın. “Sor” demeden gönderilmez.":
    "Choose a question and it appears in the box. It is only sent when you press ‘Ask’.",
  "Cevap bekleniyor": "Waiting for the answer",
  "Cevap gelmedi": "No answer received",
  "Bulunamadı": "Not found",
  "Kaynaklarda aranıyor, cevap hazırlanıyor": "Searching the sources, preparing the answer",
  "{count} saniye": ["{count} second", "{count} seconds"],
  "Uygulama yeni açıldıysa ilk cevap bir dakika sürebilir.":
    "If the app has only just started, the first answer can take a minute.",
  "Başka sayfaya geçebilirsin, cevap burada bekler.":
    "You can go to another page, the answer will wait here.",
  "API anahtarı yok, cevap sahte modelden geliyor. Aşağıdaki kaynak parçaları gerçek aramanın sonucu.":
    "There is no API key, so the answer is made up by a fake model. The passages below come from the real search.",
  "Bunu kayıtlı kaynaklarda bulamadım.": "I could not find this in the stored sources.",
  "Cevaptan {count} cümle çıkarıldı. Ya kaynağı yazmıyordu ya da içindeki sayı veya tarih, gösterdiği kaynakta geçmiyordu.": [
    "{count} sentence was removed from the answer. Either it named no source, or a number or date in it did not appear in the source it named.",
    "{count} sentences were removed from the answer. Either they named no source, or a number or date in them did not appear in the source they named.",
  ],
  "Kaynaklar farklı söylüyor olabilir": "The sources may disagree",
  "{program}, {label}. Onaylı değer: {approved}. Sayfada ise şu yazıyor:":
    "{program}, {label}. Approved value: {approved}. The page, however, says:",
  "Hangisinin geçerli olduğunu resmi sayfadan kontrol et.":
    "Check on the official page which of them applies.",
  "Kaynaklar": "Sources",
  "Aramada çıkan diğer parçalar ({count})": "Other passages from the search ({count})",
  "sayfa {page}": "page {page}",
  "Onaylı değer: {value}": "Approved value: {value}",

  // Frame, and pieces shared by the pages
  "Açılamadı": "Could not be loaded",
  "Yükleniyor": "Loading",
  "Sayfa yok": "This page does not exist",
  "Dil": "Language",
  "Sayfalar": "Pages",
  "Profil": "Profile",
  "cevap hazırlanıyor": "answer is being prepared",
  "yeni cevap var": "new answer",
  "cevap gelmedi": "no answer received",
  "*Deneme:* {values}. Profilin değişmedi.": "*Trial:* {values}. Your profile has not changed.",
  "Profilime dön": "Back to my profile",
  "Son kararı üniversite verir, başvurmadan önce resmi sayfayı kontrol et.":
    "The university makes the final decision. Check the official page before you apply.",
  "Kontrol tarihi: {date}": "Checked on {date}",
  "(30 günden eski, resmi sayfadan tekrar kontrol et)":
    "(more than 30 days ago, check the official page again)",
};

// Turkish text in the code -> German. t() fills in the {names}. A pair is [one, other],
// chosen by {count}. A part between * is shown in bold or as a link, see Sentence.tsx.
export const de = {
  // Words used on several pages
  "{count} program": ["{count} Programm", "{count} Programme"],
  "{count} üniversite": ["{count} Hochschule", "{count} Hochschulen"],
  "{count} gün": ["{count} Tag", "{count} Tage"],
  "bugün": "heute",
  "geçti": "vorbei",
  "{date} (tahmini)": "{date} (geschätzt)",
  "Almanca": "Deutsch",
  "İngilizce": "Englisch",
  "Alman notu": "Deutsche Note",
  "GPA": "GPA",
  "Girilmedi": "Keine Angabe",
  "Belge yok": "Kein Zertifikat",
  "Karşılaştırılıyor.": "Wird verglichen.",
  "Sana uyan program yok": "Kein passendes Programm",
  "{universities}, {programs} sana açık olabilir":
    "{universities}, {programs} vielleicht offen für dich",

  // Status of a program or a requirement
  "Tutuyor": "Passt",
  "Belirsiz": "Unklar",
  "Eksik": "Fehlt",
  "Elendi": "Fällt weg",
  "tutuyor": "passt",
  "belirsiz": "unklar",
  "eksik": "fehlt",
  "elendi": "fällt weg",
  "Belirsiz: {count} şart": ["Unklar: {count} Voraussetzung", "Unklar: {count} Voraussetzungen"],
  "Eksik: {labels}": "Fehlt: {labels}",
  "{count} tutuyor": ["{count} passt", "{count} passen"],
  "{count} belirsiz": "{count} unklar",
  "{count} eksik": ["{count} fehlt", "{count} fehlen"],
  "{count} eliyor": ["{count} schließt aus", "{count} schließen aus"],
  "{count} şart tutuyor": ["{count} Voraussetzung passt", "{count} Voraussetzungen passen"],
  "{count} şart belirsiz": ["{count} Voraussetzung unklar", "{count} Voraussetzungen unklar"],
  "{count} şart eksik": ["{count} Voraussetzung fehlt", "{count} Voraussetzungen fehlen"],

  // api.ts
  "Sunucuya ulaşılamıyor. Backend çalışıyor mu?":
    "Der Server ist nicht erreichbar. Läuft das Backend?",
  "İstek tamamlanamadı (hata {status}). Backend çalışıyor mu?":
    "Die Anfrage ist fehlgeschlagen (Fehler {status}). Läuft das Backend?",

  // Profile
  "Profilin": "Dein Profil",
  "Yazdıkların yalnızca bu tarayıcıda saklanır. Sıralama için gereken değerler, isimsiz olarak gönderilir.":
    "Deine Angaben werden nur in diesem Browser gespeichert. Die Werte, die für den Vergleich nötig sind, werden ohne Namen gesendet.",
  "Hedef": "Ziel",
  "Lise": "Schule",
  "Lisans": "Bachelor",
  "Lisans ve master": "Bachelor und Master",
  "Araştırma": "Forschung",
  "Alan AKTS'si": "ECTS pro Fachgebiet",
  "Ücret": "Gebühren",
  "Okuma": "Lesen",
  "Dinleme": "Hören",
  "Yazma": "Schreiben",
  "Konuşma": "Sprechen",
  "3 altı": "unter 3",
  "TestDaF: okuma, dinleme, yazma, konuşma": "TestDaF: Lesen, Hören, Schreiben, Sprechen",
  "Alman notu {grade}": "deutsche Note {grade}",
  "{ects} AKTS": "{ects} ECTS",
  "{count} alan": ["{count} Fachgebiet", "{count} Fachgebiete"],
  "Danışman var": "Betreuung gefunden",
  "Danışman yok": "Keine Betreuung",
  "Vatandaşlık girilmedi": "Staatsangehörigkeit nicht angegeben",
  "AB vatandaşı": "EU-Staatsangehörigkeit",
  "AB dışı": "Nicht-EU",
  "*{count}* / {total} program bu profille açık olabilir.": [
    "*{count}* von {total} Programmen könnte mit diesem Profil offen sein.",
    "*{count}* von {total} Programmen könnten mit diesem Profil offen sein.",
  ],
  "Programları karşılaştır": "Programme vergleichen",
  "Keşfet’te dene": "Unter „Entdecken“ testen",
  "Bu tarayıcıdaki profilin silinsin mi?": "Dein Profil in diesem Browser löschen?",
  "Profili sil": "Profil löschen",
  "Şunlar okunamadı, sıralamada kullanılmaz: {problems}.":
    "Nicht lesbar und deshalb nicht verwendet: {problems}.",
  "Evet": "Ja",
  "Hayır": "Nein",
  "Boş": "Keine Angabe",
  "Seç": "Bitte wählen",
  "Almanya'da hangi dereceye başvuracaksın?":
    "Für welchen Abschluss bewirbst du dich in Deutschland?",
  "{count} program kayıtlı": ["{count} Programm erfasst", "{count} Programme erfasst"],
  "Bu derecede henüz program yok": "Für diesen Abschluss noch keine Programme",
  "Hangi not sistemi?": "Welches Notensystem?",
  "Başka": "Anderes",
  "En iyi not": "Beste Note",
  "Geçme notu": "Mindestnote zum Bestehen",
  "*Alman notuyla yaklaşık {grade}* (Bavyera formülü, kesin hesabı üniversite yapar)":
    "*Etwa {grade} als deutsche Note* (bayerische Formel, genau rechnet die Hochschule)",
  "Diplomanın ülkesi": "Land des Zeugnisses",
  "Diploma türü": "Art des Zeugnisses",
  "Lise notu": "Note im Schulabschluss",
  "Üniversite sınavı veya yerleştirme": "Hochschulaufnahmeprüfung oder Studienplatz",
  "Lisans alanı": "Bachelorfach",
  "Master alanı": "Masterfach",
  "Master notu (GPA)": "Masternote (GPA)",
  "Not ortalaması (GPA)": "Durchschnittsnote (GPA)",
  "Araştırma konusu (gönderilmez)": "Forschungsthema (wird nicht gesendet)",
  "Danışman buldun mu?": "Hast du schon eine Betreuung?",
  "Belge": "Zertifikat",
  "Almanca belgem yok": "Kein Deutschzertifikat",
  "İngilizce belgem yok": "Kein Englischzertifikat",
  "telc, Goethe, ÖSD (seviye belgesi)": "telc, Goethe, ÖSD (Zertifikat mit Niveau)",
  "Seviye belgesi": "Zertifikat mit Niveau",
  "TOEFL iBT, 0-120 ölçeği": "TOEFL iBT, Skala 0-120",
  "TOEFL iBT, 1-6 ölçeği": "TOEFL iBT, Skala 1-6",
  "DSH sonucu": "DSH-Ergebnis",
  "Seviye": "Niveau",
  "Sonucunu bölüm bölüm yaz, bazı okullar her bölüme ayrı bakıyor.":
    "Gib jeden Prüfungsteil einzeln an. Manche Hochschulen schauen auf jeden Teil.",
  "Daha yüksek bir sonucun neyi değiştireceğini *Keşfet sayfasında* deneyebilirsin.":
    "Was ein höheres Ergebnis ändern würde, kannst du *unter „Entdecken“* testen.",
  "Toplam puan": "Gesamtpunktzahl",
  "İsteğe bağlı. Boş bıraktığın alanın şartı “belirsiz” çıkar.":
    "Freiwillig. Bleibt ein Fachgebiet leer, ist seine Voraussetzung „unklar“.",
  "AB vatandaşı mısın?": "Hast du eine EU-Staatsangehörigkeit?",
  "Dönem başına en çok ne ödersin?": "Wie viel zahlst du höchstens pro Semester?",
  "Ücretsiz": "Gebührenfrei",
  "{amount} €": "{amount} €",
  "Fark etmez": "Egal",
  "Senden daha fazla ücret alan programlar elenir. Dönem katkı payı ücret sayılmaz.":
    "Programme, die für dich mehr kosten, fallen weg. Der Semesterbeitrag zählt nicht als Studiengebühr.",
  "Üniversite": "Hochschule",
  "Başka bir üniversite": "Andere Hochschule",
  "Üniversitenin adı (gönderilmez)": "Name der Hochschule (wird nicht gesendet)",
  "Bölüm": "Studiengang",
  "Mezuniyette toplam AKTS": "ECTS beim Abschluss",
  "Mezun oldun mu?": "Hast du den Abschluss schon?",
  "Şu ana kadar aldığın AKTS": "Bisher erreichte ECTS",

  // Profile entries that could not be read
  "Almanca: TestDaF'ın dört bölümünü de gir": "Deutsch: Gib alle vier TestDaF-Teile an",
  "İngilizce puanı": "Englisch: Punktzahl",
  "Not ortalaması veya not sistemi": "Durchschnittsnote oder Notensystem",
  "Toplam AKTS": "ECTS insgesamt",
  "Şu anki AKTS": "Bisher erreichte ECTS",
  "{area} AKTS": "ECTS in {area}",

  // Sliders
  "{level} belgesi": "{level}-Zertifikat",
  "Dönem ücreti": "Studiengebühr pro Semester",
  "Yalnızca ücretsiz": "Nur gebührenfrei",
  "En çok {amount} €": "Höchstens {amount} €",
  "1000 € üstü de olur": "Auch über 1000 €",

  // Explore
  "Keşfet": "Entdecken",
  "Elek": "Sieb",
  "Harita": "Karte",
  "Görünüm": "Ansicht",
  "Ne sayılsın": "Was gezählt wird",
  "Program say": "Programme zählen",
  "Üniversite say": "Hochschulen zählen",
  "{count} program sana açık olabilir.": [
    "{count} Programm könnte für dich offen sein.",
    "{count} Programme könnten für dich offen sein.",
  ],
  "Kayıtlı {count} {degree} programı şartlarına göre eleniyor.": [
    "{count} erfasstes Programm ({degree}) wird nach seinen Voraussetzungen gesiebt.",
    "{count} erfasste Programme ({degree}) werden nach ihren Voraussetzungen gesiebt.",
  ],
  "Sürgüleri oynat, ne değiştiğini gör.": "Bewege die Regler und sieh, was sich ändert.",
  "{town}: {universities}, {programs} sana açık olabilir":
    "{town}: {universities}, {programs} vielleicht offen für dich",
  "{town}: sana uyan program yok": "{town}: kein passendes Programm",
  "Küçük kareler: henüz program eklenmemiş şehirler.":
    "Kleine Quadrate: Städte, für die noch kein Programm erfasst ist.",
  "{count} programın şehri kayıtlı değil, haritada yok.": [
    "Bei {count} Programm ist keine Stadt erfasst, es fehlt auf der Karte.",
    "Bei {count} Programmen ist keine Stadt erfasst, sie fehlen auf der Karte.",
  ],
  "Diğer şartlar": "Andere Voraussetzungen",
  "Tarih ve AKTS gibi, sürgüsü olmayan şartlar.":
    "Voraussetzungen ohne Regler, zum Beispiel Fristen und ECTS.",
  "Kalanlar": "Übrig",
  "*{count}* program kaldı": ["*{count}* Programm übrig", "*{count}* Programme übrig"],
  "*{count}* tutuyor. Bütün şartlar net.": [
    "*{count}* passt. Alle Voraussetzungen sind klar.",
    "*{count}* passen. Alle Voraussetzungen sind klar.",
  ],
  "*{count}* belirsiz. En az bir şartı net değil.":
    "*{count}* unklar. Mindestens eine Voraussetzung ist nicht klar.",
  "Sarı tabela bir adım uzağında: o şartta bir basamak ilerlersen açılır.":
    "Gelbe Schilder sind einen Schritt entfernt: Mit einer Stufe mehr bei dieser Voraussetzung öffnen sie sich.",
  "Listele": "Als Liste zeigen",
  "Haritayı büyüt": "Karte vergrößern",
  "Değerlerini oynat, tabelalar değişsin": "Ändere deine Werte, die Schilder ändern sich mit",
  "Kendi notun": "Deine Note",
  "{best} üzerinden": "von {best}",
  "Hangi notla yazacaksın?": "Welche Note gibst du ein?",
  "yaz": "Note",
  "{low} ile {high} arasında bir not yaz.": "Gib eine Note zwischen {low} und {high} ein.",
  "{language} sınavı": "Prüfung für {language}",
  "{name} {grade} olsaydı (Alman notu {german})": "{name} {grade} (deutsche Note {german})",
  "En çok {amount} € ödersen": "Mit höchstens {amount} €",
  "1000 € üstünü de ödersen": "Auch mit über 1000 €",
  "{label} alırsan": "Mit {label}",
  "{label} ile {count} program yalnızca belirsiz olur.": [
    "{label}: {count} Programm wird dann nur unklar.",
    "{label}: {count} Programme werden dann nur unklar.",
  ],
  "Bir adım fazlası yeni program açmıyor.": "Eine Stufe mehr öffnet kein weiteres Programm.",
  "Profilinde bu sınav yok. Denemek için sürgüyü oynat.":
    "Diese Prüfung steht nicht in deinem Profil. Bewege den Regler, um sie zu testen.",
  "Profilinde bu değer yok.": "Dieser Wert fehlt in deinem Profil.",
  "Daha yükseği yok.": "Höher geht es nicht.",
  "*{count}* takıldı": ["*{count}* bleibt hängen", "*{count}* bleiben hängen"],
  "ve {count} program daha": ["und {count} weiteres Programm", "und {count} weitere Programme"],
  "Tarih yok": "Kein Datum",
  "{city} listesini aç": "Liste für {city} öffnen",
  "Son başvuruya ne kadar var?": "Wie lange noch bis zur Bewerbungsfrist?",

  // Results
  "Programlar": "Programme",
  "Hangi programlar": "Welche Programme",
  "Sana açık": "Offen für dich",
  "Bir şart eksik": "Eine fehlt",
  "Hepsi": "Alle",
  "Yalnızca {city} (kaldır)": "Nur {city} (aufheben)",
  "Profilinde okunamayan alan var, hesaba katılmadı: {problems}.":
    "Nicht lesbar in deinem Profil und deshalb nicht verwendet: {problems}.",
  "Düzelt": "Korrigieren",
  "{degree} için henüz program yok.": "Für {degree} gibt es noch keine Programme.",
  "Hedefini değiştir": "Ziel ändern",
  "Bu sekmede program yok.": "In dieser Auswahl ist kein Programm.",
  "ÖRNEK": "BEISPIEL",
  "Şehir yok": "Ohne Stadt",
  "Henüz girilmedi": "Noch nicht erfasst",
  "Listeye dön": "Zurück zur Liste",
  "Son başvuru: {date}": "Bewerbungsfrist: {date}",
  "Bu program senin alanınla eşleşmiyor olabilir.":
    "Dieses Programm passt vielleicht nicht zu deinem Fach.",
  "Haritada göster": "Auf der Karte zeigen",
  "Soru sor": "Fragen",
  "{value} (kontrol edilmedi)": "{value} (nicht geprüft)",
  "Not: {note}": "Hinweis: {note}",
  "Kaynakta ne yazıyor?": "Was steht in der Quelle?",
  "TestDaF hedefini bölüm bölüm dene": "Teste ein TestDaF-Ziel Teil für Teil",
  "Bu sonucu alsaydın hangi programlarda ne değişirdi? Profilin değişmez.":
    "Was würde dieses Ergebnis bei welchen Programmen ändern? Dein Profil bleibt gleich.",
  "Hesapla": "Berechnen",
  "Hiçbir programda bir şey değişmez.": "Bei keinem Programm ändert sich etwas.",
  "yine {status}": "weiterhin: {status}",
  "Kalan engel: {reason}": "Was noch im Weg steht: {reason}",

  // Review
  "Kontrol edilmedi": "Nicht geprüft",
  "Onaylandı": "Geprüft",
  "Reddedildi": "Abgelehnt",
  "Onay": "Prüfen",
  "Değeri düzelt": "Wert korrigieren",
  "Doğru değer": "Richtiger Wert",
  "Yazım: {hint}": "Auf Türkisch, in dieser Schreibweise: {hint}",
  "Alıntı": "Zitat",
  "Kaynaktan harfi harfine. İki alıntı gerekiyorsa araya boş satır koy. “kaynakta yok” yazdıysan boş kalabilir.":
    "Wörtlich aus der Quelle. Trenne zwei Zitate durch eine Leerzeile. Das Feld darf leer bleiben, wenn der Wert „kaynakta yok“ (nicht in der Quelle) ist.",
  "Bu şart tek başına zorunlu, yerine başkası geçmez":
    "Diese Voraussetzung gilt für sich allein, keine andere ersetzt sie",
  "Kaydet ve onayla": "Speichern und bestätigen",
  "{count} değer kontrol bekliyor. Onaylamadığın değer bir programı tutturmaz.": [
    "{count} Wert wartet auf die Prüfung. Ohne deine Bestätigung macht ein Wert kein Programm passend.",
    "{count} Werte warten auf die Prüfung. Ohne deine Bestätigung macht ein Wert kein Programm passend.",
  ],
  "Onaylananları gizle ({count})": "Geprüfte ausblenden ({count})",
  "VEYA şartı: bunun yerine {alternatives} de yeterli sayılacak. Kaynakta gerçekten “veya” dendiğini kontrol et.":
    "ODER-Voraussetzung: Stattdessen gilt auch {alternatives} als ausreichend. Prüfe, ob in der Quelle wirklich „oder“ steht.",
  "veya": "oder",
  "Bu şart için kaynakta bir ifade bulunmadı. Onaylarsan “kaynakta yok” kesinleşir.":
    "Zu dieser Voraussetzung wurde in der Quelle nichts gefunden. Mit deiner Bestätigung steht „nicht in der Quelle“ fest.",
  "Durumu: *{status}*": "Status: *{status}*",
  "Onayla": "Bestätigen",
  "Reddet": "Ablehnen",
  "Kararı geri al": "Entscheidung zurücknehmen",

  // Ask
  "VPD nedir, ne zaman gerekir?": "Was ist eine VPD und wann brauche ich sie?",
  "Diploma çıkmadan başvurabilir miyim?": "Kann ich mich ohne fertiges Abschlusszeugnis bewerben?",
  "Hangi programlar AB dışı öğrenciden ücret alıyor?":
    "Welche Programme verlangen Studiengebühren von Nicht-EU-Studierenden?",
  "Cevap yalnızca kayıtlı sayfalardan gelir. Kaynakta yoksa “bulamadım” der.":
    "Antworten kommen nur aus den gespeicherten Seiten. Steht dort nichts, heißt es „nicht gefunden“.",
  "Sorun": "Deine Frage",
  "Sor": "Fragen",
  "Sorun bir dil modeline gönderilebilir. Adını, öğrenci numaranı veya notlarını yazma. Sorular ve cevaplar yalnızca bu tarayıcıda kaydedilir.":
    "Deine Frage kann an ein Sprachmodell gesendet werden. Schreibe keinen Namen, keine Matrikelnummer und keine Noten hinein. Fragen und Antworten werden nur in diesem Browser gespeichert.",
  "Geçmiş sorular": "Frühere Fragen",
  "Bütün sorular ve cevaplar silinsin mi?": "Alle Fragen und Antworten löschen?",
  "Geçmişi sil": "Verlauf löschen",
  "Soruldu: {date}": "Gefragt am {date}",
  "Bu soruyu daha önce sordun, kayıtlı cevap gösteriliyor.":
    "Das hast du schon einmal gefragt. Hier ist die gespeicherte Antwort.",
  "Yeniden sor": "Neu fragen",
  "Tekrar sor": "Noch einmal fragen",
  "Cevap gelmeden sayfa kapandı ya da yenilendi.":
    "Die Seite wurde geschlossen oder neu geladen, bevor die Antwort da war.",
  "Yeni soru": "Neue Frage",
  "Bu soruyu sil": "Diese Frage löschen",
  "Ne sorabilirsin?": "Was kannst du fragen?",
  "Bir soru seç, kutuya yazılsın. “Sor” demeden gönderilmez.":
    "Wähle eine Frage, dann steht sie im Textfeld. Gesendet wird sie erst mit „Fragen“.",
  "Cevap bekleniyor": "Antwort steht noch aus",
  "Cevap gelmedi": "Keine Antwort erhalten",
  "Bulunamadı": "Nicht gefunden",
  "Kaynaklarda aranıyor, cevap hazırlanıyor":
    "Die Quellen werden durchsucht, die Antwort wird vorbereitet",
  "{count} saniye": ["{count} Sekunde", "{count} Sekunden"],
  "Uygulama yeni açıldıysa ilk cevap bir dakika sürebilir.":
    "Wurde die App gerade erst gestartet, kann die erste Antwort eine Minute dauern.",
  "Başka sayfaya geçebilirsin, cevap burada bekler.":
    "Du kannst auf eine andere Seite gehen, die Antwort wartet hier.",
  "API anahtarı yok, cevap sahte modelden geliyor. Aşağıdaki kaynak parçaları gerçek aramanın sonucu.":
    "Es gibt keinen API-Schlüssel, die Antwort ist von einem Testmodell erfunden. Die Fundstellen unten stammen aus der echten Suche.",
  "Bunu kayıtlı kaynaklarda bulamadım.":
    "Das habe ich in den gespeicherten Quellen nicht gefunden.",
  "Cevaptan {count} cümle çıkarıldı. Ya kaynağı yazmıyordu ya da içindeki sayı veya tarih, gösterdiği kaynakta geçmiyordu.": [
    "{count} Satz wurde aus der Antwort entfernt. Entweder fehlte die Quelle, oder eine Zahl oder ein Datum darin kam in der angegebenen Quelle nicht vor.",
    "{count} Sätze wurden aus der Antwort entfernt. Entweder fehlte die Quelle, oder eine Zahl oder ein Datum darin kam in der angegebenen Quelle nicht vor.",
  ],
  "Kaynaklar farklı söylüyor olabilir": "Die Quellen widersprechen sich vielleicht",
  "{program}, {label}. Onaylı değer: {approved}. Sayfada ise şu yazıyor:":
    "{program}, {label}. Geprüfter Wert: {approved}. Auf der Seite steht dagegen:",
  "Hangisinin geçerli olduğunu resmi sayfadan kontrol et.":
    "Prüfe auf der offiziellen Seite, was davon gilt.",
  "Kaynaklar": "Quellen",
  "Aramada çıkan diğer parçalar ({count})": "Weitere Fundstellen ({count})",
  "sayfa {page}": "Seite {page}",
  "Onaylı değer: {value}": "Geprüfter Wert: {value}",

  // Frame, and pieces shared by the pages
  "Açılamadı": "Konnte nicht geladen werden",
  "Yükleniyor": "Wird geladen",
  "Sayfa yok": "Diese Seite gibt es nicht",
  "Dil": "Sprache",
  "Sayfalar": "Seiten",
  "Profil": "Profil",
  "cevap hazırlanıyor": "Antwort wird vorbereitet",
  "yeni cevap var": "neue Antwort",
  "cevap gelmedi": "keine Antwort erhalten",
  "*Deneme:* {values}. Profilin değişmedi.": "*Versuch:* {values}. Dein Profil ist unverändert.",
  "Profilime dön": "Zurück zu meinem Profil",
  "Son kararı üniversite verir, başvurmadan önce resmi sayfayı kontrol et.":
    "Die Hochschule entscheidet. Prüfe vor der Bewerbung die offizielle Seite.",
  "Kontrol tarihi: {date}": "Geprüft am {date}",
  "(30 günden eski, resmi sayfadan tekrar kontrol et)":
    "(älter als 30 Tage, prüfe es noch einmal auf der offiziellen Seite)",
} as const;

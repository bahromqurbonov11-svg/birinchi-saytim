# Qo'lda test qaydlari

Har bosqichdan keyin Windowsda tekshiriladi. Natijani `[ ]` -> `[x]` qiling yoki muammoni yozing.

## 1-bosqich — skelet
- [ ] `python -m teach_by_doing` ishga tushadi, `sessions/<sana>/events.jsonl` paydo bo'ladi
- [ ] Notepad <-> Explorer almashtirilganda `window` hodisalari (dastur nomi + sarlavha)
- [ ] Notepad'da "salom dunyo" yozib 2 s kutish -> bitta `type` hodisasi, matn to'g'ri
- [ ] Tugmaga bosish -> `click` ichida `element.name` (masalan "Сохранить" / "Save")
- [ ] Ctrl+S -> `hotkey` + `file: save`
- [ ] **Maxfiylik:** brauzerda parol maydoniga yozish -> faqat `"redacted": true`, matn YO'Q

## 2–3-bosqich — belgi, tugmalar, skrinshot, ovoz
- [ ] `Ishga-tushirish.bat` -> hech qanday oyna yo'q, soat yonida yashil nuqtali belgi
- [ ] Ikkinchi marta ishga tushirish -> ikkinchi belgi paydo BO'LMAYDI
- [ ] Bildirishnoma "tugmalar band" chiqmadi (chiqsa — qaysi biri, shu yerga yozing)
- [ ] Ctrl+` -> ekran xiralashadi; hudud chizish -> `screens/screen_001.png` faqat shu hudud
- [ ] Bir marta bosish -> butun ekran; Esc -> hech narsa saqlanmaydi
- [ ] 2 monitor bo'lsa: ikkalasida ham hudud tanlash ishlaydimi?
- [ ] Ekran masshtabi 125%/150% bo'lsa: kesilgan joy aynan belgilangan joymi?
- [ ] Alt+` -> belgi qizil; gapirish; yana Alt+` -> yashil, `audio/voice_001.wav` eshitiladi
- [ ] ` -> belgi to'q sariq (`problem_start`); biror ish; yana ` -> yashil (`problem_end`, soniyalar bilan)
- [ ] Hisobotda muammo oralig'idagi qatorlar 🔸 bilan, "Muammolar (qisqacha)" da davomiyligi bor
- [ ] Muammo ochiq holda "Tugatish" -> hisobotda "yakunlanmadi"
- [ ] Word/InDesign'da Ctrl+`, Alt+`, ` bosilganda dasturning o'zida hech narsa sodir bo'lmaydi, matnga ` tushmaydi
- [ ] Rus tartibida Shift+Ё katta Ё yozadi (kichik ё — dastur ishlaganda yozilmaydi, bu kutilgan)
- [ ] Menyu -> Pauza -> belgi kulrang, hech narsa yozilmaydi; qayta -> yashil
- [ ] Menyu -> "Sessiya papkasini ochish" ishlaydi

## 4-bosqich — hisobot
- [ ] Menyu -> "Tugatish va hisobot" -> belgi yo'qoladi, `report.md` yaratiladi
- [ ] Hisobotda: umumiy ma'lumot, muammo belgilari ro'yxati, dasturlar bo'yicha xronologiya
- [ ] Skrinshot va ovoz havolalari ochiladi (VS Code / GitHub preview'da)
- [ ] `python -m teach_by_doing report sessions\<papka>` qayta yaratadi

## 5-bosqich — ovozni matnga aylantirish
- [ ] `pip install faster-whisper` o'rnatiladi
- [ ] Ikki-uchta ovozli izohli sessiya yozing, keyin `python -m teach_by_doing transcribe sessions\<papka>`
- [ ] `transcripts.json` paydo bo'ladi, `report.md` da izoh ostida matn chiqadi
- [ ] Qayta ishga tushirilsa, tayyor izohlar qayta ishlanmaydi
- [ ] `config.toml` da `transcribe = true` -> sessiya oxirida avtomatik
- [ ] O'zbekcha gapirib ko'ring: `base` yetarlimi yoki `small` kerakmi? (natijani shu yerga yozing)

## 6-bosqich — Word va InDesign
- [ ] Word'da mavjud hujjatni oching -> hisobotda `📂 ... ochiq hujjatlar` yoki `📄 ... ochildi`
- [ ] Yangi hujjat (Ctrl+N) -> `yangi hujjat yaratildi`; uni nom berib saqlang -> `boshqa nom bilan saqlandi (avvalgi nomi Document1)`
- [ ] Matnni o'zgartirib Ctrl+S -> `saqlandi` (bitta marta, takrorlanmasin)
- [ ] Sarlavha uslubini tanlang -> `🎨 Uslub: **Sarlavha 1**`; Enter -> uslub `Oddiy` ga qaytgani ko'rinadi
- [ ] Rasmni bosing -> `Tanlangan: **rasm**`
- [ ] Word'da dialog ochiq turganda (masalan Shrift oynasi) dastur qotmaydi
- [ ] InDesign: matn ramkasi ichini bosing -> paragraf uslubi, shrift, o'lcham, sahifa raqami
- [ ] InDesign: rasm ramkasini tanlang -> `obyekt`, obyekt uslubi; bir nechtasini -> `N ta obyekt`
- [ ] InDesign: saqlash / yangi hujjat / yopish hodisalari
- [ ] Hisobotda "Hujjatlar va uslublar" bo'limi to'g'ri
- [ ] **Maxfiylik:** hisobotda hujjat ichidagi matn YO'Q (faqat o'zingiz yozgan `type` hodisalari)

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
- [ ] Alt+` -> ekran xiralashadi; hudud chizish -> `screens/screen_001.png` faqat shu hudud
- [ ] Alt+` -> bir marta bosish -> butun ekran; Esc -> hech narsa saqlanmaydi
- [ ] 2 monitor bo'lsa: ikkalasida ham hudud tanlash ishlaydimi?
- [ ] Ekran masshtabi 125%/150% bo'lsa: kesilgan joy aynan belgilangan joymi?
- [ ] Ctrl+` -> belgi qizil; gapirish; yana Ctrl+` -> yashil, `audio/voice_001.wav` eshitiladi
- [ ] Win+` -> `marker` hodisasi, Start menyusi ochilMAYDI
- [ ] Word/InDesign'da Alt+`, Ctrl+`, Win+` bosilganda dasturning o'zida hech narsa sodir bo'lmaydi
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

# Qo'lda test qaydlari

Har bosqichdan keyin Windowsda tekshiriladi. Natijani `[ ]` -> `[x]` qiling yoki muammoni yozing.

## 1-bosqich — skelet
- [ ] `python -m teach_by_doing` ishga tushadi, `sessions/<sana>/events.jsonl` paydo bo'ladi
- [ ] Notepad <-> Explorer almashtirilganda `window` hodisalari (dastur nomi + sarlavha)
- [ ] Notepad'da "salom dunyo" yozib 2 s kutish -> bitta `type` hodisasi, matn to'g'ri
- [ ] Tugmaga bosish -> `click` ichida `element.name` (masalan "Сохранить" / "Save")
- [ ] Ctrl+S -> `hotkey` + `file: save`
- [ ] **Maxfiylik:** brauzerda parol maydoniga yozish -> faqat `"redacted": true`, matn YO'Q

## 8-bosqich — oyna, ikki marta bosish, AI uchun ZIP (v0.9)
- [ ] Dasturni ochish -> oyna "Tayyor" + ko'k belgi soat yonida
- [ ] Ikkinchi marta ochish -> yangi oyna EMAS, borini oldinga chiqaradi
- [ ] "Boshlash" -> oyna yig'iladi, belgi yashil; bildirishnoma "tugmalar band" chiqmadi
- [ ] ` ni BIR marta bosish -> matnga ` (yoki rus tartibida ё) yoziladi, muammo boshlanmaydi
- [ ] ` ni 2 marta tez bosish -> belgi to'q sariq, `screens/` da butun ekran surati paydo bo'ladi
- [ ] Ctrl+` -> hudud tanlash; Esc -> bekor
- [ ] Yana ` ` -> belgi yashil, ikkinchi surat
- [ ] Har safar bildirishnoma: «Muammo #N boshlandi» / «tugadi»; oynada reyestr #1 ✓ #2 ⏳
- [ ] Belgini bir marta bosish -> oyna ochiladi; o'ng tugma -> menyu
- [ ] Oynani X bilan yopish yozish paytida -> yozish to'xtamaydi
- [ ] "Tugatish" -> "Sessiya tugadi"; "AI uchun tayyorlash" -> "Papkani ochish" -> Explorer ZIP belgilangan holda ochiladi
- [ ] ZIP ichida report.md, events.jsonl, screens/ (muammo suratlari "oldin/keyin")
- [ ] "Yangi sessiya" -> yana yozish boshlanadi
- [ ] Ekran masshtabi 125%/150% va 2 monitor: suratlar to'g'ri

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

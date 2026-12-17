# Qo'lda test qaydlari

Har bosqichdan keyin Windowsda tekshiriladi. Natijani `[ ]` -> `[x]` qiling yoki muammoni yozing.

## 1-bosqich — skelet
- [ ] `python -m teach_by_doing` ishga tushadi, `sessions/<sana>/events.jsonl` paydo bo'ladi
- [ ] Notepad <-> Explorer almashtirilganda `window` hodisalari (dastur nomi + sarlavha)
- [ ] Notepad'da "salom dunyo" yozib 2 s kutish -> bitta `type` hodisasi, matn to'g'ri
- [ ] Tugmaga bosish -> `click` ichida `element.name` (masalan "Сохранить" / "Save")
- [ ] Ctrl+S -> `hotkey` + `file: save`
- [ ] **Maxfiylik:** brauzerda parol maydoniga yozish -> faqat `"redacted": true`, matn YO'Q

## 2–3-bosqich — hotkeylar, skrinshot, ovoz
- [ ] Ctrl+Alt+S -> `screens/screen_001.png`, konsolda xabar
- [ ] Ctrl+Alt+V, gapirish, yana Ctrl+Alt+V -> `audio/voice_001.wav` eshitiladi
- [ ] Ctrl+Alt+M -> `marker` hodisasi
- [ ] Ctrl+Alt+P -> pauza paytida hech narsa yozilmaydi, qayta bosish -> davom etadi
- [ ] Ctrl+Alt+S/V/M o'zi `hotkey` sifatida log qilinmaydi

## 4-bosqich — hisobot
- [ ] Ctrl+Alt+Q -> `report.md` yaratiladi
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

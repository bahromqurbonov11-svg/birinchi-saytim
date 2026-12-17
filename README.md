# teach-by-doing

Windows'da ishlayotganingizda harakatlaringizni yozib oladi va sessiya oxirida
AI o'qib o'rganishi uchun `report.md` tayyorlaydi. **Hech narsa internetga yuborilmaydi.**

## O'rnatish (Windows, Python 3.11+)

```bat
git clone <repo-url>
cd teach-by-doing
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Ishlatish

```bat
python -m teach_by_doing            :: yozib olishni boshlash
python -m teach_by_doing report sessions\2026-12-17_10-00-00   :: hisobotni qayta yaratish
python -m teach_by_doing transcribe sessions\2026-12-17_10-00-00   :: ovozli izohlarni matnga aylantirish
```

### Ovozli izohlarni matnga aylantirish (ixtiyoriy)

```bat
pip install faster-whisper
```
`config.toml` da `transcribe = true` qilsangiz, har sessiya oxirida avtomatik bajariladi.
Matn `transcripts.json` ga yoziladi va `report.md` da har bir 🎙 izoh ostida chiqadi.
Ovoz hech qayerga yuborilmaydi. Faqat model birinchi marta internetdan **yuklab olinadi**;
to'liq oflayn ishlash uchun modelni oldindan yuklab, `whisper_model` ga uning papkasini yozing.

| Tugmalar      | Vazifasi |
|---------------|----------|
| Ctrl+Alt+S    | Skrinshot (barcha monitorlar) |
| Ctrl+Alt+V    | Ovozli izoh: boshlash / to'xtatish (maks. 120 s) |
| Ctrl+Alt+M    | "Shu yerda qiynaldim" belgisi |
| Ctrl+Alt+P    | Pauza / davom ettirish |
| Ctrl+Alt+Q    | Tugatish va `report.md` yaratish |

Sozlash: `config.example.toml` ni `config.toml` ga nusxalang va o'zgartiring.

## Nima yoziladi

`sessions/<sana_vaqt>/` ichida:

- `events.jsonl` — har bir hodisa bitta JSON qator: `window`, `click` (UI Automation element nomi bilan),
  `type` (yig'ilgan matn), `hotkey`, `key`, `file`, `screenshot`, `voice`, `marker`, `pause`/`resume`
- `screens/screen_NNN.png`, `audio/voice_NNN.wav`
- `report.md` — xronologiya, dasturlar bo'yicha guruhlangan, muammo belgilari alohida ro'yxatda

## Maxfiylik

- Fokusdagi element **parol maydoni** bo'lsa (UIA `IsPassword`), matn umuman saqlanmaydi —
  faqat `redacted: true` belgisi (harflar soni ham emas).
- UIA fokusni aniqlay olmasa — xavfsizlik uchun matn **yozilmaydi**.
- Oyna sarlavhasida `password`, `parol`, `login`, `KeePass`, `Bitwarden` kabi so'zlar bo'lsa ham matn yozilmaydi.
- Parol maydoniga bosilganda element nomi `[parol maydoni]` deb almashtiriladi.
- `sessions/` va `config.toml` `.gitignore` da.

## Bosqichlar

- [x] 1. Skelet: config, `events.jsonl`, aktiv oyna, sichqoncha, klaviatura
- [x] 2. Hotkeylar (skrinshot, ovoz, belgi, pauza, chiqish)
- [x] 3. Skrinshot va ovoz yozish
- [x] 4. `report.md` yaratish
- [x] 5. Whisper (oflayn) transkripsiya — `faster-whisper`, CPU, int8
- [ ] 6. InDesign / Word integratsiyasi
- [ ] 7. Paketlash (.exe)

## Taxminlar (assumptions)

1. **Fayl ochish/saqlash** — Windowsda universal "fayl ochildi" hodisasi yo'q. Shuning uchun:
   `Ctrl+S / Ctrl+Shift+S / Ctrl+O / Ctrl+N` kombinatsiyalari `file` hodisasi sifatida yoziladi,
   va bitta oyna sarlavhasida yangi fayl nomi paydo bo'lsa `file: opened?` yoziladi.
   Menyu orqali saqlash hozircha faqat `click` sifatida ko'rinadi (6-bosqichda Word/InDesign API orqali aniqlashtiriladi).
2. **Matn yig'ish** — 2 soniya pauza, Enter, Tab, Esc, sichqoncha bosish, oyna almashishi yoki kombinatsiya bosilganda
   bitta `type` hodisasi chiqadi. Backspace oxirgi harfni o'chiradi; strelka bilan tahrir hisobga olinmaydi.
3. **O'z hotkeylarimiz** (Ctrl+Alt+S va h.k.) `hotkey` sifatida log qilinmaydi.
4. **Ovoz** — 16 kHz mono WAV, standart mikrofon. Ikkinchi bosishda yoki 120 s dan keyin to'xtaydi.
5. **Skrinshot** — barcha monitorlar bitta rasmda.
6. Kutubxonalar: `pynput` (klaviatura/sichqoncha/hotkey), `uiautomation` (element nomlari, parol aniqlash),
   `mss` (skrinshot), `sounddevice`+`soundfile` (ovoz), `psutil` (jarayon nomi).
7. **Whisper** — `faster-whisper` tanlandi (CPU'da tez, PyTorch kerak emas). Standart model `base`;
   o'zbek tili uchun `small` yoki `medium` aniqroq, lekin sekinroq. Til standart holatda avtomatik aniqlanadi.
8. Admin huquqi bilan ishlayotgan dasturlar ichidagi harakatlar, agar teach-by-doing oddiy rejimda ishlasa,
   Windows tomonidan bloklanishi mumkin.

## Testlar

```bash
pip install pytest
python -m pytest
```
Avtomatik testlar platformadan mustaqil qismlarni tekshiradi (matn yig'ish, maxfiylik, hodisalar, hisobot).
Windowsdagi qo'lda tekshiruv — [TESTING.md](TESTING.md).

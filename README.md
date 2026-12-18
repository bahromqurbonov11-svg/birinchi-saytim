# teach-by-doing

Windows'da ishlayotganingizda harakatlaringizni yozib oladi va sessiya oxirida
AI o'qib o'rganishi uchun `report.md` tayyorlaydi. **Hech narsa internetga yuborilmaydi.**

## O'rnatish

### Eng oson yo'l — o'rnatish fayli

`teach-by-doing-…-setup.exe` ni yuklab oling (Releases yoki Actions → **Artifacts** → `teach-by-doing-setup`)
va ishga tushiring: "Далее → Установить → Готово". Admin huquqi kerak emas.
Start menyusi va ish stolida yorliq paydo bo'ladi; xohlasangiz Windows bilan birga ishga tushadi.
Yozuvlar: **Документы\\teach-by-doing\\sessions**. O'chirish: "Программы и компоненты" (yozuvlar saqlanib qoladi).

### Oddiy yo'l — o'rnatishsiz (portable)

1. `teach-by-doing-…-windows.zip` ni yuklab oling:
   - [**Releases**](https://github.com/bahromqurbonov11-svg/birinchi-saytim/releases) sahifasidan, yoki
   - Releases bo'sh bo'lsa: [**Actions**](https://github.com/bahromqurbonov11-svg/birinchi-saytim/actions)
     → eng oxirgi yashil ✅ "Windows build" → **Xulosa** → pastdagi **Artifacts** → `teach-by-doing-portable`
     (GitHub'ga kirgan bo'lish kerak; 90 kun saqlanadi). Bu ZIP ni ochsangiz, ichida darhol `teach-by-doing.exe`.
2. ZIP ni istalgan papkaga oching (masalan `Hujjatlar\teach-by-doing`).
3. `teach-by-doing.exe` ni ikki marta bosing.

Windows "noma'lum noshir" deb ogohlantirishi mumkin (dastur raqamli imzolanmagan):
**Batafsil → Baribir ishga tushirish**. Sozlamalar (`config.toml`) va yozuvlar (`sessions\`) shu papkada saqlanadi.
Ovozni matnga aylantirish (Whisper) tayyor dasturga kirmaydi — kerak bo'lsa, quyidagi yo'ldan foydalaning.

### Dasturchi yo'li — manba koddan (Python 3.11+)

```bat
git clone https://github.com/bahromqurbonov11-svg/birinchi-saytim teach-by-doing
cd teach-by-doing
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

`.exe` ni o'zingiz yig'ish: `pip install pyinstaller` va `python packaging\build.py`.

## Ishlatish

Dastur **istalgan dasturda** ishlaydi (InDesign, Photoshop, Illustrator, CorelDRAW, Excel, brauzer…):
qaysi oyna ochiq, nimaga bosildi, qaysi tugmalar bosildi va ekran qanday ko'rinishda edi — shular yoziladi.
Word va InDesign uchun bundan tashqari chuqurroq ma'lumot (uslub, shrift, sahifa) olinadi — pastga qarang.

### Oddiy tartib

1. **teach-by-doing** ni oching — kichik oyna chiqadi. **▶ Boshlash** ni bosing. Oyna o'zi yig'iladi,
   soat yonida belgi yonadi. Odatdagidek ishlayvering.
2. Muammoni ko'rdingizmi? **`` ` `` ni 2 marta tez bosing** (Esc ostidagi tugma). Dastur shu zahoti
   ekranni suratga oladi — bu **"oldin"** holati. Belgi 🟠 to'q sariq bo'ladi.
3. Muammoni odatdagidek tuzating. Har bir bosish va tugma yozib boriladi.
   Oraliqda qo'shimcha surat kerak bo'lsa — **Ctrl + `** (hududni belgilaysiz).
4. Tuzatib bo'ldingizmi? Yana **`` ` `` ni 2 marta** bosing — **"keyin"** surati olinadi, belgi yashilga qaytadi.
   Bir sessiyada bir nechta muammo bo'lishi mumkin.
5. Ish tugadi: vazifalar panelidagi oynani oching (yoki belgini bosing) → **■ Tugatish**.
6. **🤖 AI uchun tayyorlash** → bitta ZIP fayl yaratiladi → **📂 Papkani ochish** → faylni nusxalab,
   AI suhbatiga (Claude, ChatGPT…) joylang va: *"Shu ish jarayonimni o'rgan, qanday tezroq qilsam bo'ladi?"* deb yozing.

Oynada **muammolar reyestri** turadi: `#1 ✓ #2 ✓ #3 ⏳` — ✓ tugallangan, ⏳ jarayonda (qancha vaqt
ketayotgani bilan), ✕ yakunlanmagan. Muammo boshlanganda va tugaganda soat yonida qisqa bildirishnoma
chiqadi («Muammo #3 boshlandi» / «Muammo #3 tugadi»). Muammolar ko'payib ketsa, oynada faqat oxirgi 9 tasi
ko'rinadi, eskilari bitta `+N ✓` belgisiga yig'iladi.

**Avtomatik suratlar.** Muammo boshida va oxirida — butun ekran. Bundan tashqari har bir tahrirdan
(Delete, Enter, Ctrl+V/X/Z, sudrash) 1 soniya keyin oxirgi bosilgan joy atrofidan ~600×400 qirqib olinadi
— kichik o'zgarishlar (bitta qator, bitta belgi) ham yaxshi ko'rinadi. Ketma-ket tahrirlar uchun bitta surat,
suratlar orasida kamida 3 soniya, hech narsa o'zgarmagan bo'lsa saqlanmaydi, parol oynalarida olinmaydi.
O'chirish: `config.toml` da `edit_screenshots = false`.

**Hisobot tuzilishi.** Har bir muammo — alohida blok: *Oyna, Sahifa, Uslublar, Tahrirlar soni → Oldin (surat)
→ Qilingan amallar (raqamlangan) → Keyin (surat)*. Sudrash ham yoziladi (qayerdan → qayerga).
Boshida statistika: tahrirlar muammo ichida/tashqarida, muammolar soni, jami va o'rtacha vaqt, eng uzog'i.

ZIP ichida: `report.md` (hisobot — AI uchun ko'rsatma bilan), muammo suratlari va xom yozuv `events.jsonl`.
Fayllar `sessions\AI uchun\` papkasida saqlanadi.

| Belgi (soat yonida) | Holat |
|-------|-------|
| 🔵 ko'k | tayyor, yozilmayapti |
| 🟢 yashil | yozilmoqda |
| 🟠 to'q sariq | muammo ustida ishlanmoqda |
| ⚪ kulrang | pauza |

Belgini bir marta bossangiz — oyna ochiladi; o'ng tugma — menyu. Oynani yopsangiz ham yozish to'xtamaydi.
Windows belgini `^` ichiga yashirsa, uni sudrab panelga chiqarib qo'ying.

### Tugmalar

| Tugmalar | Vazifasi |
|----------|----------|
| **`` ` `` `` ` ``** (2 marta tez) | Muammo: boshlash / tugatish, har safar avtomatik surat |
| **Ctrl + `** | Qo'shimcha skrinshot — hududni sichqoncha bilan belgilaysiz |

`` ` `` ni **bir marta** bossangiz — u odatdagidek yoziladi (rus tartibida **ё**): dastur faqat ikki marta
tez bosishni ushlaydi, bittasini dasturingizga qaytarib yuboradi. Shuning uchun tasodifiy bosish muammo boshlamaydi.

Ovozli izoh hozircha o'chiq (o'zbekcha nutqni matnga aylantirish hali ishonchli emas).
Yoqish: `config.toml` da `[hotkeys]` ostida `voice = "alt+`"`.

Dastur birikmalarni Windowsda **band qilib qo'yadi** — ular boshqa dasturga yetib bormaydi.
Biror dastur birikmani allaqachon egallagan bo'lsa (masalan Punto Switcher), bildirishnoma chiqadi
va `config.toml` da boshqasini tanlash mumkin (masalan `marker = "ctrl+alt+`"`). Win + ` ni Windows band qilgan.

### Hudud tanlab skrinshot

![Hudud tanlash](docs/hudud-tanlash.png)

Ctrl + ` bosilganda ekran "muzlaydi" va xiralashadi:
- sichqonchani bosib, tortib qo'yib yuboring — faqat shu hudud saqlanadi;
- shunchaki bir marta bosing — butun ekran saqlanadi;
- Esc yoki o'ng tugma — bekor qilish.

### Konsol buyruqlari (sozlash uchun)

```bat
python -m teach_by_doing --console        :: belgisiz, konsolda (xatolarni ko'rish uchun)
python -m teach_by_doing report sessions\2026-12-17_10-00-00
python -m teach_by_doing transcribe sessions\2026-12-17_10-00-00
```

Sozlash: `config.example.toml` ni `config.toml` ga nusxalang va o'zgartiring.
Ko'rinmas rejimda xato bo'lsa, u sessiya papkasidagi `error.log` ga yoziladi.

### Ovozli izohlarni matnga aylantirish (ixtiyoriy)

```bat
pip install faster-whisper
```
`config.toml` da `transcribe = true` qilsangiz, har sessiya oxirida avtomatik bajariladi.
Matn `transcripts.json` ga yoziladi va `report.md` da har bir 🎙 izoh ostida chiqadi.
Ovoz hech qayerga yuborilmaydi. Faqat model birinchi marta internetdan **yuklab olinadi**;
to'liq oflayn ishlash uchun modelni oldindan yuklab, `whisper_model` ga uning papkasini yozing.

## Nima yoziladi

`sessions/<sana_vaqt>/` ichida:

- `events.jsonl` — har bir hodisa bitta JSON qator: `window`, `click` (UI Automation element nomi bilan),
  `type` (yig'ilgan matn), `hotkey`, `key`, `file`, `screenshot`, `voice`, `problem_start`/`problem_end`, `pause`/`resume`
- `screens/screen_NNN.png` (muammo boshidagi/oxiridagi avtomatik suratlar ham), `audio/voice_NNN.wav`
- `report.md` — xronologiya, dasturlar bo'yicha guruhlangan, muammo belgilari alohida ro'yxatda

## Word va InDesign (qo'shimcha chuqur ma'lumot)

Boshqa dasturlarda ham hammasi yoziladi; Word yoki InDesign oldinda bo'lsa esa, dastur ular bilan COM (rasmiy boshqaruv yo'li) orqali "gaplashadi":

- **Fayllar aniq:** ochildi, yangi hujjat, saqlandi, boshqa nom bilan saqlandi, yopildi.
- **Har bosish, tugma birikmasi va Enter dan keyin** — nima o'zgargani: tanlangan narsa (matn / rasm / ramka),
  uslub (masalan *Sarlavha 1*), belgi va obyekt uslubi, shrift, o'lcham, sahifa. Faqat o'zgargani yoziladi.
- Hisobotda alohida bo'lim: qaysi hujjatlar bilan ishlangan va qaysi uslublar ko'p ishlatilgan.
- **Hujjat ichidagi matn o'qilmaydi** — faqat nomlar va sozlamalar.

Namuna: [docs/namuna-hisobot.md](docs/namuna-hisobot.md). O'chirish: `config.toml` da `app_integration = false`.

## Maxfiylik

- Fokusdagi element **parol maydoni** bo'lsa (UIA `IsPassword`), matn umuman saqlanmaydi —
  faqat `redacted: true` belgisi (harflar soni ham emas).
- UIA fokusni aniqlay olmasa — xavfsizlik uchun matn **yozilmaydi**.
- Oyna sarlavhasida `password`, `parol`, `login`, `KeePass`, `Bitwarden` kabi so'zlar bo'lsa ham matn yozilmaydi.
- Parol maydoniga bosilganda element nomi `[parol maydoni]` deb almashtiriladi.
- `sessions/` va `config.toml` `.gitignore` da.

## Bosqichlar

- [x] 1. Skelet: config, `events.jsonl`, aktiv oyna, sichqoncha, klaviatura
- [x] 2. Hotkeylar 
- [x] 3. Skrinshot va ovoz yozish
- [x] 4. `report.md` yaratish
- [x] 5. Whisper (oflayn) transkripsiya — `faster-whisper`, CPU, int8
- [x] 5½. Paneldagi belgi, kamyob tugmalar, hudud tanlab skrinshot
- [x] 6. Word / InDesign integratsiyasi (COM): aniq fayl hodisalari, uslub, shrift, sahifa
- [x] 7. Paketlash: `.exe` (PyInstaller), GitHub Actions'da Windows testlari, `--selftest`, Releases
- [x] 9. Tahrirdan keyingi qirqilgan avto-suratlar, sudrash, hisobotda har muammo uchun blok, statistika
- [x] 8. Oyna (Boshlash / Tugatish / AI uchun ZIP), muammo — ` ikki marta + avtomatik "oldin/keyin" suratlari

## Qarorlar

- **AI xizmatlariga ulanish yo'q** (2026-12-17). Dastur mustaqil ishlaydi: Claude/OpenAI/Gemini API,
  bulutga avtomatik yuklash qo'shilmaydi. Natija — `sessions/<sana>/` papkasi (`report.md`, skrinshotlar, ovoz);
  uni AIga foydalanuvchi o'zi yuklaydi. Ovoz faqat lokal Whisper bilan matnga aylantiriladi.
  Sabab: maxfiylik va qo'shimcha to'lovsiz ishlash. (Eslatma: Claude API ovozni qabul qilmaydi.)

## Taxminlar (assumptions)

1. **Fayl ochish/saqlash** — Windowsda universal "fayl ochildi" hodisasi yo'q. Shuning uchun:
   `Ctrl+S / Ctrl+Shift+S / Ctrl+O / Ctrl+N` kombinatsiyalari `file` hodisasi sifatida yoziladi,
   va bitta oyna sarlavhasida yangi fayl nomi paydo bo'lsa `file: opened?` yoziladi.
   Menyu orqali saqlash hozircha faqat `click` sifatida ko'rinadi (6-bosqichda Word/InDesign API orqali aniqlashtiriladi).
2. **Matn yig'ish** — 2 soniya pauza, Enter, Tab, Esc, sichqoncha bosish, oyna almashishi yoki kombinatsiya bosilganda
   bitta `type` hodisasi chiqadi. Backspace oxirgi harfni o'chiradi; strelka bilan tahrir hisobga olinmaydi.
3. **O'z hotkeylarimiz** (Ctrl+`, Alt+`, `) `hotkey` yoki matn sifatida log qilinmaydi.
4. **Ovoz** — 16 kHz mono WAV, standart mikrofon. Ikkinchi bosishda yoki 120 s dan keyin to'xtaydi.
5. **Skrinshot** — barcha monitorlar bitta rasmda.
6. Kutubxonalar: `pynput` (klaviatura/sichqoncha), Windows `RegisterHotKey` (hotkeylar), `pystray` (belgi), `tkinter` (hudud tanlash), `uiautomation` (element nomlari, parol aniqlash),
   `mss` (skrinshot), `sounddevice`+`soundfile` (ovoz), `psutil` (jarayon nomi), `pywin32` (Word/InDesign COM).
7. **Ko'rinmaslik** — `pythonw` orqali konsolsiz ishlaydi; bildirishnoma faqat xato bo'lsa chiqadi
   (masalan tugma band bo'lsa yoki mikrofon ishlamasa). Dastur ikkinchi marta ishga tushmaydi (bitta belgi).
   Hudud tanlash oynasi paytidagi bosishlar va o'z oynalarimiz yozib olinmaydi.
8. **Whisper** — `faster-whisper` tanlandi (CPU'da tez, PyTorch kerak emas). Standart model `base`;
   o'zbek tili uchun `small` yoki `medium` aniqroq, lekin sekinroq. Til standart holatda avtomatik aniqlanadi.
9. **Word/InDesign** — holat har 2 soniyada (fayllar) va har bosishdan 0.35 s keyin (uslub va h.k.) faqat
   shu dastur oldinda bo'lganda so'raladi. Dastur band bo'lsa (dialog ochiq), so'rov jimgina o'tkazib yuboriladi.
   Bu dasturlarda Ctrl+S va sarlavha bo'yicha taxminiy fayl hodisalari yozilmaydi — COM aniqrog'ini beradi.
   InDesign: `InDesign.Application` orqali (versiyadan mustaqil); bir nechta versiya o'rnatilgan bo'lsa,
   oxirgi ro'yxatdan o'tgani ishlatiladi.
10. Admin huquqi bilan ishlayotgan dasturlar ichidagi harakatlar, agar teach-by-doing oddiy rejimda ishlasa,
   Windows tomonidan bloklanishi mumkin.

## Avtomatik yig'ish (GitHub Actions)

Har `main` ga yuklashda GitHub'ning Windows kompyuterida: testlar → `.exe` yig'iladi →
`teach-by-doing.exe --selftest` bilan o'zini tekshiradi (belgi, tugmalar, ovoz kutubxonalari, UIA, COM).
Natija **Actions** sahifasida jadval ko'rinishida.

**Release chiqarish (telefondan ham bo'ladi):** repo → **Releases** → **Draft a new release** →
*Choose a tag* ga `v0.7.0` (yangi versiya) yozib **Create new tag** → **Publish release**.
Bir necha daqiqadan keyin ZIP o'sha Release'ga avtomatik qo'shiladi.

## Testlar

```bash
pip install pytest
python -m pytest
```
Avtomatik testlar platformadan mustaqil qismlarni tekshiradi (matn yig'ish, maxfiylik, hodisalar, hisobot).
Windowsdagi qo'lda tekshiruv — [TESTING.md](TESTING.md).

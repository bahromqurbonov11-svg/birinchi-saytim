"""Windows .exe yig'ish (PyInstaller). Faqat Windowsda ishlaydi.

    pip install -r requirements.txt pyinstaller
    python packaging/build.py

Natija: dist/teach-by-doing/teach-by-doing.exe (+ yonidagi kutubxonalar)
        dist/teach-by-doing-<versiya>-windows.zip
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import teach_by_doing  # noqa: E402
from teach_by_doing.tray import make_icon  # noqa: E402

NAME = "teach-by-doing"
BUILD = ROOT / "build"
DIST = ROOT / "dist"


def make_ico() -> Path:
    BUILD.mkdir(exist_ok=True)
    ico = BUILD / "icon.ico"
    make_icon("recording", 256).save(ico, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (256, 256)])
    return ico


def main() -> int:
    if sys.platform != "win32":
        print("Bu skript faqat Windowsda .exe yig'adi.", file=sys.stderr)
        return 1
    import PyInstaller.__main__

    ico = make_ico()
    args = [
        str(ROOT / "packaging" / "launcher.py"),
        "--name", NAME,
        "--noconfirm", "--clean",
        "--windowed",            # konsol oynasi yo'q
        "--onedir",              # bitta faylga qaraganda tez ochiladi, antiviruslar kamroq shubhalanadi
        "--icon", str(ico),
        "--distpath", str(DIST),
        "--workpath", str(BUILD / "pyinstaller"),
        "--specpath", str(BUILD),
        # Windows backendlari dinamik yuklanadi — PyInstaller o'zi topmaydi
        "--hidden-import", "pynput.keyboard._win32",
        "--hidden-import", "pynput.mouse._win32",
        "--hidden-import", "pystray._win32",
        "--hidden-import", "PIL._tkinter_finder",
        "--hidden-import", "win32timezone",
        "--collect-all", "uiautomation",   # UIA DLL lari
        "--collect-all", "comtypes",
        "--collect-data", "sounddevice",   # PortAudio DLL
        "--collect-data", "_sounddevice_data",
        "--collect-data", "_soundfile_data",  # libsndfile DLL
        # Og'ir va ixtiyoriy: Whisper .exe ga kirmaydi (README ga qarang)
        "--exclude-module", "faster_whisper",
        "--exclude-module", "ctranslate2",
        "--exclude-module", "torch",
    ]
    PyInstaller.__main__.run(args)

    app = DIST / NAME
    shutil.copy(ROOT / "config.example.toml", app / "config.example.toml")
    (app / "O'QING.txt").write_text(
        "teach-by-doing\r\n\r\n"
        "1. teach-by-doing.exe ni ikki marta bosing.\r\n"
        "2. Soat yonida yashil nuqta paydo bo'ladi - yozib olish boshlandi.\r\n"
        "3. PrintScreen (yoki Alt+`) skrinshot, Ctrl+` ovozli izoh, Ctrl+Alt+` muammo belgisi.\r\n"
        "   (` - Esc ostidagi tugma, rus tartibida E bilan nuqtalar)\r\n"
        "4. Tugatish: belgini bosing -> 'Tugatish va hisobot'.\r\n"
        "5. Natija: shu papkadagi sessions\\ ichida (report.md).\r\n\r\n"
        "Sozlash: config.example.toml ni config.toml deb nusxalang.\r\n",
        encoding="utf-8",
    )
    zip_base = DIST / f"{NAME}-{teach_by_doing.__version__}-windows"
    archive = shutil.make_archive(str(zip_base), "zip", root_dir=DIST, base_dir=NAME)
    print(f"Tayyor: {app / (NAME + '.exe')}\nArxiv: {archive}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

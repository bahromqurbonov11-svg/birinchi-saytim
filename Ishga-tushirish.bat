@echo off
rem teach-by-doing ni ko'rinmas rejimda ishga tushiradi (faqat soat yonidagi belgi).
cd /d "%~dp0"
if exist ".venv\Scripts\pythonw.exe" (
    start "" ".venv\Scripts\pythonw.exe" -m teach_by_doing
) else (
    start "" pythonw -m teach_by_doing
)

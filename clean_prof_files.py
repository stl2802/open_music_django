"""
Скрипт для удаления .prof файлов от Django Silk
"""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

prof_files = list(BASE_DIR.glob("*.prof"))

if prof_files:
    print(f"Найдено {len(prof_files)} .prof файлов")
    for prof_file in prof_files:
        try:
            prof_file.unlink()
            print(f"Удален: {prof_file.name}")
        except Exception as e:
            print(f"Ошибка при удалении {prof_file.name}: {e}")
    print("Готово!")
else:
    print("Файлы .prof не найдены")

from pathlib import Path
import json
from datetime import datetime

from core.config import PROJECTS


def timestamp() -> str:
    """Текущее время в ISO-формате."""
    return datetime.now().isoformat(timespec="seconds")


def ensure_dir(path: Path) -> None:
    """Создает директорию, если ее нет."""
    path.mkdir(parents=True, exist_ok=True)


def read_json(path: Path) -> dict:
    """Читает JSON-файл."""
    if not path.exists():
        return {}

    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def write_json(path: Path, data: dict) -> None:
    """Записывает JSON-файл красиво."""
    ensure_dir(path.parent)

    with open(path, "w", encoding="utf-8") as f:
        json.dump(
            data,
            f,
            indent=4,
            ensure_ascii=False
        )


def save_text(path: Path, text: str) -> None:
    """Сохраняет текстовый файл."""
    ensure_dir(path.parent)

    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def copy_if_missing(source: Path, target: Path) -> bool:
    """
    Копирует файл только если целевой отсутствует.

    Возвращает True если копирование произошло.
    """

    ensure_dir(target.parent)

    if target.exists():
        return False

    import shutil

    shutil.copy2(source, target)

    return True


def find_projects() -> list[str]:
    """
    Возвращает список всех проектов.
    """

    if not PROJECTS.exists():
        return []

    return sorted(
        [
            folder.name
            for folder in PROJECTS.iterdir()
            if folder.is_dir()
        ]
    )


def find_audio(audio_dir: Path) -> Path | None:
    """
    Возвращает первый mp3-файл.
    """

    files = sorted(audio_dir.glob("*.mp3"))

    if not files:
        return None

    return files[0]


def slugify(text: str) -> str:
    """
    Делает безопасное имя файла.
    """

    bad = '<>:"/\\|?*'

    for ch in bad:
        text = text.replace(ch, "_")

    return text.strip()

import hashlib
import json
from pathlib import Path


def compute_json_hash(data: dict) -> str:
    """
    Создаёт стабильный hash для JSON-структуры.

    Важно:
    - сортирует ключи
    - гарантирует одинаковый результат при одинаковом содержимом
    """

    normalized = json.dumps(
        data,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":")
    )

    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def compute_file_hash(path: Path) -> str:
    """
    Хэш файла JSON через его содержимое.
    """

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    return compute_json_hash(data)
from pathlib import Path
import shutil
import json
from datetime import datetime

ROOT = Path(__file__).resolve().parent
PROJECTS_DIR = ROOT / "projects"

PROJECT_FOLDERS = [
    "assets/audio",
    "assets/subtitles",
    "assets/lyrics",
    "assets/reference",

    "prompts/image",
    "prompts/video",
    "prompts/llm",

    "styles",

    "storyboards",
    "images",
    "videos",
    "renders",

    "workflow",
    "cache",
    "logs"
]


def create_project(mp3_path: Path):

    project_name = mp3_path.stem

    project_dir = PROJECTS_DIR / project_name

    if project_dir.exists():
        print(f"[SKIP] Проект '{project_name}' уже существует.")
        return

    print(f"\n[CREATE] {project_name}")

    for folder in PROJECT_FOLDERS:
        (project_dir / folder).mkdir(parents=True, exist_ok=True)

    audio_target = (
        project_dir /
        "assets" /
        "audio" /
        mp3_path.name
    )

    shutil.copy2(mp3_path, audio_target)

    metadata = {
        "id": datetime.now().strftime("%Y%m%d_%H%M%S"),
        "title": project_name,
        "artist": "",
        "status": "initialized",
        "created": datetime.now().isoformat(),
        "version": 1,
        "generator": "",
        "style": ""
    }

    with open(project_dir / "project.json", "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=4, ensure_ascii=False)

    print("[OK] Структура создана.")
    print("[OK] MP3 скопирован.")


def main():

    PROJECTS_DIR.mkdir(exist_ok=True)

    mp3_files = list(PROJECTS_DIR.glob("*.mp3"))

    if not mp3_files:
        print("В projects нет новых mp3.")
        return

    for mp3 in mp3_files:
        create_project(mp3)


if __name__ == "__main__":
    main()
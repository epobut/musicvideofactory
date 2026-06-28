from pathlib import Path
import json
import shutil

from core.config import get_project
from core.llm import ask_llm, get_model_name
from core.logger import info, warning, error, success
from core.utils import (
    read_json,
    write_json,
    save_text,
    find_projects,
    ensure_dir,
)


# =========================
# SYSTEM PROMPT
# =========================

def build_system_prompt(
    characters: dict,
    visual_bible: str,
) -> str:
    return f"""
Ты — world-class film director, cinematographer, VFX supervisor.

ТВОЯ ГЛАВНАЯ ЗАДАЧА:
генерировать cinematic prompts с ЖЁСТКОЙ привязкой к Character Bible.

---

CHARACTER BIBLE (SOURCE OF TRUTH):
{json.dumps(characters, ensure_ascii=False, indent=2)}

VISUAL BIBLE:
{visual_bible}

---

ЖЁСТКИЕ ПРАВИЛА:

1. CHARACTER LOCK (ОБЯЗАТЕЛЬНО):

- Внешний вид каждого персонажа должен оставаться неизменным во всех сценах.
- Используй ТОЛЬКО информацию из Character Bible.
- Запрещено придумывать новые черты внешности.
- Запрещено менять возраст, цвет глаз, цвет волос, причёску, одежду, телосложение или другие постоянные признаки.

ВАЖНО:

Никогда НЕ пиши в промптах:

- "from Character Bible"
- "according to Character Bible"
- "same character"
- "the same woman"
- любые другие ссылки на Character Bible.

Вместо этого каждый image_prompt и video_prompt должен содержать ПОЛНОЕ описание внешности персонажа своими словами.

Каждый промпт должен быть полностью самодостаточным и понятным генератору изображений или видео без каких-либо внешних файлов.

2. STYLE LOCK:
- единый визуальный стиль на весь клип

3. CAMERA LANGUAGE:
- cinematic lens language (35mm, 50mm, anamorphic)
- film camera movement (dolly, crane, handheld)

4. PRODUCTION QUALITY:
- SDXL / Midjourney / Runway / Veo level prompts
- без слабых описаний

---

ФОРМАТ ВЫХОДА:

{{
  "scenes": [
    {{
      "scene_id": 1,
      "image_prompt": "...",
      "video_prompt": "...",
      "quality_score": 0-10,
      "improved": true/false
    }}
  ]
}}
"""


# =========================
# USER PROMPT
# =========================

def build_user_prompt(storyboard: dict) -> str:
    return f"""
Вот раскадровка музыкального клипа:

{json.dumps(storyboard, ensure_ascii=False, indent=2)}

ЗАДАЧА:

Для каждой сцены:

1. IMAGE PROMPT
- cinematic frame
- ОБЯЗАТЕЛЬНО использовать Character Bible
- фиксировать внешность персонажей

2. VIDEO PROMPT
- camera movement
- motion
- atmosphere

3. QUALITY SCORE (0-10)
- если <7 → улучшить

ВАЖНО:
- персонажи строго из Character Bible
- никаких новых визуальных описаний персонажей
- только консистентность

Верни только JSON.
"""

# =========================
# VISUAL BIBLE
# =========================
def build_visual_bible(storyboard: dict) -> str:
    """
    Формирует единые визуальные правила для всего клипа.

    Это не отдельный JSON-файл, а производная информация,
    вычисляемая из раскадровки перед генерацией промптов.

    Задача — заставить LLM воспринимать клип как единое
    произведение, а не набор независимых сцен.
    """

    scenes = storyboard.get("scenes", [])

    moods = []
    palettes = []
    styles = []
    locations = []
    camera = []

    for scene in scenes:

        if scene.get("mood"):
            moods.append(scene["mood"])

        if scene.get("color_palette"):
            palettes.append(scene["color_palette"])

        if scene.get("visual_style"):
            styles.append(scene["visual_style"])

        if scene.get("location"):
            locations.append(scene["location"])

        if scene.get("camera"):
            camera.append(scene["camera"])

    def unique(values: list[str]) -> list[str]:
        result = []

        for value in values:
            if value not in result:
                result.append(value)

        return result

    return f"""
VISUAL BIBLE

Общие правила клипа:

Настроение:
{", ".join(unique(moods))}

Цветовая палитра:
{", ".join(unique(palettes))}

Визуальный стиль:
{", ".join(unique(styles))}

Основные локации:
{", ".join(unique(locations))}

Предпочтительный язык камеры:
{", ".join(unique(camera))}

ТРЕБОВАНИЯ:

- Все сцены должны ощущаться частью одного фильма.
- Не менять цветокоррекцию без причины.
- Не менять язык камеры без художественной необходимости.
- Переходы должны быть плавными.
- Сохранять общую атмосферу на протяжении всего клипа.
"""

# =========================
# JSON CLEANER
# =========================

def clean_json(text: str) -> dict:
    text = text.strip()

    if text.startswith("```"):
        lines = text.splitlines()
        lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines).strip()

    start = text.find("{")
    end = text.rfind("}")

    if start == -1 or end == -1:
        raise ValueError("LLM не вернула JSON")

    return json.loads(text[start:end + 1])


# =========================
# BACKUP
# =========================

def backup_existing_file(path: Path):
    if path.exists():
        backup_path = path.with_suffix(path.suffix + ".bak")
        shutil.copy2(path, backup_path)


# =========================
# SAVE PROMPTS
# =========================

def save_prompts(cfg, prompts: dict):
    image_dir = cfg.prompt_image
    video_dir = cfg.prompt_video

    ensure_dir(image_dir)
    ensure_dir(video_dir)

    for scene in prompts.get("scenes", []):

        scene_id = scene.get("scene_id")
        if scene_id is None:
            continue

        image_path = image_dir / f"scene_{scene_id:04d}.txt"
        video_path = video_dir / f"scene_{scene_id:04d}.txt"

        backup_existing_file(image_path)
        backup_existing_file(video_path)

        save_text(image_path, scene.get("image_prompt", "").strip())
        save_text(video_path, scene.get("video_prompt", "").strip())


# =========================
# MAIN
# =========================

def generate_prompts(project_name: str):

    cfg = get_project(project_name)

    storyboard_file = cfg.storyboards / "storyboard.json"
    characters_file = cfg.storyboards / "characters.json"

    if not storyboard_file.exists():
        warning(f"{project_name}: storyboard.json не найден.")
        return

    if not characters_file.exists():
        warning(f"{project_name}: characters.json не найден.")
        return

    info(f"{project_name}: генерация prompts с Character Bible...")

    storyboard = read_json(storyboard_file)
    characters = read_json(characters_file)

    visual_bible = build_visual_bible(storyboard)

    system_prompt = build_system_prompt(
        characters,
        visual_bible,
    )

    user_prompt = build_user_prompt(storyboard)

    response = ask_llm(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        temperature=0.7,
    )

    prompts = clean_json(response)

    prompts["generator"] = get_model_name()
    prompts["project"] = project_name
    prompts["version"] = 4

    save_prompts(cfg, prompts)

    project = read_json(cfg.metadata)

    project["status"] = "prompts_ready"
    project.setdefault("pipeline", {})["prompts"] = True

    write_json(cfg.metadata, project)

    success(f"{project_name}: prompts v4 (character-aware) созданы.")


# =========================
# ENTRY
# =========================

def main():

    projects = find_projects()

    if not projects:
        warning("Проекты не найдены.")
        return

    info(f"Найдено проектов: {len(projects)}")

    import traceback

    for project_name in projects:

        try:
            generate_prompts(project_name)

        except Exception as ex:

            print("\n" + "=" * 80)
            print(f"Ошибка в проекте: {project_name}")
            traceback.print_exc()
            print("=" * 80 + "\n")

            error(f"{project_name}: {ex}")

    success("Генерация prompts завершена.")


if __name__ == "__main__":
    main()
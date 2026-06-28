from core.config import get_project
from core.llm import ask_llm, get_model_name
from core.logger import info, warning, error, success
from core.utils import (
    read_json,
    write_json,
    find_projects,
    compute_json_hash,
)


# =========================
# SYSTEM PROMPT
# =========================

def build_system_prompt() -> str:
    return """
Ты — senior character designer и concept artist.

Твоя задача:
из раскадровки музыкального клипа выделить ВСЕХ персонажей
и создать Character Bible.

ЖЁСТКИЕ ПРАВИЛА:
- только JSON
- без Markdown
- без пояснений

ВАЖНО:
- объединяй одинаковых персонажей
- не создавай дубликаты
- делай стабильные визуальные описания

ФОРМАТ:

{
  "characters": {
    "character_id": {
      "name": "",
      "visual_description": "",
      "face": "",
      "hair": "",
      "body": "",
      "clothing": "",
      "style_notes": ""
    }
  }
}
"""


# =========================
# USER PROMPT
# =========================

def build_user_prompt(storyboard: dict) -> str:
    return f"""
Вот раскадровка музыкального клипа:

{storyboard}

Задача:
- извлечь персонажей
- объединить одинаковых
- создать Character Bible

Верни только JSON.
"""


# =========================
# JSON CLEAN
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

    import json
    return json.loads(text[start:end + 1])


# =========================
# CORE LOGIC
# =========================

def extract_characters(project_name: str):

    cfg = get_project(project_name)

    storyboard_file = cfg.storyboards / "storyboard.json"
    characters_file = cfg.storyboards / "characters.json"

    if not storyboard_file.exists():
        warning(f"{project_name}: storyboard.json не найден.")
        return

    info(f"{project_name}: проверка Character Bible cache...")

    storyboard = read_json(storyboard_file)

    current_hash = compute_json_hash(storyboard)

    # =========================
    # CACHE CHECK
    # =========================

    if characters_file.exists():

        existing = read_json(characters_file)

        if existing.get("storyboard_hash") == current_hash:

            info(f"{project_name}: Character Bible актуален (cache hit).")
            return

    # =========================
    # GENERATE
    # =========================

    info(f"{project_name}: генерация Character Bible...")

    response = ask_llm(
        system_prompt=build_system_prompt(),
        user_prompt=build_user_prompt(storyboard),
        temperature=0.3,
    )

    characters = clean_json(response)

    # =========================
    # ENRICH METADATA
    # =========================

    characters["storyboard_hash"] = current_hash
    characters["generator"] = get_model_name()
    characters["project"] = project_name
    characters["version"] = 1

    # =========================
    # SAVE
    # =========================

    write_json(characters_file, characters)

    success(f"{project_name}: Character Bible обновлён.")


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
            extract_characters(project_name)

        except Exception as ex:

            print("\n" + "=" * 80)
            print(f"Ошибка в проекте: {project_name}")
            traceback.print_exc()
            print("=" * 80 + "\n")

            error(f"{project_name}: {ex}")

    success("Character extraction завершён.")


if __name__ == "__main__":
    main()
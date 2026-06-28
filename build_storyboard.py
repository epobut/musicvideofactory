import json

from core.config import get_project
from core.llm import ask_llm, get_model_name
from core.logger import info, warning, error, success
from core.utils import (
    find_projects,
    read_json,
    write_json,
)


def build_system_prompt() -> str:
    """
    Системный промпт для LLM.

    Его задача — объяснить модели роль режиссера музыкального клипа,
    требования к раскадровке и формат ответа.

    Промпт специально вынесен в отдельную функцию по нескольким причинам:

    1. Его удобно редактировать независимо от логики программы.

    2. В дальнейшем его можно заменить чтением из файла:
       prompts/llm/system_storyboard.txt

    3. Можно будет хранить несколько промптов
       (cinematic, anime, realistic, noir и т.д.)
       и выбирать их из project.json.

    Функция должна возвращать обычную строку.

    Временно возвращается заглушка.
    """

    return "ТУТ БУДЕТ ПРОМПТ"

def build_user_prompt(song_data: dict) -> str:
    """
    Формирует пользовательский промпт.

    В отличие от системного промпта, который почти никогда
    не меняется, здесь находится вся информация
    о конкретной песне.

    Модель получает уже разобранный song_data.json
    и должна построить режиссёрскую раскадровку.

    Возвращается обычный текст, который затем будет
    передан в ask_llm().

    Формат ответа модели ОБЯЗАТЕЛЬНО должен быть JSON.

    Никакого Markdown.

    Никаких пояснений.

    Только JSON.
    """

    return f"""
Название песни:
{song_data["title"]}

Язык:
{song_data["language"]}

Длительность:
{song_data["duration"]} секунд

Количество сегментов:
{song_data["segment_count"]}

Полный текст песни:

{song_data["full_text"]}


Сегменты песни (JSON):

{json.dumps(song_data["segments"], ensure_ascii=False, indent=2)}


Построй подробную режиссёрскую раскадровку.

Для каждого сегмента необходимо определить:

- номер сегмента;
- эмоциональное состояние;
- краткое описание происходящего;
- тип сцены;
- место действия;
- время суток;
- основные объекты;
- цветовую гамму;
- движение камеры;
- движение персонажей;
- настроение;
- визуальный стиль;
- кинематографические референсы;
- плавный переход к следующей сцене.

Ответ должен быть СТРОГО в формате JSON.

Без Markdown.

Без комментариев.

Без пояснений.
"""
def clean_json(text: str) -> dict:
    """
    Некоторые модели могут вернуть ответ в виде:

    ```json
    {
        ...
    }
    ```

    либо добавить пояснения до или после JSON.

    Функция пытается извлечь только JSON и преобразовать
    его в словарь Python.

    При ошибке возбуждается исключение.
    """

    text = text.strip()

    if text.startswith("```"):
        lines = text.splitlines()

        if lines:
            lines = lines[1:]

        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]

        text = "\n".join(lines).strip()

    start = text.find("{")
    end = text.rfind("}")

    if start == -1 or end == -1:
        raise ValueError("LLM не вернула JSON.")

    text = text[start:end + 1]

    return json.loads(text)


def update_project(project: dict) -> dict:
    """
    Обновляет project.json после успешного
    построения раскадровки.

    Возвращает обновлённый словарь.
    """

    project["status"] = "storyboard_ready"

    if "pipeline" not in project:
        project["pipeline"] = {}

    project["pipeline"]["storyboard"] = True

    return project

def build_storyboard(project_name: str):
    """
    Основная функция построения раскадровки.

    Последовательность работы:

    1. Загружает song_data.json.

    2. Формирует системный промпт.

    3. Формирует пользовательский промпт.

    4. Отправляет запрос в LLM.

    5. Получает JSON.

    6. Проверяет корректность ответа.

    7. Сохраняет storyboard.json.

    8. Обновляет project.json.
    """

    cfg = get_project(project_name)

    song_data_file = cfg.storyboards / "song_data.json"

    if not song_data_file.exists():
        warning(f"{project_name}: song_data.json отсутствует.")
        return

    info(f"{project_name}: построение раскадровки...")

    song_data = read_json(song_data_file)

    system_prompt = build_system_prompt()

    user_prompt = build_user_prompt(song_data)

    response = ask_llm(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        temperature=0.7,
    )

    storyboard = clean_json(response)
    storyboard["generator"] = get_model_name()
    storyboard["project"] = project_name
    storyboard["version"] = 1

    storyboard_file = cfg.storyboards / "storyboard.json"

    write_json(
        storyboard_file,
        storyboard,
    )

    project = read_json(cfg.metadata)

    project = update_project(project)

    write_json(
        cfg.metadata,
        project,
    )

    success(f"{project_name}: storyboard.json создан.")


def main():
    """
    Точка входа.

    Скрипт автоматически проходит по всем проектам,
    находящимся в папке projects.

    Для каждого проекта строится собственная
    раскадровка независимо от остальных.

    Ошибка одного проекта не должна останавливать
    обработку остальных.
    """

    projects = find_projects()

    if not projects:
        warning("Проекты не найдены.")
        return

    info(f"Найдено проектов: {len(projects)}")

    import traceback

    for project_name in projects:

        try:

            build_storyboard(project_name)

        except Exception as ex:

            print("\n" + "=" * 80)
            print(f"Ошибка в проекте: {project_name}")
            traceback.print_exc()
            print("=" * 80 + "\n")

            error(f"{project_name}: {ex}")

    success("Построение раскадровок завершено.")


if __name__ == "__main__":
    main()
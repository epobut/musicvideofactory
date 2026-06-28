from pathlib import Path
import json
import re

import pysrt

from core.config import get_project
from core.logger import info, warning, error, success
from core.utils import find_projects, read_json, write_json


def srt_time_to_seconds(time_obj) -> float:
    """
    Преобразует объект времени pysrt в секунды.
    """

    return (
        time_obj.hours * 3600
        + time_obj.minutes * 60
        + time_obj.seconds
        + time_obj.milliseconds / 1000
    )


def analyze_project(project_name: str):

    cfg = get_project(project_name)

    srt_files = sorted(cfg.subtitles.glob("*.srt"))

    if not srt_files:
        warning(f"{project_name}: SRT не найден.")
        return

    srt_file = srt_files[0]

    info(f"{project_name}: анализ субтитров...")

    subtitles = pysrt.open(str(srt_file), encoding="utf-8")

    segments = []

    full_text = []

    total_words = 0

    for index, sub in enumerate(subtitles, start=1):

        text = " ".join(sub.text.split())

        start = srt_time_to_seconds(sub.start)

        end = srt_time_to_seconds(sub.end)

        duration = round(end - start, 3)

        words = re.findall(r"\b[\w'-]+\b", text, flags=re.UNICODE)

        total_words += len(words)

        full_text.append(text)

        segments.append(
            {
                "index": index,
                "start": round(start, 3),
                "end": round(end, 3),
                "duration": duration,
                "text": text,
                "word_count": len(words),
            }
        )

    duration = round(segments[-1]["end"], 3)

    song_data = {
        "title": srt_file.stem,
        "language": "unknown",
        "duration": duration,
        "segment_count": len(segments),
        "word_count": total_words,
        "full_text": "\n".join(full_text),
        "segments": segments,
    }

    output_file = cfg.storyboards / "song_data.json"

    write_json(output_file, song_data)

    project = read_json(cfg.metadata)

    project["updated"] = __import__("datetime").datetime.now().isoformat(timespec="seconds")

    project["status"] = "analyzed"

    if "pipeline" not in project:
        project["pipeline"] = {}

    project["pipeline"]["analyzed"] = True

    write_json(cfg.metadata, project)

    success(f"{project_name}: создан storyboards/song_data.json")


def main():

    projects = find_projects()

    if not projects:
        warning("Проекты не найдены.")
        return

    info(f"Найдено проектов: {len(projects)}")

    for project_name in projects:

        try:

            analyze_project(project_name)

        except Exception as ex:

            error(f"{project_name}: {ex}")


if __name__ == "__main__":
    main()
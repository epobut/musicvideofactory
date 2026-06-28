from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROJECTS = ROOT / "projects"


# ===========================
# Video
# ===========================

VIDEO_WIDTH = 1920
VIDEO_HEIGHT = 1080
VIDEO_FPS = 30

@dataclass(slots=True)
class ProjectConfig:

    name: str
    root: Path

    assets: Path
    audio: Path
    subtitles: Path
    lyrics: Path
    reference: Path

    prompts: Path
    prompt_image: Path
    prompt_video: Path
    prompt_llm: Path

    styles: Path

    storyboards: Path

    images: Path

    videos: Path

    renders: Path

    workflow: Path

    cache: Path

    logs: Path

    metadata: Path


def get_project(name: str) -> ProjectConfig:

    root = PROJECTS / name

    return ProjectConfig(

        name=name,

        root=root,

        assets=root / "assets",

        audio=root / "assets/audio",

        subtitles=root / "assets/subtitles",

        lyrics=root / "assets/lyrics",

        reference=root / "assets/reference",

        prompts=root / "prompts",

        prompt_image=root / "prompts/image",

        prompt_video=root / "prompts/video",

        prompt_llm=root / "prompts/llm",

        styles=root / "styles",

        storyboards=root / "storyboards",

        images=root / "images",

        videos=root / "videos",

        renders=root / "renders",

        workflow=root / "workflow",

        cache=root / "cache",

        logs=root / "logs",

        metadata=root / "project.json",
    )
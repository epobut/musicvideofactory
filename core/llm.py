from pathlib import Path
import os

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

# =========================
# CONFIG
# =========================

PROVIDER = os.getenv("LLM_PROVIDER", "gemini")

GEMINI_KEY = os.getenv("GEMINI_API_KEY")
OPENMODEL_KEY = os.getenv("OPENMODEL_API_KEY")

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
OPENMODEL_MODEL = os.getenv("OPENMODEL_MODEL", "deepseek-v4-flash")


# =========================
# GEMINI CLIENT
# =========================

if PROVIDER == "gemini":
    from google import genai
    from google.genai import types

    gemini_client = genai.Client(api_key=GEMINI_KEY)


# =========================
# OPENMODEL CLIENT (DeepSeek etc)
# =========================

import requests


def openmodel_generate(system_prompt: str, user_prompt: str, temperature: float):
    """
    Универсальный OpenModel API wrapper (DeepSeek / others)
    """

    url = "https://openmodel.ai/api/v1/chat/completions"

    headers = {
        "Authorization": f"Bearer {OPENMODEL_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": OPENMODEL_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": temperature,
    }

    r = requests.post(url, headers=headers, json=payload, timeout=120)
    r.raise_for_status()

    data = r.json()

    return data["choices"][0]["message"]["content"]


# =========================
# MAIN GENERATION FUNCTION
# =========================

def generate_text(system_prompt: str, user_prompt: str, temperature: float = 0.7) -> str:
    """
    Универсальный entrypoint для всего проекта.
    """

    if PROVIDER == "gemini":

        response = gemini_client.models.generate_content(
            model=GEMINI_MODEL,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=temperature,
            ),
        )

        text = response.text
        if text is None:
            raise RuntimeError("Gemini returned empty response")

        return text.strip()

    elif PROVIDER == "openmodel":

        return openmodel_generate(system_prompt, user_prompt, temperature)

    else:
        raise ValueError(f"Unknown provider: {PROVIDER}")


# =========================
# OPTIONAL HELPERS
# =========================

def generate_image_prompt(system_prompt: str, user_prompt: str) -> str:
    """
    Можно позже расширить под image-specific routing.
    Пока = same LLM.
    """
    return generate_text(system_prompt, user_prompt, temperature=0.7)


def generate_video_prompt(system_prompt: str, user_prompt: str) -> str:
    return generate_text(system_prompt, user_prompt, temperature=0.7)


def get_model_name() -> str:
    return GEMINI_MODEL if PROVIDER == "gemini" else OPENMODEL_MODEL

# =========================
# BACKWARD COMPATIBILITY LAYER
# =========================

def ask_llm(system_prompt: str, user_prompt: str, temperature: float = 0.7) -> str:
    """
    СТАРЫЙ интерфейс (для совместимости со всем проектом).

    НИЧЕГО НЕ ЛОМАЕТСЯ:
    все старые модули продолжают работать как раньше.
    """

    return generate_text(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        temperature=temperature,
    )
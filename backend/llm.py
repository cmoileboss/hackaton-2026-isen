from dotenv import load_dotenv
import base64
import mimetypes
import os
import requests
from openai import OpenAI

load_dotenv()

API_LINK = os.getenv("API_LINK")
API_TOKEN = os.getenv("API_TOKEN")
MODEL = os.getenv("MODEL")


def ask_llm(
    prompt: str,
    content: str | None = None,
    system: str = "Tu es un assistant utile.",
    image_path: str | None = None,
    max_tokens: int = 1024,
) -> str:
    """Interroge le LLM.

    prompt : l'instruction ; content : le contenu à analyser (texte d'un document...).
    Si image_path est fourni, l'image est envoyée au modèle (vision).
    """
    text = prompt if content is None else f"{prompt}\n\n{content}"
    message = text
    if image_path:
        mime = mimetypes.guess_type(image_path)[0] or "image/png"
        with open(image_path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode()
        message = [
            {"type": "text", "text": text},
            {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}},
        ]
    url = API_LINK.rstrip("/")
    if not url.endswith("/chat/completions"):
        url += "/chat/completions"
    r = requests.post(
        url,
        headers={"Authorization": f"Bearer {API_TOKEN}"},
        json={
            "model": MODEL,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": message},
            ],
            "max_tokens": max_tokens,
        },
        timeout=120,
    )
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]
    
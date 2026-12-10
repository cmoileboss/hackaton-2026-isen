from dotenv import load_dotenv
import base64
import mimetypes
import os
import requests
from openai import OpenAI

from backend.logger import logger

load_dotenv()

API_LINK = os.getenv("API_LINK")
API_TOKEN = os.getenv("API_TOKEN")
MODEL = os.getenv("MODEL")


class LLMError(Exception):
    """Erreur lors de l'appel au LLM."""
    pass


class LLMTimeoutError(LLMError):
    """Timeout lors de l'appel au LLM."""
    pass


class LLMQuotaExceededError(LLMError):
    """Quota dépassé lors de l'appel au LLM."""
    pass


def ask_llm(
    prompt: str,
    content: str | None = None,
    system: str = "Tu es un assistant utile.",
    image_path: str | None = None,
    max_tokens: int = 1024,
    history: list[dict] | None = None,
) -> str:
    """Interroge le LLM.

    prompt : l'instruction ; content : le contenu à analyser (texte d'un document...).
    Si image_path est fourni, l'image est envoyée au modèle (vision).
    history : liste de messages précédents [{"role": "user"|"assistant", "content": "..."}].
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
    
    # Construire la liste des messages avec l'historique
    messages = [{"role": "system", "content": system}]
    if history:
        messages.extend(history)
    messages.append({"role": "user", "content": message})
    
    logger.info(f"[LLM] Appel du modèle {MODEL} avec {len(messages)} messages")
    logger.debug(f"[LLM] Prompt: {prompt[:200]}...")
    
    try:
        r = requests.post(
            url,
            headers={"Authorization": f"Bearer {API_TOKEN}"},
            json={
                "model": MODEL,
                "messages": messages,
                "max_tokens": max_tokens,
            },
            timeout=120,
        )
    except requests.exceptions.Timeout:
        logger.error("[LLM] Timeout après 120 secondes")
        raise LLMTimeoutError("Le LLM a mis trop de temps à répondre (timeout après 120 secondes).")
    except requests.exceptions.RequestException as e:
        logger.error(f"[LLM] Erreur de connexion: {e}")
        raise LLMError(f"Erreur de connexion au LLM : {str(e)}")
    
    # Gérer les erreurs HTTP
    if r.status_code == 429:
        logger.error("[LLM] Quota API dépassé (429)")
        raise LLMQuotaExceededError("Quota API dépassé. Veuillez réessayer plus tard.")
    elif r.status_code == 401:
        logger.error("[LLM] Authentification invalide (401)")
        raise LLMError("Authentification API invalide. Vérifiez votre token.")
    elif r.status_code == 403:
        logger.error("[LLM] Accès refusé (403)")
        raise LLMError("Accès refusé par l'API. Vérifiez vos permissions.")
    elif r.status_code >= 500:
        logger.error(f"[LLM] Erreur serveur {r.status_code}")
        raise LLMError(f"Erreur serveur du LLM (code {r.status_code}). Réessayez plus tard.")
    
    r.raise_for_status()
    response = r.json()["choices"][0]["message"]["content"]
    logger.info(f"[LLM] Réponse reçue: {len(response)} caractères")
    return response
    
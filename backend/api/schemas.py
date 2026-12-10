"""
Fichier Python avec les schemas des routes FastAPI.
"""

from pydantic import BaseModel, Field
from typing import Literal


class Message(BaseModel):
    """Un message dans l'historique de conversation."""
    role: Literal["user", "assistant"]
    content: str


class QuestionRequest(BaseModel):
    """Requête entrante : la question posée par l'utilisateur."""

    question: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="Question de l'utilisateur en langage naturel."
    )
    history: list[Message] = Field(
        default_factory=list,
        description="Historique de la conversation (messages précédents)."
    )

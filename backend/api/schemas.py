"""
Fichier Python avec les schemas des routes FastAPI.
"""

from pydantic import BaseModel, Field


class QuestionRequest(BaseModel):
    """Requête entrante : la question posée par l'utilisateur."""

    question: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="Question de l'utilisateur en langage naturel."
    )

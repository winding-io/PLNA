"""Factories for external resources: the Gemini chat model and the ChromaDB retriever.

Actions receive these already built, so tests can replace them with fakes.
"""

from dataclasses import dataclass

from langchain_core.retrievers import BaseRetriever
from langchain_google_genai import ChatGoogleGenerativeAI

import rag


class UserFacingError(Exception):
    """An error whose message is meant to be shown verbatim in the UI."""


@dataclass(frozen=True)
class Settings:
    api_key: str
    model: str
    k: int
    temperature: float

    @property
    def has_api_key(self) -> bool:
        return bool(self.api_key)


def create_llm(settings: Settings) -> ChatGoogleGenerativeAI:
    return ChatGoogleGenerativeAI(
        model=settings.model,
        google_api_key=settings.api_key,
        temperature=settings.temperature,
    )


def create_retriever(settings: Settings) -> BaseRetriever:
    try:
        return rag.load_retriever(settings.api_key, settings.k)
    except FileNotFoundError as error:
        raise UserFacingError(
            "No se encuentra la base documental. Ejecuta «python indexer.py» antes "
            "de generar el documento técnico."
        ) from error

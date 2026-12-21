"""Creación de los recursos externos: el modelo de Gemini y el retriever de ChromaDB.

Las acciones los reciben ya creados, así que en las pruebas se sustituyen por dobles.
"""

from dataclasses import dataclass

from langchain_google_genai import ChatGoogleGenerativeAI

from rag import inicializar_rag


class ErrorUsuario(Exception):
    """Error con un mensaje pensado para mostrarse tal cual en la interfaz."""


@dataclass(frozen=True)
class Ajustes:
    api_key: str
    modelo: str
    k: int
    temperatura: float

    @property
    def sin_clave(self) -> bool:
        return not self.api_key


def crear_llm(ajustes: Ajustes) -> ChatGoogleGenerativeAI:
    return ChatGoogleGenerativeAI(
        model=ajustes.modelo,
        google_api_key=ajustes.api_key,
        temperature=ajustes.temperatura,
    )


def crear_retriever(ajustes: Ajustes):
    try:
        return inicializar_rag(
            ajustes.api_key, ajustes.modelo, ajustes.k, ajustes.temperatura
        )[0]
    except FileNotFoundError as error:
        raise ErrorUsuario(
            "No se encuentra la base documental. Ejecuta «python indexer.py» antes "
            "de generar el documento técnico."
        ) from error

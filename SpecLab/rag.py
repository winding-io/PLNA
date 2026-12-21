"""Recuperación de documentación técnica desde ChromaDB."""

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import MessagesPlaceholder
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings

from config import (
    CHROMA_DB_PATH,
    COLLECTION_NAME,
    EMBEDDING_MODEL,
    TEMPERATURE,
)
from prompts import CONVERSACION_PRODUCTO_PROMPT, CONVERSACION_TECNICA_PROMPT


def inicializar_rag(api_key, modelo, k, temperatura=TEMPERATURE):
    """Configura los recursos de un visitante, sin modificar variables de entorno."""
    if not (CHROMA_DB_PATH / "chroma.sqlite3").is_file():
        raise FileNotFoundError(
            "Falta la base de datos. Consulta la preparación en README.md."
        )
    embeddings = GoogleGenerativeAIEmbeddings(
        model=EMBEDDING_MODEL,
        google_api_key=api_key,
        task_type="RETRIEVAL_QUERY",
    )
    base_datos = Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=str(CHROMA_DB_PATH),
        create_collection_if_not_exists=False,
    )
    retriever = base_datos.as_retriever(search_kwargs={"k": k})
    llm_consulta = ChatGoogleGenerativeAI(
        model=modelo, google_api_key=api_key, temperature=0
    )
    llm_respuesta = ChatGoogleGenerativeAI(
        model=modelo, google_api_key=api_key, temperature=temperatura
    )
    return (
        retriever,
        CONVERSACION_PRODUCTO_PROMPT | llm_consulta | StrOutputParser(),
        CONVERSACION_TECNICA_PROMPT | llm_respuesta | StrOutputParser(),
    )


def recuperar_documentos(consulta: str, retriever) -> list[Document]:
    """Devuelve los documentos del corpus más cercanos a la consulta.

    Se usa solo al generar el documento técnico, no en cada turno del chat.
    La consulta se forma con el PRD y las preferencias técnicas acordadas.
    """
    if not consulta.strip():
        raise ValueError("La consulta de recuperación no puede estar vacía.")
    return retriever.invoke(consulta)


def construir_consulta(prd, preferencias: str) -> str:
    """Resume el PRD (objetivos y casos de uso) y añade las preferencias técnicas.

    Se evita el PRD completo para no superar el límite de entrada del modelo de embeddings.
    """
    partes = [
        "Objetivos: " + "; ".join(prd.objetivos),
        "Casos de uso: " + "; ".join(caso.nombre for caso in prd.casos_uso),
    ]
    if preferencias.strip():
        partes.append("Preferencias técnicas:\n" + preferencias)
    return "\n".join(partes)


def formatear_contexto(documentos: list[Document]) -> str:
    """Une los documentos recuperados indicando la fuente de cada uno."""
    if not documentos:
        return "No se ha recuperado documentación del corpus."
    return "\n\n".join(
        f"Fuente: {documento.metadata.get('source', 'desconocida')}\n{documento.page_content}"
        for documento in documentos
    )

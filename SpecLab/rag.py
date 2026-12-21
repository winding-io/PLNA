"""Retrieval of technical documentation from ChromaDB.

Retrieval is selective: it only runs when the technical document is generated,
never on regular chat turns.
"""

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.retrievers import BaseRetriever
from langchain_google_genai import GoogleGenerativeAIEmbeddings

from config import CHROMA_DB_PATH, COLLECTION_NAME, EMBEDDING_MODEL
from schemas import PRD


def load_retriever(api_key: str, k: int) -> BaseRetriever:
    """Opens the existing collection. Raises FileNotFoundError if it has not been indexed."""
    if not (CHROMA_DB_PATH / "chroma.sqlite3").is_file():
        raise FileNotFoundError(
            "Falta la base de datos. Consulta la preparación en README.md."
        )
    embeddings = GoogleGenerativeAIEmbeddings(
        model=EMBEDDING_MODEL,
        google_api_key=api_key,
        task_type="RETRIEVAL_QUERY",
    )
    vector_store = Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=str(CHROMA_DB_PATH),
        create_collection_if_not_exists=False,
    )
    return vector_store.as_retriever(search_kwargs={"k": k})


def retrieve_documents(query: str, retriever: BaseRetriever) -> list[Document]:
    """Returns the corpus documents closest to the query."""
    if not query.strip():
        raise ValueError("La consulta de recuperación no puede estar vacía.")
    return retriever.invoke(query)


def build_query(prd: PRD, preferences: str) -> str:
    """Summarises the PRD (goals and use cases) and appends the technical preferences.

    The full PRD is not used, to stay within the embedding model's input limit.
    """
    parts = [
        "Objetivos: " + "; ".join(prd.goals),
        "Casos de uso: " + "; ".join(use_case.name for use_case in prd.use_cases),
    ]
    if preferences.strip():
        parts.append("Preferencias técnicas:\n" + preferences)
    return "\n".join(parts)


def format_context(documents: list[Document]) -> str:
    """Joins the retrieved documents, labelling each with its source path."""
    if not documents:
        return "No se ha recuperado documentación del corpus."
    return "\n\n".join(
        f"Fuente: {document.metadata.get('source', 'desconocida')}\n{document.page_content}"
        for document in documents
    )

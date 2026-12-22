"""Loads every Markdown file in the corpus as a whole document and indexes it in ChromaDB.

Run it before starting the app, and again whenever the corpus changes:
    python indexer.py
"""

import shutil
import time
from pathlib import Path

from langchain_chroma import Chroma
from langchain_community.document_loaders import (
    DirectoryLoader,
    UnstructuredMarkdownLoader,
)
from langchain_core.documents import Document
from langchain_google_genai import GoogleGenerativeAIEmbeddings

from config import (
    BATCH_SIZE,
    CHROMA_DB_PATH,
    COLLECTION_NAME,
    CORPUS_PATH,
    EMBEDDING_MODEL,
    GEMINI_API_KEY,
)

MAX_RETRIES = 3
RETRY_BASE_DELAY_SECONDS = 5
STAGING_DB_PATH = CHROMA_DB_PATH.with_name(CHROMA_DB_PATH.name + "_staging")


def load_documents() -> list[Document]:
    """Loads one document per Markdown file, using its corpus-relative path as the source."""
    files = [
        path
        for path in CORPUS_PATH.rglob("*")
        if path.is_file() and path.suffix.lower() == ".md"
    ]
    if not files:
        raise ValueError(f"No hay documentos Markdown en {CORPUS_PATH}.")

    loader = DirectoryLoader(
        path=str(CORPUS_PATH),
        glob="**/*.md",
        loader_cls=UnstructuredMarkdownLoader,
        loader_kwargs={"mode": "single"},  # one whole document per file, no chunking
        show_progress=True,
        use_multithreading=True,
    )
    documents = loader.load()
    if len(documents) != len(files):
        raise ValueError(
            f"Se han encontrado {len(files)} Markdown, pero se han cargado {len(documents)}."
        )

    corpus_root = CORPUS_PATH.resolve()
    for document in documents:
        path = Path(document.metadata["source"]).resolve()
        document.metadata["source"] = path.relative_to(corpus_root).as_posix()
    return sorted(documents, key=lambda document: document.metadata["source"])


def create_embeddings() -> GoogleGenerativeAIEmbeddings:
    return GoogleGenerativeAIEmbeddings(
        model=EMBEDDING_MODEL,
        google_api_key=GEMINI_API_KEY,
        task_type="RETRIEVAL_DOCUMENT",
    )


def add_with_retries(store: Chroma, documents: list[Document], ids: list[str]) -> None:
    """Adds a batch to the store, retrying with a growing delay on API errors (e.g. quota)."""
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            store.add_documents(documents=documents, ids=ids)
            return
        except Exception as error:
            if attempt == MAX_RETRIES:
                raise
            delay = RETRY_BASE_DELAY_SECONDS * attempt
            print(
                f"  Error al generar embeddings ({error}). Nuevo intento en {delay} s..."
            )
            time.sleep(delay)


def build_vector_store(documents: list[Document], directory: Path) -> None:
    """Embeds the documents in batches and persists them in the given directory."""
    ids = [document.metadata["source"] for document in documents]
    store = Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=create_embeddings(),
        persist_directory=str(directory),
    )
    for start in range(0, len(documents), BATCH_SIZE):
        end = start + BATCH_SIZE
        add_with_retries(store, documents[start:end], ids[start:end])
        print(f"Indexados {min(end, len(documents))} de {len(documents)} documentos.")

    if len(store.get(include=[])["ids"]) != len(documents):
        raise ValueError("La base no contiene todos los documentos esperados.")


def print_records() -> None:
    """Reads back what was stored in ChromaDB to verify the indexing."""
    store = Chroma(
        collection_name=COLLECTION_NAME, persist_directory=str(CHROMA_DB_PATH)
    )
    data = store.get(include=["documents", "metadatas", "embeddings"])
    records = zip(data["ids"], data["documents"], data["metadatas"], data["embeddings"])
    for number, (record_id, text, metadata, vector) in enumerate(records, start=1):
        print(f"\n--- Documento {number}")
        print(f"Identificador: {record_id}")
        print(f"Fuente: {metadata.get('source', 'desconocida')}")
        print(f"Contenido: {text[:100].replace(chr(10), ' ')}...")
        print(f"Caracteres: {len(text)}")
        print(f"Dimensiones del embedding: {len(vector)}")
        print(
            f"Primeros 10 valores: {[round(float(value), 4) for value in vector[:10]]}"
        )


def index_corpus() -> None:
    """Indexes the corpus. The previous store is only replaced once the new one is complete."""
    if not GEMINI_API_KEY:
        raise ValueError(
            "Falta GEMINI_API_KEY en el archivo .env. No se ha modificado la base."
        )

    documents = load_documents()

    # Build into a staging directory so a failure never destroys the current store.
    shutil.rmtree(STAGING_DB_PATH, ignore_errors=True)
    try:
        build_vector_store(documents, STAGING_DB_PATH)
    except Exception:
        shutil.rmtree(STAGING_DB_PATH, ignore_errors=True)
        raise

    if CHROMA_DB_PATH.exists():
        shutil.rmtree(CHROMA_DB_PATH)
        print(f"Base de datos anterior eliminada en: {CHROMA_DB_PATH}")
    STAGING_DB_PATH.rename(CHROMA_DB_PATH)
    print(f"Base lista en {CHROMA_DB_PATH} con {len(documents)} documentos.")

    print_records()


if __name__ == "__main__":
    index_corpus()

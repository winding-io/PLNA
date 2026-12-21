"""Carga cada Markdown del corpus como un documento completo y lo indexa en ChromaDB.

Se ejecuta antes de lanzar la aplicación, y de nuevo cuando cambie el corpus:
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

REINTENTOS = 3
ESPERA_BASE_SEGUNDOS = 5


def cargar_documentos() -> list[Document]:
    """Carga cada Markdown como un documento y usa su ruta relativa al corpus como fuente."""
    archivos = [
        archivo
        for archivo in CORPUS_PATH.rglob("*")
        if archivo.is_file() and archivo.suffix.lower() == ".md"
    ]
    if not archivos:
        raise ValueError(f"No hay documentos Markdown en {CORPUS_PATH}.")

    loader = DirectoryLoader(
        path=str(CORPUS_PATH),
        glob="**/*.md",
        loader_cls=UnstructuredMarkdownLoader,
        loader_kwargs={"mode": "single"},  # Un documento completo por archivo.
        show_progress=True,
        use_multithreading=True,
    )
    documentos = loader.load()
    if len(documentos) != len(archivos):
        raise ValueError(
            f"Se han encontrado {len(archivos)} Markdown, pero se han cargado {len(documentos)}."
        )

    raiz = CORPUS_PATH.resolve()
    for documento in documentos:
        ruta = Path(documento.metadata["source"]).resolve()
        documento.metadata["source"] = ruta.relative_to(raiz).as_posix()
    return sorted(documentos, key=lambda documento: documento.metadata["source"])


def crear_embeddings() -> GoogleGenerativeAIEmbeddings:
    return GoogleGenerativeAIEmbeddings(
        model=EMBEDDING_MODEL,
        google_api_key=GEMINI_API_KEY,
        task_type="RETRIEVAL_DOCUMENT",
    )


def añadir_con_reintentos(
    db: Chroma, documentos: list[Document], ids: list[str]
) -> None:
    """Añade un lote a la base. Si falla la API (por ejemplo, por cuota), reintenta con espera."""
    for intento in range(1, REINTENTOS + 1):
        try:
            db.add_documents(documents=documentos, ids=ids)
            return
        except Exception as error:
            if intento == REINTENTOS:
                raise
            espera = ESPERA_BASE_SEGUNDOS * intento
            print(
                f"  Error al generar embeddings ({error}). Nuevo intento en {espera} s..."
            )
            time.sleep(espera)


def construir_base(documentos: list[Document], carpeta: Path) -> None:
    """Genera los embeddings y guarda los documentos en la carpeta indicada, en lotes."""
    ids = [documento.metadata["source"] for documento in documentos]
    db = Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=crear_embeddings(),
        persist_directory=str(carpeta),
    )
    for inicio in range(0, len(documentos), BATCH_SIZE):
        fin = inicio + BATCH_SIZE
        añadir_con_reintentos(db, documentos[inicio:fin], ids[inicio:fin])
        print(f"Indexados {min(fin, len(documentos))} de {len(documentos)} documentos.")

    if len(db.get(include=[])["ids"]) != len(documentos):
        raise ValueError("La base no contiene todos los documentos esperados.")


def mostrar_registros() -> None:
    """Lee lo guardado en ChromaDB para verificar la indexación."""
    db = Chroma(collection_name=COLLECTION_NAME, persist_directory=str(CHROMA_DB_PATH))
    datos = db.get(include=["documents", "metadatas", "embeddings"])
    for numero, (identificador, texto, metadatos, vector) in enumerate(
        zip(datos["ids"], datos["documents"], datos["metadatas"], datos["embeddings"]),
        start=1,
    ):
        print(f"\n--- Documento {numero}")
        print(f"Identificador: {identificador}")
        print(f"Fuente: {metadatos.get('source', 'desconocida')}")
        print(f"Contenido: {texto[:100].replace(chr(10), ' ')}...")
        print(f"Caracteres: {len(texto)}")
        print(f"Dimensiones del embedding: {len(vector)}")
        print(
            f"Primeros 10 valores: {[round(float(valor), 4) for valor in vector[:10]]}"
        )


def indexar() -> None:
    """Indexa el corpus. La base anterior solo se sustituye si la nueva se ha creado completa."""
    if not GEMINI_API_KEY:
        raise ValueError(
            "Falta GEMINI_API_KEY en el archivo .env. No se ha modificado la base."
        )

    documentos = cargar_documentos()

    # Se construye en una carpeta temporal para no perder la base anterior si algo falla.
    temporal = CHROMA_DB_PATH.with_name(CHROMA_DB_PATH.name + "_nueva")
    shutil.rmtree(temporal, ignore_errors=True)
    try:
        construir_base(documentos, temporal)
    except Exception:
        shutil.rmtree(temporal, ignore_errors=True)
        raise

    if CHROMA_DB_PATH.exists():
        shutil.rmtree(CHROMA_DB_PATH)
        print(f"Base de datos anterior eliminada en: {CHROMA_DB_PATH}")
    temporal.rename(CHROMA_DB_PATH)
    print(f"Base lista en {CHROMA_DB_PATH} con {len(documentos)} documentos.")

    mostrar_registros()


if __name__ == "__main__":
    indexar()

"""Use cases that operate on a session, independent of Streamlit.

Each action only mutates the session once everything has succeeded: if it raises,
the session is left untouched and the last valid version of every document is kept.
"""

from collections.abc import Callable
from enum import StrEnum

from langchain_core.language_models import BaseChatModel
from langchain_core.retrievers import BaseRetriever

import chains
import rag
from exporters import (
    prd_to_markdown,
    technical_document_to_markdown,
    user_stories_to_csv,
)
from session import (
    PRD_FILENAME,
    PRD_UPDATED_GREETING,
    PRODUCT_PHASE_REOPENED,
    TECHNICAL_DOCUMENT_FILENAME,
    TECHNICAL_PHASE_GREETING,
    USER_STORIES_FILENAME,
    Phase,
    Session,
)

NO_PREFERENCES_PLACEHOLDER = "No se han indicado preferencias técnicas."


class Action(StrEnum):
    """User intents the UI can trigger."""

    SEND_MESSAGE = "send_message"
    GENERATE_PRD = "generate_prd"
    GENERATE_TECHNICAL_DOCUMENT = "generate_technical_document"
    EXPORT_USER_STORIES = "export_user_stories"
    REOPEN_PRODUCT_PHASE = "reopen_product_phase"
    RESET_SESSION = "reset_session"


def send_message(session: Session, message: str, llm: BaseChatModel) -> None:
    reply = chains.generate_reply(message, session.chat_history(), session.phase, llm)
    session.add_turn(message, reply)


def generate_prd(session: Session, llm: BaseChatModel) -> None:
    prd = chains.generate_prd(session.chat_history(), llm)
    is_update = session.prd is not None
    session.prd = prd
    session.prd_version += 1
    session.prd_turn = len(session.turns)
    session.files[PRD_FILENAME] = prd_to_markdown(prd)
    # Keep an existing CSV in sync with the new PRD.
    if USER_STORIES_FILENAME in session.files:
        session.files[USER_STORIES_FILENAME] = user_stories_to_csv(prd)
    # With a PRD in place, the conversation moves on to technical preferences.
    if session.phase == Phase.PRODUCT:
        session.phase = Phase.TECHNICAL
        session.add_turn(
            None, PRD_UPDATED_GREETING if is_update else TECHNICAL_PHASE_GREETING
        )


def generate_technical_document(
    session: Session,
    llm: BaseChatModel,
    retriever: BaseRetriever,
    on_progress: Callable[[str], None] = lambda step: None,
) -> None:
    """Retrieves corpus documents and generates the technical document.

    `on_progress` receives a short description of each step, so the UI can show it.
    """
    preferences = session.technical_preferences()
    on_progress("Buscando documentación relevante en el corpus…")
    documents = rag.retrieve_documents(
        rag.build_query(session.prd, preferences), retriever
    )
    sources = ", ".join(d.metadata.get("source", "desconocida") for d in documents)
    on_progress(f"Documentos recuperados:\n\n{sources or 'ninguno'}.")
    on_progress(
        "Redactando el documento técnico con el PRD, las preferencias y las fuentes…"
    )
    document = chains.generate_technical_document(
        session.files[PRD_FILENAME],
        preferences or NO_PREFERENCES_PLACEHOLDER,
        rag.format_context(documents),
        llm,
    )
    session.technical_document = document
    session.technical_document_turn = len(session.turns)
    session.technical_document_prd_version = session.prd_version
    session.files[TECHNICAL_DOCUMENT_FILENAME] = technical_document_to_markdown(
        document
    )
    session.sources = documents


def reopen_product_phase(session: Session) -> None:
    """Goes back to the product phase so the user can correct the PRD."""
    session.phase = Phase.PRODUCT
    session.add_turn(None, PRODUCT_PHASE_REOPENED)


def export_user_stories(session: Session) -> None:
    # Deterministic conversion of the validated PRD: no model calls.
    session.files[USER_STORIES_FILENAME] = user_stories_to_csv(session.prd)

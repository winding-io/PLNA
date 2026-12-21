"""Use cases that operate on a session, independent of Streamlit.

Each action only mutates the session once everything has succeeded: if it raises,
the session is left untouched and the last valid version of every document is kept.
"""

from enum import StrEnum

from langchain_core.language_models import BaseChatModel
from langchain_core.retrievers import BaseRetriever

import chains
import rag
from exporters import prd_to_markdown, technical_document_to_markdown, user_stories_to_csv
from session import (
    PRD_FILENAME,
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
    RESET_SESSION = "reset_session"


def send_message(session: Session, message: str, llm: BaseChatModel) -> None:
    reply = chains.generate_reply(message, session.chat_history(), session.phase, llm)
    session.add_turn(message, reply)


def generate_prd(session: Session, llm: BaseChatModel) -> None:
    prd = chains.generate_prd(session.chat_history(), llm)
    session.prd = prd
    session.files[PRD_FILENAME] = prd_to_markdown(prd)
    # Keep an existing CSV in sync with the new PRD.
    if USER_STORIES_FILENAME in session.files:
        session.files[USER_STORIES_FILENAME] = user_stories_to_csv(prd)
    # After the first PRD, the conversation moves on to technical preferences.
    if session.phase == Phase.PRODUCT:
        session.phase = Phase.TECHNICAL
        session.add_turn(None, TECHNICAL_PHASE_GREETING)


def generate_technical_document(
    session: Session, llm: BaseChatModel, retriever: BaseRetriever
) -> None:
    preferences = session.technical_preferences()
    documents = rag.retrieve_documents(rag.build_query(session.prd, preferences), retriever)
    document = chains.generate_technical_document(
        session.files[PRD_FILENAME],
        preferences or NO_PREFERENCES_PLACEHOLDER,
        rag.format_context(documents),
        llm,
    )
    session.technical_document = document
    session.files[TECHNICAL_DOCUMENT_FILENAME] = technical_document_to_markdown(document)
    session.sources = documents


def export_user_stories(session: Session) -> None:
    # Deterministic conversion of the validated PRD: no model calls.
    session.files[USER_STORIES_FILENAME] = user_stories_to_csv(session.prd)

"""SpecLab entry point: renders the UI and runs at most one action per script run.

    streamlit run app.py
"""

import logging

import streamlit as st

import actions
from actions import Action
from providers import Settings, UserFacingError, create_llm, create_retriever
from session import Session
from ui.chat import render_chat
from ui.panels import render_documents, render_downloads, render_sources
from ui.sidebar import render_sidebar

logger = logging.getLogger("speclab")

# Spinner text and error prefix shown for each action.
ACTION_MESSAGES = {
    Action.SEND_MESSAGE: ("Pensando…", "No se ha podido completar la respuesta"),
    Action.GENERATE_PRD: (
        "Generando el PRD…",
        "No se ha podido generar el PRD. Se conserva el último PRD válido",
    ),
    Action.GENERATE_TECHNICAL_DOCUMENT: (
        "Recuperando documentación y generando el documento técnico…",
        "No se ha podido generar el documento técnico. Se conserva la última versión válida",
    ),
    Action.EXPORT_USER_STORIES: ("Generando el CSV…", "No se ha podido generar el CSV"),
}


def get_session() -> Session:
    if "session" not in st.session_state:
        st.session_state.session = Session()
    return st.session_state.session


def run_action(
    action: Action, session: Session, settings: Settings, message: str | None
) -> None:
    """Builds the dependencies an action needs and calls it."""
    match action:
        case Action.SEND_MESSAGE:
            actions.send_message(session, message, create_llm(settings))
        case Action.GENERATE_PRD:
            actions.generate_prd(session, create_llm(settings))
        case Action.GENERATE_TECHNICAL_DOCUMENT:
            actions.generate_technical_document(
                session, create_llm(settings), create_retriever(settings)
            )
        case Action.EXPORT_USER_STORIES:
            actions.export_user_stories(session)


def dispatch(action, session, settings, message, container) -> None:
    """Runs the action behind a spinner, records any error on the session and reruns."""
    spinner_text, error_prefix = ACTION_MESSAGES[action]
    try:
        with container, st.spinner(spinner_text):
            run_action(action, session, settings, message)
    except UserFacingError as error:
        session.error = str(error)
    except Exception as error:
        # Full details go to the terminal only: provider messages may contain sensitive data.
        logger.exception("%s", error_prefix)
        session.error = (
            f"{error_prefix}. Tipo de error: {type(error).__name__}. "
            "El detalle está en el terminal donde se ejecuta Streamlit."
        )
    st.rerun()


st.set_page_config(page_title="101_SpecLab", page_icon="🧭", layout="wide")
st.title("101_SpecLab")
st.caption("Asistente para definir productos de software")

session = get_session()
settings, action = render_sidebar(session)

if action == Action.RESET_SESSION:
    st.session_state.session = Session()
    st.rerun()

main_column, side_column = st.columns([3, 1.6])
with main_column:
    chat_container, message = render_chat(session, settings.has_api_key)
    render_documents(session)
with side_column:
    render_downloads(session)
    st.divider()
    render_sources(session)

if message:
    with chat_container, st.chat_message("user"):
        st.text(message)
    action = Action.SEND_MESSAGE
if action:
    dispatch(action, session, settings, message, chat_container)

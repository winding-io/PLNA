"""SpecLab entry point: renders the UI and runs at most one action per script run.

streamlit run app.py
"""

import logging
from collections.abc import Callable

import streamlit as st
from streamlit.delta_generator import DeltaGenerator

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
# Long actions run in a modal dialog (title below) that dims the rest of the UI.
MODAL_ACTIONS = {Action.GENERATE_TECHNICAL_DOCUMENT: "Generando el documento técnico"}


def get_session() -> Session:
    if "session" not in st.session_state:
        st.session_state.session = Session()
    return st.session_state.session


def run_action(
    action: Action,
    session: Session,
    settings: Settings,
    message: str | None,
    on_progress: Callable[[str], None],
) -> None:
    """Builds the dependencies an action needs and calls it."""
    match action:
        case Action.SEND_MESSAGE:
            actions.send_message(session, message, create_llm(settings))
        case Action.GENERATE_PRD:
            actions.generate_prd(session, create_llm(settings))
        case Action.GENERATE_TECHNICAL_DOCUMENT:
            actions.generate_technical_document(
                session, create_llm(settings), create_retriever(settings), on_progress
            )
        case Action.EXPORT_USER_STORIES:
            actions.export_user_stories(session)


def run_in_modal(
    title: str, label: str, work: Callable[[Callable[[str], None]], None]
) -> None:
    """Runs `work` inside a non-dismissible dialog, so Streamlit dims the rest of the page.

    `work` receives a callback to report each step in the dialog's status box.
    Dialogs swallow exceptions (they run as fragments), so any error is captured
    inside and re-raised here for the caller to handle.
    """
    errors: list[Exception] = []

    @st.dialog(title, dismissible=False, width="medium")
    def modal() -> None:
        with st.status(label, expanded=True) as status:
            try:
                work(status.write)
            except Exception as error:
                errors.append(error)
                status.update(state="error")

    modal()
    if errors:
        raise errors[0]


def dispatch(
    action: Action,
    session: Session,
    settings: Settings,
    message: str | None,
    chat_container: DeltaGenerator,
) -> None:
    """Runs the action with a progress indicator, records any error on the session and reruns."""
    label, error_prefix = ACTION_MESSAGES[action]
    try:
        if action in MODAL_ACTIONS:
            run_in_modal(
                MODAL_ACTIONS[action],
                label,
                lambda on_progress: run_action(
                    action, session, settings, message, on_progress
                ),
            )
        else:
            with chat_container, st.spinner(label):
                run_action(action, session, settings, message, lambda step: None)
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

# Instant actions: no model call, so no progress indicator.
if action == Action.RESET_SESSION:
    st.session_state.session = Session()
    st.rerun()
if action == Action.REOPEN_PRODUCT_PHASE:
    actions.reopen_product_phase(session)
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

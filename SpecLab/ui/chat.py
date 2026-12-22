"""Chat: turn history, message input, errors and phase notices."""

import streamlit as st
from streamlit.delta_generator import DeltaGenerator

from session import PHASES, Session


def render_chat(
    session: Session, has_api_key: bool
) -> tuple[DeltaGenerator, str | None]:
    """Renders the chat. Returns its container (used for the spinner) and the new message."""
    st.subheader("Conversación")
    container = st.container(height=560)
    with container:
        for turn in session.turns:
            if turn.user_message:
                with st.chat_message("user"):
                    st.text(turn.user_message)
            with st.chat_message("assistant"):
                st.markdown(turn.assistant_message)

    # Never locked by phase: the user can always add or correct information.
    message = st.chat_input("Escribe tu mensaje…", disabled=not has_api_key)
    if session.error:
        st.error(session.error)
        session.error = None  # show it only once
    if not has_api_key:
        st.info("Introduce tu API key de Google para comenzar.")
    elif session.is_phase_complete():
        st.info(PHASES[session.phase].completion_notice)
    return container, message

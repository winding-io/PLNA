"""Sidebar: session settings and generation buttons."""

import streamlit as st

from actions import Action
from config import GEMINI_API_KEY, MODELS, SEARCH_K, TEMPERATURE
from providers import Settings
from session import Phase, Session


def render_sidebar(session: Session) -> tuple[Settings, Action | None]:
    """Returns the current settings and the action whose button was clicked, if any."""
    with st.sidebar:
        st.header("Configuración")

        # Defaults to GEMINI_API_KEY from .env (git-ignored); never hard-code credentials.
        api_key = st.text_input(
            "API key de Google",
            type="password",
            key="api_key",
            value=GEMINI_API_KEY,
        )
        st.caption("Se utiliza durante tu sesión para las llamadas a Google.")
        model = st.selectbox(
            "Modelo de reformulación",
            MODELS,
            accept_new_options=True,
            help="Selecciona un modelo o escribe otro identificador de Gemini.",
        )
        k = st.number_input(
            "Número de documentos (K)",
            min_value=1,
            value=SEARCH_K,
            step=1,
            help="Documentos del corpus que se recuperan al generar el documento técnico.",
        )
        temperature = st.number_input(
            "Temperatura",
            min_value=0.0,
            max_value=2.0,
            value=TEMPERATURE,
            step=0.1,
            format="%.1f",
            help="Se aplica al modelo de respuesta en las siguientes preguntas.",
        )
        settings = Settings(api_key.strip(), model, int(k), float(temperature))

        clicked = {
            Action.GENERATE_PRD: st.button(
                "Generar PRD",
                use_container_width=True,
                disabled=not settings.has_api_key
                or not (session.phase == Phase.PRODUCT and session.is_phase_complete()),
                help="Disponible cuando el asistente da por cerrada la definición del producto.",
            ),
            Action.GENERATE_TECHNICAL_DOCUMENT: st.button(
                "Generar Documento técnico",
                use_container_width=True,
                disabled=not settings.has_api_key or session.prd is None,
                help="Disponible cuando se ha generado el PRD.",
            ),
            Action.EXPORT_USER_STORIES: st.button(
                "Generar CSV de historias",
                use_container_width=True,
                disabled=session.prd is None,
                help="Disponible cuando se ha generado el PRD. No llama al modelo.",
            ),
            Action.RESET_SESSION: st.button("Vaciar sesión", use_container_width=True),
        }

    action = next((action for action, was_clicked in clicked.items() if was_clicked), None)
    return settings, action

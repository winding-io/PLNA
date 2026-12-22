"""Sidebar: session settings and generation buttons."""

import streamlit as st

from actions import Action
from config import GEMINI_API_KEY, MODELS, SEARCH_K, TEMPERATURE
from providers import Settings
from session import Session


def render_sidebar(session: Session) -> tuple[Settings, Action | None]:
    """Returns the current settings and the action whose button was clicked, if any."""
    with st.sidebar:
        st.header("Configuración")

        # Defaults to GEMINI_API_KEY from .env (git-ignored)
        api_key = st.text_input(
            "API key de Google",
            type="password",
            key="api_key",
            value=GEMINI_API_KEY,
        )
        st.caption("Se utiliza durante tu sesión para las llamadas a Google.")
        model = st.selectbox(
            "Modelo",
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
            help="Se aplica a la conversación y a la generación de documentos.",
        )
        settings = Settings(api_key.strip(), model, int(k), float(temperature))

        st.divider()
        st.subheader("Acciones")

        # Primary (green) buttons: Streamlit greys them out while disabled, so they
        # stand out exactly when they become available.
        def action_button(label: str, icon: str, disabled: bool, help: str) -> bool:
            return st.button(
                label,
                icon=icon,
                type="primary",
                use_container_width=True,
                disabled=disabled,
                help=help,
            )

        no_key = not settings.has_api_key
        clicked = {
            Action.GENERATE_PRD: action_button(
                "Actualizar PRD" if session.prd else "Generar PRD",
                ":material/article:",
                disabled=no_key or not session.can_generate_prd(),
                help="Disponible cuando el asistente da por cerrada la definición del producto.",
            ),
            Action.GENERATE_TECHNICAL_DOCUMENT: action_button(
                "Generar Documento técnico",
                ":material/engineering:",
                disabled=no_key or not session.can_generate_technical_document(),
                help="Disponible en la fase técnica, cuando se ha generado el PRD.",
            ),
            Action.EXPORT_USER_STORIES: action_button(
                "Generar CSV de historias",
                ":material/table_view:",
                disabled=not session.can_export_user_stories(),
                help="Disponible cuando se ha generado el PRD. No llama al modelo.",
            ),
        }
        clicked[Action.REOPEN_PRODUCT_PHASE] = st.button(
            "Corregir el producto",
            icon=":material/edit_note:",
            use_container_width=True,
            disabled=not session.can_reopen_product_phase(),
            help="Vuelve a la definición del producto para cambiar el PRD.",
        )
        st.divider()
        clicked[Action.RESET_SESSION] = st.button(
            "Vaciar sesión",
            icon=":material/restart_alt:",
            type="tertiary",
            use_container_width=True,
            help="Borra la conversación y los documentos de esta sesión.",
        )

    action = next(
        (action for action, was_clicked in clicked.items() if was_clicked), None
    )
    return settings, action

"""Barra lateral: ajustes de la sesión y botones de generación."""

import streamlit as st

from config import MODELOS, SEARCH_K, TEMPERATURE
from providers import Ajustes
from session import Sesion


def barra_lateral(sesion: Sesion) -> tuple[Ajustes, str | None]:
    """Devuelve los ajustes y la acción pulsada: «prd», «tecnico», «csv», «vaciar» o None."""
    with st.sidebar:
        st.header("Configuración")

        # IMPORTANTE! token puesto de manera forzada
        api_key = st.text_input(
            "API key de Google",
            type="password",
            key="api_key",
            value="",
        )
        st.caption("Se utiliza durante tu sesión para las llamadas a Google.")
        modelo = st.selectbox(
            "Modelo de reformulación",
            MODELOS,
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
        temperatura = st.number_input(
            "Temperatura",
            min_value=0.0,
            max_value=2.0,
            value=TEMPERATURE,
            step=0.1,
            format="%.1f",
            help="Se aplica al modelo de respuesta en las siguientes preguntas.",
        )
        ajustes = Ajustes(api_key.strip(), modelo, int(k), float(temperatura))

        botones = {
            "prd": st.button(
                "Generar PRD",
                use_container_width=True,
                disabled=ajustes.sin_clave
                or not (sesion.fase == "producto" and sesion.fase_cerrada()),
                help="Disponible cuando el asistente da por cerrada la definición del producto.",
            ),
            "tecnico": st.button(
                "Generar Documento técnico",
                use_container_width=True,
                disabled=ajustes.sin_clave or sesion.prd is None,
                help="Disponible cuando se ha generado el PRD.",
            ),
            "csv": st.button(
                "Generar CSV de historias",
                use_container_width=True,
                disabled=sesion.prd is None,
                help="Disponible cuando se ha generado el PRD. No llama al modelo.",
            ),
            "vaciar": st.button("Vaciar sesión", use_container_width=True),
        }

    pulsado = next((accion for accion, valor in botones.items() if valor), None)
    return ajustes, pulsado

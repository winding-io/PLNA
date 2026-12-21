"""Conversación: historial de turnos, entrada de texto, errores y avisos de fase."""

import streamlit as st

from session import FASES, Sesion


def conversacion(sesion: Sesion, sin_clave: bool):
    """Pinta el chat y devuelve su contenedor (para el spinner) y la pregunta escrita."""
    st.subheader("Conversación")
    contenedor = st.container(height=560)
    with contenedor:
        for turno in sesion.turnos:
            if turno.pregunta:
                with st.chat_message("user"):
                    st.text(turno.pregunta)
            with st.chat_message("assistant"):
                st.markdown(turno.respuesta)

    pregunta = st.chat_input(
        "Escribe tu pregunta…", disabled=sin_clave or sesion.fase_cerrada()
    )
    if sesion.error:
        st.error(sesion.error)
        sesion.error = None  # se muestra una sola vez
    if sin_clave:
        st.info("Introduce tu API key de Google para comenzar.")
    elif sesion.fase_cerrada():
        st.info(FASES[sesion.fase]["aviso"])
    return contenedor, pregunta

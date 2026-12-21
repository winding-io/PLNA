"""Punto de entrada de SpecLab: pinta la interfaz y ejecuta como mucho una acción por recarga.

    streamlit run app.py
"""

import logging

import streamlit as st

import actions
from providers import Ajustes, ErrorUsuario, crear_llm, crear_retriever
from session import Sesion
from ui.chat import conversacion
from ui.panels import archivos_generados, documentos_actuales, fuentes_recuperadas
from ui.sidebar import barra_lateral

logger = logging.getLogger("speclab")

ESPERAS_Y_ERRORES = {
    "pregunta": ("Pensando…", "No se ha podido completar la respuesta"),
    "prd": (
        "Generando el PRD…",
        "No se ha podido generar el PRD. Se conserva el último PRD válido",
    ),
    "tecnico": (
        "Recuperando documentación y generando el documento técnico…",
        "No se ha podido generar el documento técnico. Se conserva la última versión válida",
    ),
    "csv": ("Generando el CSV…", "No se ha podido generar el CSV"),
}


def obtener_sesion() -> Sesion:
    if "sesion" not in st.session_state:
        st.session_state.sesion = Sesion()
    return st.session_state.sesion


def ejecutar_accion(
    accion: str, sesion: Sesion, ajustes: Ajustes, pregunta: str | None
) -> None:
    """Traduce la acción de la interfaz a una llamada de actions.py."""
    if accion == "pregunta":
        actions.responder(sesion, pregunta, crear_llm(ajustes))
    elif accion == "prd":
        actions.crear_prd(sesion, crear_llm(ajustes))
    elif accion == "tecnico":
        actions.crear_documento_tecnico(
            sesion, crear_llm(ajustes), crear_retriever(ajustes)
        )
    elif accion == "csv":
        actions.crear_csv(sesion)


def despachar(accion, sesion, ajustes, pregunta, contenedor) -> None:
    """Ejecuta la acción con spinner, guarda el error si falla y recarga la página."""
    espera, mensaje_error = ESPERAS_Y_ERRORES[accion]
    try:
        with contenedor, st.spinner(espera):
            ejecutar_accion(accion, sesion, ajustes, pregunta)
    except ErrorUsuario as error:
        sesion.error = str(error)
    except Exception as error:
        # El detalle va al terminal: el mensaje del proveedor puede tener datos sensibles.
        logger.exception("%s", mensaje_error)
        sesion.error = (
            f"{mensaje_error}. Tipo de error: {type(error).__name__}. "
            "El detalle está en el terminal donde se ejecuta Streamlit."
        )
    st.rerun()


st.set_page_config(page_title="101_SpecLab", page_icon="🧭", layout="wide")
st.title("101_SpecLab")
st.caption("Asistente para definir productos de software")

sesion = obtener_sesion()
ajustes, accion = barra_lateral(sesion)

if accion == "vaciar":
    st.session_state.sesion = Sesion()
    st.rerun()

central, derecha = st.columns([3, 1.6])
with central:
    contenedor, pregunta = conversacion(sesion, ajustes.sin_clave)
    documentos_actuales(sesion)
with derecha:
    archivos_generados(sesion)
    st.divider()
    fuentes_recuperadas(sesion)

if pregunta:
    with contenedor, st.chat_message("user"):
        st.text(pregunta)
    accion = "pregunta"
if accion:
    despachar(accion, sesion, ajustes, pregunta, contenedor)

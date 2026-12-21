"""Acciones del asistente sobre una sesión, sin dependencias de Streamlit.

Cada acción modifica la sesión solo si termina bien: si lanza una excepción, la
sesión queda intacta y se conserva la última versión válida de cada documento.
"""

import chains
import rag
from exporters import documento_tecnico_a_markdown, historias_a_csv, prd_a_markdown
from session import (
    HISTORIAS_CSV,
    MENSAJE_FASE_TECNICA,
    PRD_MD,
    TECNICO_MD,
    Sesion,
)


def responder(sesion: Sesion, pregunta: str, llm) -> None:
    respuesta = chains.responder_conversacion(
        pregunta, sesion.historial(), sesion.fase, llm
    )
    sesion.añadir_turno(pregunta, respuesta)


def crear_prd(sesion: Sesion, llm) -> None:
    prd = chains.generar_prd(sesion.historial(), llm)
    sesion.prd = prd
    sesion.archivos[PRD_MD] = prd_a_markdown(prd)
    # Si ya había un CSV, se actualiza para que no quede desfasado respecto al PRD.
    if HISTORIAS_CSV in sesion.archivos:
        sesion.archivos[HISTORIAS_CSV] = historias_a_csv(prd)
    # Tras el primer PRD, la conversación pasa a recoger preferencias técnicas.
    if sesion.fase == "producto":
        sesion.fase = "tecnica"
        sesion.añadir_turno(None, MENSAJE_FASE_TECNICA)


def crear_documento_tecnico(sesion: Sesion, llm, retriever) -> None:
    preferencias = sesion.preferencias()
    documentos = rag.recuperar_documentos(
        rag.construir_consulta(sesion.prd, preferencias), retriever
    )
    documento = chains.generar_documento_tecnico(
        sesion.archivos[PRD_MD],
        preferencias or "No se han indicado preferencias técnicas.",
        rag.formatear_contexto(documentos),
        llm,
    )
    sesion.documento_tecnico = documento
    sesion.archivos[TECNICO_MD] = documento_tecnico_a_markdown(documento)
    sesion.fuentes = documentos


def crear_csv(sesion: Sesion) -> None:
    # Conversión determinista desde el PRD validado: sin llamadas al modelo.
    sesion.archivos[HISTORIAS_CSV] = historias_a_csv(sesion.prd)

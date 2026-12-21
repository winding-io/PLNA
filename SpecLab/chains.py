from langchain_core.messages import BaseMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from schemas import PRD, DocumentoTecnico
from exporters import documento_tecnico_a_markdown, historias_a_csv, prd_a_markdown
from prompts import (
    CONVERSACION_PRODUCTO_PROMPT,
    CONVERSACION_TECNICA_PROMPT,
    DOCUMENTO_TECNICO_PROMPT,
    PRD_PROMPT,
)


def responder_conversacion(
    mensaje: str, historial: list[BaseMessage], fase: str, llm: ChatGoogleGenerativeAI
) -> str:
    """Ejecuta la cadena de conversación adecuada para la fase controlada por Python."""
    prompt = (
        CONVERSACION_PRODUCTO_PROMPT
        if fase == "producto"
        else CONVERSACION_TECNICA_PROMPT
    )
    cadena = prompt | llm
    respuesta = cadena.invoke({"historial": historial, "mensaje": mensaje})
    return respuesta.text


def generar_prd(historial: list[BaseMessage], llm: ChatGoogleGenerativeAI) -> PRD:
    """Genera el PRD a partir de la conversación, ajustado al esquema PRD de Pydantic."""
    cadena = PRD_PROMPT | llm.with_structured_output(PRD)
    prd = cadena.invoke({"historial": historial})
    if prd is None:
        raise ValueError("La respuesta del modelo no cumple el esquema PRD.")
    return prd


def generar_documento_tecnico(
    prd_markdown: str, preferencias: str, contexto: str, llm: ChatGoogleGenerativeAI
) -> DocumentoTecnico:
    """Genera el documento técnico a partir del PRD, las preferencias y el contexto del corpus."""
    cadena = DOCUMENTO_TECNICO_PROMPT | llm.with_structured_output(DocumentoTecnico)
    documento = cadena.invoke(
        {"prd": prd_markdown, "preferencias": preferencias, "contexto": contexto}
    )
    if documento is None:
        raise ValueError(
            "La respuesta del modelo no cumple el esquema DocumentoTecnico."
        )
    return documento

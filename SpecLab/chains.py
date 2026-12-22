"""LangChain chains: chat replies and structured document generation."""

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage

from prompts import (
    PRD_PROMPT,
    PRODUCT_CHAT_PROMPT,
    TECHNICAL_CHAT_PROMPT,
    TECHNICAL_DOCUMENT_PROMPT,
)
from schemas import PRD, TechnicalDocument
from session import Phase


def generate_reply(
    message: str, history: list[BaseMessage], phase: Phase, llm: BaseChatModel
) -> str:
    """Runs the chat chain that matches the current phase (chosen by Python, not by the model)."""
    prompt = PRODUCT_CHAT_PROMPT if phase == Phase.PRODUCT else TECHNICAL_CHAT_PROMPT
    response = (prompt | llm).invoke({"history": history, "message": message})
    return response.text


def generate_prd(history: list[BaseMessage], llm: BaseChatModel) -> PRD:
    """Generates the PRD from the conversation, constrained to the PRD schema."""
    chain = PRD_PROMPT | llm.with_structured_output(PRD)
    prd = chain.invoke({"history": history})
    if prd is None:
        raise ValueError("La respuesta del modelo no cumple el esquema PRD.")
    return prd


def generate_technical_document(
    prd_markdown: str, preferences: str, context: str, llm: BaseChatModel
) -> TechnicalDocument:
    """Generates the technical document from the PRD, the user's preferences and the corpus."""
    chain = TECHNICAL_DOCUMENT_PROMPT | llm.with_structured_output(TechnicalDocument)
    document = chain.invoke(
        {"prd": prd_markdown, "preferences": preferences, "context": context}
    )
    if document is None:
        raise ValueError(
            "La respuesta del modelo no cumple el esquema del documento técnico."
        )
    return document

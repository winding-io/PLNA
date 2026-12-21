"""Shared test data and fakes. No test calls Google or ChromaDB.

Sample content stays in Spanish because it is compared against Ejemplo_conversacion/.
"""

import pytest
from langchain_core.documents import Document

import chains
from schemas import PRD, TechnicalDocument


def make_prd() -> PRD:
    return PRD(
        introduction="Plataforma para estudiantes.",
        goals=["Facilitar el acceso a la plataforma."],
        use_cases=[
            PRD.UseCase(
                id="CU-01",
                name="Registro e inicio de sesión",
                actor="Estudiante",
                description="El estudiante crea su cuenta o accede a ella.",
            )
        ],
        user_stories=[
            PRD.UserStory(
                id="HU-01",
                title="Registro e inicio de sesión",
                use_case_id="CU-01",
                statement=(
                    "Como estudiante, quiero registrarme e iniciar sesión con mi correo "
                    "o con Google Sign-In, para acceder rápidamente a mi cuenta."
                ),
                acceptance_criteria=[
                    "El formulario permite el registro con nombre, correo válido y contraseña segura.",
                    "Existe un botón funcional de 'Iniciar sesión con Google'.",
                    "Al autenticarse correctamente, el usuario es redirigido a la vista principal de la plataforma.",
                ],
            )
        ],
    )


def make_technical_document() -> TechnicalDocument:
    return TechnicalDocument(
        context_and_constraints="Aplicación web.",
        technologies=[
            TechnicalDocument.Technology(
                name="React",
                role="Interfaz",
                rationale="Preferencia del usuario.",
                status="confirmada",
            )
        ],
        architecture="Frontend y API separados.",
        development_guidelines=["Componentes pequeños."],
        sources=[
            TechnicalDocument.Source(path="03_frontend/react.md", usage="Elección del frontend.")
        ],
        open_decisions=[],
    )


CORPUS_DOCUMENT = Document(
    page_content="React es una biblioteca de interfaces.",
    metadata={"source": "03_frontend/react.md"},
)


class FakeRetriever:
    """Mimics the ChromaDB retriever and records the queries it receives."""

    def __init__(self, documents=None):
        self.documents = documents if documents is not None else [CORPUS_DOCUMENT]
        self.queries = []

    def invoke(self, query):
        self.queries.append(query)
        return self.documents


@pytest.fixture
def fake_chains(monkeypatch):
    """Replaces the chains in chains.py with canned responses and records every call.

    The chat replies with the phase's closing marker when the message contains "listo",
    and raises when it contains "falla".
    """
    calls = []

    def generate_reply(message, history, phase, llm):
        calls.append(("reply", phase))
        if "falla" in message:
            raise RuntimeError("simulated provider failure")
        if "listo" in message:
            button = "«Generar PRD»" if phase == "product" else "«Generar documento técnico»"
            return f"Ya está todo. Puedes pulsar {button}."
        return f"Respuesta en fase {phase}."

    def generate_prd(history, llm):
        calls.append(("prd", len(history)))
        return make_prd()

    def generate_technical_document(prd_markdown, preferences, context, llm):
        calls.append(("technical_document", preferences, context))
        return make_technical_document()

    monkeypatch.setattr(chains, "generate_reply", generate_reply)
    monkeypatch.setattr(chains, "generate_prd", generate_prd)
    monkeypatch.setattr(chains, "generate_technical_document", generate_technical_document)
    return calls

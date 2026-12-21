"""Session state for SpecLab, independent of Streamlit.

A session goes through two phases: PRODUCT (define the idea → PRD) and TECHNICAL
(collect preferences → technical document). A phase is complete when the assistant's
last reply contains the phase's closing marker, telling the user to press its button.
"""

from dataclasses import dataclass, field
from enum import StrEnum

from langchain_core.documents import Document
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage

from schemas import PRD, TechnicalDocument


class Phase(StrEnum):
    PRODUCT = "product"
    TECHNICAL = "technical"


@dataclass(frozen=True)
class PhaseConfig:
    closing_marker: str  # compared against the lower-cased assistant reply
    completion_notice: str  # shown in the UI once the phase is complete


PHASES = {
    Phase.PRODUCT: PhaseConfig(
        closing_marker="«generar prd»",
        completion_notice="La definición del producto está lista. Pulsa «Generar PRD».",
    ),
    Phase.TECHNICAL: PhaseConfig(
        closing_marker="«generar documento técnico»",
        completion_notice=(
            "Las preferencias técnicas están recogidas. Pulsa «Generar Documento técnico»."
        ),
    ),
}

TECHNICAL_PHASE_GREETING = (
    "He generado el PRD. Ahora podemos concretar las preferencias técnicas."
)

PRD_FILENAME = "PRD.md"
TECHNICAL_DOCUMENT_FILENAME = "docu_tech.md"
USER_STORIES_FILENAME = "historias_usuario.csv"
MIME_TYPES = {
    PRD_FILENAME: "text/markdown",
    TECHNICAL_DOCUMENT_FILENAME: "text/markdown",
    USER_STORIES_FILENAME: "text/csv",
}


@dataclass
class Turn:
    user_message: str | None  # None for messages the assistant sends on its own
    assistant_message: str
    phase: Phase


@dataclass
class Session:
    phase: Phase = Phase.PRODUCT
    turns: list[Turn] = field(default_factory=list)
    prd: PRD | None = None
    technical_document: TechnicalDocument | None = None
    sources: list[Document] = field(default_factory=list)  # used by the last technical document
    files: dict[str, str] = field(default_factory=dict)  # filename -> exported content
    error: str | None = None  # shown once by the UI after a failed action

    def is_phase_complete(self) -> bool:
        if not self.turns:
            return False
        marker = PHASES[self.phase].closing_marker
        return marker in self.turns[-1].assistant_message.lower()

    def add_turn(self, user_message: str | None, assistant_message: str) -> None:
        self.turns.append(Turn(user_message, assistant_message, self.phase))

    def chat_history(self) -> list[BaseMessage]:
        messages: list[BaseMessage] = []
        for turn in self.turns:
            if turn.user_message:
                messages.append(HumanMessage(content=turn.user_message))
            messages.append(AIMessage(content=turn.assistant_message))
        return messages

    def technical_preferences(self) -> str:
        """Pairs each technical-phase user answer with the assistant question before it."""
        pairs = [
            f"Pregunta: {self.turns[i - 1].assistant_message if i > 0 else ''}\n"
            f"Respuesta: {turn.user_message}"
            for i, turn in enumerate(self.turns)
            if turn.phase == Phase.TECHNICAL and turn.user_message
        ]
        return "\n\n".join(pairs)

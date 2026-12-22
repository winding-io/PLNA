"""Session state for SpecLab, independent of Streamlit.

A session goes through two phases: PRODUCT (define the idea → PRD) and TECHNICAL
(collect preferences → technical document). A phase is complete when the assistant's
last reply contains the phase's closing marker, telling the user to press its button.

The chat is never locked, so the user can always correct something. A document is
outdated when messages that affect it arrive after it was generated: product messages
affect the PRD; any message, or a newer PRD, affects the technical document.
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
PRD_UPDATED_GREETING = "He actualizado el PRD. Seguimos con las preferencias técnicas."
PRODUCT_PHASE_REOPENED = (
    "De acuerdo, volvemos a la definición del producto. ¿Qué quieres cambiar?"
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
    sources: list[Document] = field(
        default_factory=list
    )  # used by the last technical document
    files: dict[str, str] = field(default_factory=dict)  # filename -> exported content
    error: str | None = None  # shown once by the UI after a failed action
    # Number of turns when each document was generated (None: not generated yet).
    prd_turn: int | None = None
    technical_document_turn: int | None = None
    # PRD version the technical document was generated from.
    prd_version: int = 0
    technical_document_prd_version: int = 0

    def is_phase_complete(self) -> bool:
        if not self.turns:
            return False
        marker = PHASES[self.phase].closing_marker
        return marker in self.turns[-1].assistant_message.lower()

    # --- What the user can do (the UI adds the API-key check) ---

    def can_generate_prd(self) -> bool:
        """In the product phase, once the assistant closes it or to regenerate a PRD."""
        return self.phase == Phase.PRODUCT and (
            self.is_phase_complete() or self.prd is not None
        )

    def can_generate_technical_document(self) -> bool:
        return self.phase == Phase.TECHNICAL and self.prd is not None

    def can_export_user_stories(self) -> bool:
        return self.prd is not None

    def can_reopen_product_phase(self) -> bool:
        return self.phase == Phase.TECHNICAL

    # --- Outdated documents ---

    def _has_user_messages_since(self, turn: int, phases: set[Phase]) -> bool:
        return any(t.user_message and t.phase in phases for t in self.turns[turn:])

    def is_prd_outdated(self) -> bool:
        if self.prd_turn is None:
            return False
        return self._has_user_messages_since(self.prd_turn, {Phase.PRODUCT})

    def is_technical_document_outdated(self) -> bool:
        if self.technical_document_turn is None:
            return False
        return (
            self.technical_document_prd_version != self.prd_version
            or self._has_user_messages_since(self.technical_document_turn, set(Phase))
        )

    def outdated_files(self) -> set[str]:
        outdated = set()
        if self.is_prd_outdated():
            outdated |= {
                PRD_FILENAME,
                USER_STORIES_FILENAME,
            }  # the CSV derives from the PRD
        if self.is_technical_document_outdated():
            outdated.add(TECHNICAL_DOCUMENT_FILENAME)
        return outdated & self.files.keys()

    # --- Conversation ---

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

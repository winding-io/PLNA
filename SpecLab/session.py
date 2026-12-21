"""Estado de una sesión de SpecLab, sin dependencias de Streamlit.

La sesión pasa por dos fases: «producto» (se define la idea → PRD) y «tecnica»
(se recogen preferencias → documento técnico). Una fase está «cerrada» cuando el
asistente indica en su última respuesta que ya se puede pulsar el botón de la fase.
"""

from dataclasses import dataclass, field

from langchain_core.documents import Document
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage

from schemas import PRD, DocumentoTecnico

FASES = {
    "producto": {
        "cierre": "«generar prd»",
        "aviso": "La definición del producto está lista. Pulsa «Generar PRD».",
    },
    "tecnica": {
        "cierre": "«generar documento técnico»",
        "aviso": "Las preferencias técnicas están recogidas. Pulsa «Generar Documento técnico».",
    },
}
MENSAJE_FASE_TECNICA = (
    "He generado el PRD. Ahora podemos concretar las preferencias técnicas."
)

# Nombres de los archivos descargables y su tipo MIME.
PRD_MD = "PRD.md"
TECNICO_MD = "docu_tech.md"
HISTORIAS_CSV = "historias_usuario.csv"
TIPOS_ARCHIVO = {
    PRD_MD: "text/markdown",
    TECNICO_MD: "text/markdown",
    HISTORIAS_CSV: "text/csv",
}


@dataclass
class Turno:
    pregunta: str | None  # None en los mensajes que el asistente emite por su cuenta
    respuesta: str
    fase: str


@dataclass
class Sesion:
    fase: str = "producto"
    turnos: list[Turno] = field(default_factory=list)
    prd: PRD | None = None
    documento_tecnico: DocumentoTecnico | None = None
    fuentes: list[Document] = field(default_factory=list)  # del último documento técnico
    archivos: dict[str, str] = field(default_factory=dict)  # nombre -> contenido exportado
    error: str | None = None  # mensaje que la interfaz muestra una vez tras un fallo

    def fase_cerrada(self) -> bool:
        if not self.turnos:
            return False
        return FASES[self.fase]["cierre"] in self.turnos[-1].respuesta.lower()

    def añadir_turno(self, pregunta: str | None, respuesta: str) -> None:
        self.turnos.append(Turno(pregunta, respuesta, self.fase))

    def historial(self) -> list[BaseMessage]:
        mensajes: list[BaseMessage] = []
        for turno in self.turnos:
            if turno.pregunta:
                mensajes.append(HumanMessage(content=turno.pregunta))
            mensajes.append(AIMessage(content=turno.respuesta))
        return mensajes

    def preferencias(self) -> str:
        """Parejas «pregunta del asistente + respuesta del usuario» de la fase técnica."""
        parejas = [
            f"Pregunta: {self.turnos[i - 1].respuesta if i > 0 else ''}\n"
            f"Respuesta: {turno.pregunta}"
            for i, turno in enumerate(self.turnos)
            if turno.fase == "tecnica" and turno.pregunta
        ]
        return "\n\n".join(parejas)

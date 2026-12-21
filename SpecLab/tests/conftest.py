"""Datos y dobles compartidos por las pruebas. Ninguna prueba llama a Google ni a ChromaDB."""

import pytest
from langchain_core.documents import Document

import chains
from schemas import PRD, DocumentoTecnico


def crear_prd() -> PRD:
    return PRD(
        introduccion="Plataforma para estudiantes.",
        objetivos=["Facilitar el acceso a la plataforma."],
        casos_uso=[
            PRD.CasoUso(
                identificador="CU-01",
                nombre="Registro e inicio de sesión",
                actor="Estudiante",
                descripcion="El estudiante crea su cuenta o accede a ella.",
            )
        ],
        historias_usuario=[
            PRD.HistoriaUsuario(
                identificador="HU-01",
                titulo="Registro e inicio de sesión",
                caso_uso_asociado="CU-01",
                enunciado=(
                    "Como estudiante, quiero registrarme e iniciar sesión con mi correo "
                    "o con Google Sign-In, para acceder rápidamente a mi cuenta."
                ),
                criterios_aceptacion=[
                    "El formulario permite el registro con nombre, correo válido y contraseña segura.",
                    "Existe un botón funcional de 'Iniciar sesión con Google'.",
                    "Al autenticarse correctamente, el usuario es redirigido a la vista principal de la plataforma.",
                ],
            )
        ],
    )


def crear_documento_tecnico() -> DocumentoTecnico:
    return DocumentoTecnico(
        contexto_restricciones="Aplicación web.",
        tecnologias=[
            DocumentoTecnico.TecnologiaSeleccionada(
                nombre="React",
                funcion="Interfaz",
                justificacion="Preferencia del usuario.",
                estado="confirmada",
            )
        ],
        organizacion_integracion="Frontend y API separados.",
        reglas_desarrollo=["Componentes pequeños."],
        fuentes=[
            DocumentoTecnico.FuenteTecnica(
                fuente="03_frontend/react.md", uso="Elección del frontend."
            )
        ],
        decisiones_pendientes=[],
    )


DOCUMENTO_CORPUS = Document(
    page_content="React es una biblioteca de interfaces.",
    metadata={"source": "03_frontend/react.md"},
)


class RetrieverFalso:
    """Imita al retriever de ChromaDB y guarda las consultas recibidas."""

    def __init__(self, documentos=None):
        self.documentos = documentos if documentos is not None else [DOCUMENTO_CORPUS]
        self.consultas = []

    def invoke(self, consulta):
        self.consultas.append(consulta)
        return self.documentos


@pytest.fixture
def modelo_falso(monkeypatch):
    """Sustituye las cadenas de chains.py por respuestas fijas.

    El chat responde con el texto de cierre de la fase cuando el mensaje contiene «listo».
    """
    llamadas = []

    def responder(mensaje, historial, fase, llm):
        llamadas.append(("conversacion", fase))
        if "falla" in mensaje:
            raise RuntimeError("fallo simulado del proveedor")
        if "listo" in mensaje:
            boton = "«Generar PRD»" if fase == "producto" else "«Generar documento técnico»"
            return f"Ya está todo. Puedes pulsar {boton}."
        return f"Respuesta en fase {fase}."

    def generar_prd(historial, llm):
        llamadas.append(("prd", len(historial)))
        return crear_prd()

    def generar_documento_tecnico(prd_markdown, preferencias, contexto, llm):
        llamadas.append(("tecnico", preferencias, contexto))
        return crear_documento_tecnico()

    monkeypatch.setattr(chains, "responder_conversacion", responder)
    monkeypatch.setattr(chains, "generar_prd", generar_prd)
    monkeypatch.setattr(chains, "generar_documento_tecnico", generar_documento_tecnico)
    return llamadas

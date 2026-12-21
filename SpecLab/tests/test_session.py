from langchain_core.messages import AIMessage, HumanMessage

from session import Sesion


def test_sesion_nueva_empieza_en_producto_y_abierta():
    sesion = Sesion()
    assert sesion.fase == "producto"
    assert not sesion.fase_cerrada()


def test_fase_cerrada_cuando_la_ultima_respuesta_tiene_el_cierre():
    sesion = Sesion()
    sesion.añadir_turno("hola", "Cuando quieras, puedes pulsar «Generar PRD».")
    assert sesion.fase_cerrada()
    sesion.añadir_turno("una cosa más", "Vale, sigamos.")
    assert not sesion.fase_cerrada()


def test_el_cierre_depende_de_la_fase():
    sesion = Sesion(fase="tecnica")
    sesion.añadir_turno("x", "Puedes pulsar «Generar PRD».")
    assert not sesion.fase_cerrada()
    sesion.añadir_turno("y", "Puedes pulsar «Generar documento técnico».")
    assert sesion.fase_cerrada()


def test_historial_omite_preguntas_vacias():
    sesion = Sesion()
    sesion.añadir_turno("hola", "respuesta")
    sesion.añadir_turno(None, "mensaje del asistente")
    assert sesion.historial() == [
        HumanMessage(content="hola"),
        AIMessage(content="respuesta"),
        AIMessage(content="mensaje del asistente"),
    ]


def test_preferencias_empareja_pregunta_del_asistente_y_respuesta_del_usuario():
    sesion = Sesion()
    sesion.añadir_turno("idea", "respuesta de producto")
    sesion.fase = "tecnica"
    sesion.añadir_turno(None, "¿Qué frontend prefieres?")
    sesion.añadir_turno("React", "¿Y la base de datos?")
    sesion.añadir_turno("PostgreSQL", "Perfecto.")
    assert sesion.preferencias() == (
        "Pregunta: ¿Qué frontend prefieres?\nRespuesta: React\n\n"
        "Pregunta: ¿Y la base de datos?\nRespuesta: PostgreSQL"
    )


def test_sesiones_distintas_no_comparten_listas():
    a, b = Sesion(), Sesion()
    a.añadir_turno("hola", "adiós")
    assert b.turnos == []

from langchain_core.messages import AIMessage, HumanMessage

from session import Phase, Session


def test_new_session_starts_in_open_product_phase():
    session = Session()
    assert session.phase == Phase.PRODUCT
    assert not session.is_phase_complete()


def test_phase_is_complete_when_last_reply_has_closing_marker():
    session = Session()
    session.add_turn("hola", "Cuando quieras, puedes pulsar «Generar PRD».")
    assert session.is_phase_complete()
    session.add_turn("una cosa más", "Vale, sigamos.")
    assert not session.is_phase_complete()


def test_closing_marker_depends_on_phase():
    session = Session(phase=Phase.TECHNICAL)
    session.add_turn("x", "Puedes pulsar «Generar PRD».")
    assert not session.is_phase_complete()
    session.add_turn("y", "Puedes pulsar «Generar documento técnico».")
    assert session.is_phase_complete()


def test_chat_history_skips_assistant_only_turns_user_message():
    session = Session()
    session.add_turn("hola", "respuesta")
    session.add_turn(None, "mensaje del asistente")
    assert session.chat_history() == [
        HumanMessage(content="hola"),
        AIMessage(content="respuesta"),
        AIMessage(content="mensaje del asistente"),
    ]


def test_technical_preferences_pair_assistant_question_with_user_answer():
    session = Session()
    session.add_turn("idea", "respuesta de producto")
    session.phase = Phase.TECHNICAL
    session.add_turn(None, "¿Qué frontend prefieres?")
    session.add_turn("React", "¿Y la base de datos?")
    session.add_turn("PostgreSQL", "Perfecto.")
    assert session.technical_preferences() == (
        "Pregunta: ¿Qué frontend prefieres?\nRespuesta: React\n\n"
        "Pregunta: ¿Y la base de datos?\nRespuesta: PostgreSQL"
    )


def test_sessions_do_not_share_mutable_state():
    first, second = Session(), Session()
    first.add_turn("hola", "adiós")
    assert second.turns == []


def test_generation_rules_follow_the_phase():
    session = Session()
    assert not session.can_generate_prd()
    session.add_turn("idea", "Puedes pulsar «Generar PRD».")
    assert session.can_generate_prd()
    assert not session.can_generate_technical_document()
    assert not session.can_reopen_product_phase()


def test_documents_become_outdated_after_relevant_messages():
    session = Session(phase=Phase.TECHNICAL, prd_turn=0, prd_version=1)
    session.files = {"PRD.md": "x", "docu_tech.md": "y"}
    session.technical_document_turn = 0
    session.technical_document_prd_version = 1
    assert session.outdated_files() == set()

    session.add_turn("Mejor Vue que React", "Anotado.")  # technical message
    assert session.outdated_files() == {"docu_tech.md"}

    session.phase = Phase.PRODUCT
    session.add_turn("Añade un modo oscuro", "Anotado.")  # product message
    assert session.outdated_files() == {"PRD.md", "docu_tech.md"}


def test_new_prd_version_outdates_the_technical_document():
    session = Session(prd_version=2, technical_document_turn=0, technical_document_prd_version=1)
    session.files = {"docu_tech.md": "y"}
    assert session.is_technical_document_outdated()

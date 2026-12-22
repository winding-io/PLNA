import pytest

import actions
import chains
from conftest import FakeRetriever, make_prd
from session import (
    PRD_FILENAME,
    PRD_UPDATED_GREETING,
    TECHNICAL_DOCUMENT_FILENAME,
    TECHNICAL_PHASE_GREETING,
    USER_STORIES_FILENAME,
    Phase,
    Session,
)


def session_with_prd() -> Session:
    session = Session()
    actions.generate_prd(session, llm=None)
    return session


def test_send_message_adds_turn_in_current_phase(fake_chains):
    session = Session()
    actions.send_message(session, "hola", llm=None)
    assert len(session.turns) == 1
    assert session.turns[0].user_message == "hola"
    assert session.turns[0].phase == Phase.PRODUCT


def test_send_message_leaves_session_untouched_on_failure(fake_chains):
    session = Session()
    with pytest.raises(RuntimeError):
        actions.send_message(session, "falla", llm=None)
    assert session.turns == []


def test_generate_prd_stores_markdown_and_moves_to_technical_phase(fake_chains):
    session = session_with_prd()
    assert session.prd is not None
    assert session.files[PRD_FILENAME].startswith("# PRD")
    assert session.phase == Phase.TECHNICAL
    assert session.turns[-1].assistant_message == TECHNICAL_PHASE_GREETING
    assert not session.is_phase_complete()  # chat reopens for technical preferences


def test_regenerating_prd_does_not_repeat_phase_transition(fake_chains):
    session = session_with_prd()
    actions.generate_prd(session, llm=None)
    greetings = [t.assistant_message for t in session.turns].count(TECHNICAL_PHASE_GREETING)
    assert greetings == 1


def test_regenerating_prd_refreshes_existing_csv(fake_chains):
    session = session_with_prd()
    actions.export_user_stories(session)
    session.files[USER_STORIES_FILENAME] = "stale"
    actions.generate_prd(session, llm=None)
    assert session.files[USER_STORIES_FILENAME].startswith("Summary,")


def test_generate_prd_keeps_previous_version_on_failure(fake_chains, monkeypatch):
    session = session_with_prd()
    previous = session.files[PRD_FILENAME]

    def fail(*args):
        raise ValueError("schema mismatch")

    monkeypatch.setattr(chains, "generate_prd", fail)
    with pytest.raises(ValueError):
        actions.generate_prd(session, llm=None)
    assert session.files[PRD_FILENAME] == previous


def test_generate_technical_document_uses_preferences_and_corpus(fake_chains):
    session = session_with_prd()
    actions.send_message(session, "Quiero React", llm=None)
    retriever = FakeRetriever()

    actions.generate_technical_document(session, llm=None, retriever=retriever)

    assert "Quiero React" in retriever.queries[0]
    _, preferences, context = fake_chains[-1]
    assert preferences == f"Pregunta: {TECHNICAL_PHASE_GREETING}\nRespuesta: Quiero React"
    assert "Fuente: 03_frontend/react.md" in context
    assert session.files[TECHNICAL_DOCUMENT_FILENAME].strip()
    assert [d.metadata["source"] for d in session.sources] == ["03_frontend/react.md"]


def test_generate_technical_document_without_preferences_says_so(fake_chains):
    session = session_with_prd()
    actions.generate_technical_document(session, llm=None, retriever=FakeRetriever())
    _, preferences, _ = fake_chains[-1]
    assert preferences == actions.NO_PREFERENCES_PLACEHOLDER


def test_export_user_stories_does_not_call_the_model(fake_chains):
    session = Session(prd=make_prd())
    actions.export_user_stories(session)
    assert session.files[USER_STORIES_FILENAME].startswith("Summary,Issue Type,Description,Labels")
    assert fake_chains == []


def test_generate_technical_document_reports_each_step(fake_chains):
    session = session_with_prd()
    steps = []
    actions.generate_technical_document(
        session, llm=None, retriever=FakeRetriever(), on_progress=steps.append
    )
    assert len(steps) == 3
    assert "03_frontend/react.md" in steps[1]



def test_reopen_and_update_prd_returns_to_technical_phase(fake_chains):
    session = session_with_prd()
    actions.reopen_product_phase(session)
    assert session.phase == Phase.PRODUCT
    assert session.can_generate_prd()
    actions.generate_prd(session, llm=None)
    assert session.phase == Phase.TECHNICAL
    assert session.prd_version == 2
    assert session.turns[-1].assistant_message == PRD_UPDATED_GREETING

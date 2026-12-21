"""UI smoke tests with Streamlit's AppTest, using fake chains, LLM and retriever.

AppTest re-executes app.py on every run, so its `from providers import ...` picks up
the functions patched here.
"""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import providers
from conftest import FakeRetriever

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")


@pytest.fixture
def app(fake_chains, monkeypatch):
    monkeypatch.setattr(providers, "create_llm", lambda settings: None)
    monkeypatch.setattr(providers, "create_retriever", lambda settings: FakeRetriever())
    app_test = AppTest.from_file(APP_PATH, default_timeout=30).run()
    assert not app_test.exception
    return app_test


def button(app, label):
    return next(b for b in app.button if b.label == label)


def download_labels(app):
    return [d.label for d in app.get("download_button")]


def send(app, text):
    app.chat_input[0].set_value(text).run()
    assert not app.exception


def click(app, label):
    button(app, label).click().run()
    assert not app.exception


def test_initial_state(app):
    assert button(app, "Generar PRD").disabled
    assert button(app, "Generar Documento técnico").disabled
    assert button(app, "Generar CSV de historias").disabled
    assert not app.chat_input[0].disabled
    assert download_labels(app) == []


def test_model_error_is_shown_and_conversation_is_kept(app):
    send(app, "hola")
    send(app, "falla")
    assert "Tipo de error: RuntimeError" in app.error[0].value
    assert len(app.session_state.session.turns) == 1


def test_full_flow(app):
    send(app, "Quiero una app, listo")
    assert app.chat_input[0].disabled
    assert not button(app, "Generar PRD").disabled

    click(app, "Generar PRD")
    assert app.session_state.session.phase == "technical"
    assert not app.chat_input[0].disabled
    assert button(app, "Generar PRD").disabled
    assert download_labels(app) == ["⬇ PRD.md"]

    send(app, "React, listo")
    assert app.chat_input[0].disabled
    click(app, "Generar Documento técnico")
    assert [e.label for e in app.expander] == ["Documento 1 · 03_frontend/react.md"]

    click(app, "Generar CSV de historias")
    assert download_labels(app) == ["⬇ PRD.md", "⬇ docu_tech.md", "⬇ historias_usuario.csv"]

    click(app, "Vaciar sesión")
    assert app.session_state.session.turns == []
    assert download_labels(app) == []

"""Pruebas de humo de la interfaz con AppTest, con el modelo y el retriever simulados.

AppTest ejecuta app.py en cada recarga, así que sus «from providers import …» ya
leen las funciones sustituidas aquí.
"""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import providers
from conftest import RetrieverFalso

APP = str(Path(__file__).resolve().parent.parent / "app.py")


@pytest.fixture
def at(modelo_falso, monkeypatch):
    monkeypatch.setattr(providers, "crear_llm", lambda ajustes: None)
    monkeypatch.setattr(providers, "crear_retriever", lambda ajustes: RetrieverFalso())
    prueba = AppTest.from_file(APP, default_timeout=30).run()
    assert not prueba.exception
    return prueba


def boton(at, texto):
    return next(b for b in at.button if b.label == texto)


def descargas(at):
    return [d.label for d in at.get("download_button")]


def escribir(at, texto):
    at.chat_input[0].set_value(texto).run()
    assert not at.exception


def pulsar(at, texto):
    boton(at, texto).click().run()
    assert not at.exception


def test_estado_inicial(at):
    assert boton(at, "Generar PRD").disabled
    assert boton(at, "Generar Documento técnico").disabled
    assert boton(at, "Generar CSV de historias").disabled
    assert not at.chat_input[0].disabled
    assert descargas(at) == []


def test_error_del_modelo_se_muestra_sin_perder_la_conversacion(at):
    escribir(at, "hola")
    escribir(at, "falla")
    assert "Tipo de error: RuntimeError" in at.error[0].value
    assert len(at.session_state.sesion.turnos) == 1


def test_flujo_completo(at):
    escribir(at, "Quiero una app, listo")
    assert at.chat_input[0].disabled
    assert not boton(at, "Generar PRD").disabled

    pulsar(at, "Generar PRD")
    assert at.session_state.sesion.fase == "tecnica"
    assert not at.chat_input[0].disabled
    assert boton(at, "Generar PRD").disabled
    assert descargas(at) == ["⬇ PRD.md"]

    escribir(at, "React, listo")
    assert at.chat_input[0].disabled
    pulsar(at, "Generar Documento técnico")
    assert [e.label for e in at.expander] == ["Documento 1 · 03_frontend/react.md"]

    pulsar(at, "Generar CSV de historias")
    assert descargas(at) == ["⬇ PRD.md", "⬇ docu_tech.md", "⬇ historias_usuario.csv"]

    pulsar(at, "Vaciar sesión")
    assert at.session_state.sesion.turnos == []
    assert descargas(at) == []

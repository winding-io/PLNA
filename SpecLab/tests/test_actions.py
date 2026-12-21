import pytest

import actions
import chains
from conftest import RetrieverFalso, crear_prd
from session import HISTORIAS_CSV, MENSAJE_FASE_TECNICA, PRD_MD, TECNICO_MD, Sesion


def sesion_con_prd() -> Sesion:
    sesion = Sesion()
    actions.crear_prd(sesion, llm=None)
    return sesion


def test_responder_añade_un_turno_en_la_fase_actual(modelo_falso):
    sesion = Sesion()
    actions.responder(sesion, "hola", llm=None)
    assert len(sesion.turnos) == 1
    assert sesion.turnos[0].pregunta == "hola"
    assert sesion.turnos[0].fase == "producto"


def test_responder_no_toca_la_sesion_si_falla(modelo_falso):
    sesion = Sesion()
    with pytest.raises(RuntimeError):
        actions.responder(sesion, "falla", llm=None)
    assert sesion.turnos == []


def test_crear_prd_guarda_markdown_y_pasa_a_fase_tecnica(modelo_falso):
    sesion = sesion_con_prd()
    assert sesion.prd is not None
    assert sesion.archivos[PRD_MD].startswith("# PRD")
    assert sesion.fase == "tecnica"
    assert sesion.turnos[-1].respuesta == MENSAJE_FASE_TECNICA
    assert not sesion.fase_cerrada()  # el chat se reabre para las preferencias


def test_regenerar_prd_no_repite_el_cambio_de_fase(modelo_falso):
    sesion = sesion_con_prd()
    actions.crear_prd(sesion, llm=None)
    assert [t.respuesta for t in sesion.turnos].count(MENSAJE_FASE_TECNICA) == 1


def test_regenerar_prd_actualiza_el_csv_existente(modelo_falso):
    sesion = sesion_con_prd()
    actions.crear_csv(sesion)
    sesion.archivos[HISTORIAS_CSV] = "desfasado"
    actions.crear_prd(sesion, llm=None)
    assert sesion.archivos[HISTORIAS_CSV].startswith("Summary,")


def test_crear_prd_conserva_el_anterior_si_falla(modelo_falso, monkeypatch):
    sesion = sesion_con_prd()
    anterior = sesion.archivos[PRD_MD]

    def fallar(*args):
        raise ValueError("sin esquema")

    monkeypatch.setattr(chains, "generar_prd", fallar)
    with pytest.raises(ValueError):
        actions.crear_prd(sesion, llm=None)
    assert sesion.archivos[PRD_MD] == anterior


def test_crear_documento_tecnico_usa_preferencias_y_corpus(modelo_falso):
    sesion = sesion_con_prd()
    actions.responder(sesion, "Quiero React", llm=None)
    retriever = RetrieverFalso()

    actions.crear_documento_tecnico(sesion, llm=None, retriever=retriever)

    assert "Quiero React" in retriever.consultas[0]
    _, preferencias, contexto = modelo_falso[-1]
    assert f"Pregunta: {MENSAJE_FASE_TECNICA}\nRespuesta: Quiero React" == preferencias
    assert "Fuente: 03_frontend/react.md" in contexto
    assert sesion.archivos[TECNICO_MD].strip()
    assert [d.metadata["source"] for d in sesion.fuentes] == ["03_frontend/react.md"]


def test_crear_documento_tecnico_sin_preferencias_lo_indica(modelo_falso):
    sesion = sesion_con_prd()
    actions.crear_documento_tecnico(sesion, llm=None, retriever=RetrieverFalso())
    _, preferencias, _ = modelo_falso[-1]
    assert preferencias == "No se han indicado preferencias técnicas."


def test_crear_csv_no_llama_al_modelo(modelo_falso):
    sesion = Sesion(prd=crear_prd())
    actions.crear_csv(sesion)
    assert sesion.archivos[HISTORIAS_CSV].startswith("Summary,Issue Type,Description,Labels")
    assert modelo_falso == []

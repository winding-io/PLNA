import csv
import io
from pathlib import Path

from conftest import crear_documento_tecnico, crear_prd
from exporters import documento_tecnico_a_markdown, historias_a_csv, prd_a_markdown

EJEMPLO = Path(__file__).resolve().parent.parent / "Ejemplo_conversacion"


def test_csv_coincide_con_el_ejemplo():
    filas = list(csv.reader(io.StringIO(historias_a_csv(crear_prd()))))
    ejemplo = list(csv.reader((EJEMPLO / "historias_usuario.csv").open(encoding="utf-8")))
    assert filas[0] == ejemplo[0]  # cabecera
    assert filas[1] == ejemplo[1]  # HU-01


def test_csv_escapa_comas_y_saltos_de_linea():
    texto = historias_a_csv(crear_prd())
    assert len(list(csv.reader(io.StringIO(texto)))) == 2


def test_prd_markdown_tiene_las_secciones_del_ejemplo():
    markdown = prd_a_markdown(crear_prd())
    for seccion in (
        "# PRD",
        "## 1. Introducción",
        "## 2. Objetivos de la aplicación",
        "## 3. Casos de uso",
        "## 4. Historias de usuario",
        "### HU-01. Registro e inicio de sesión",
    ):
        assert seccion in markdown


def test_prd_markdown_escapa_barras_en_la_tabla():
    prd = crear_prd()
    prd.casos_uso[0].nombre = "Alta | baja"
    assert "Alta \\| baja" in prd_a_markdown(prd)


def test_documento_tecnico_markdown_incluye_estado_y_fuentes():
    markdown = documento_tecnico_a_markdown(crear_documento_tecnico())
    assert "**Estado:** confirmada." in markdown
    assert "03_frontend/react.md" in markdown
    assert "No hay decisiones pendientes." in markdown

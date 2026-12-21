import csv
import io
from pathlib import Path

from conftest import make_prd, make_technical_document
from exporters import prd_to_markdown, technical_document_to_markdown, user_stories_to_csv

EXAMPLES_DIR = Path(__file__).resolve().parent.parent / "Ejemplo_conversacion"


def parse_csv(text: str) -> list[list[str]]:
    return list(csv.reader(io.StringIO(text)))


def test_user_stories_csv_matches_reference_file():
    rows = parse_csv(user_stories_to_csv(make_prd()))
    reference = parse_csv((EXAMPLES_DIR / "historias_usuario.csv").read_text(encoding="utf-8"))
    assert rows[0] == reference[0]  # header
    assert rows[1] == reference[1]  # HU-01


def test_user_stories_csv_quotes_commas_and_newlines():
    assert len(parse_csv(user_stories_to_csv(make_prd()))) == 2


def test_prd_markdown_has_reference_sections():
    markdown = prd_to_markdown(make_prd())
    for heading in (
        "# PRD",
        "## 1. Introducción",
        "## 2. Objetivos de la aplicación",
        "## 3. Casos de uso",
        "## 4. Historias de usuario",
        "### HU-01. Registro e inicio de sesión",
    ):
        assert heading in markdown


def test_prd_markdown_escapes_pipes_in_table():
    prd = make_prd()
    prd.use_cases[0].name = "Alta | baja"
    assert "Alta \\| baja" in prd_to_markdown(prd)


def test_technical_document_markdown_includes_status_and_sources():
    markdown = technical_document_to_markdown(make_technical_document())
    assert "**Estado:** confirmada." in markdown
    assert "03_frontend/react.md" in markdown
    assert "No hay decisiones pendientes." in markdown

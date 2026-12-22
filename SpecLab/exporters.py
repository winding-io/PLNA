"""Deterministic exports from validated documents: no LLM calls involved.

Output formats match the reference files in Ejemplo_conversacion/.
"""

import csv
import io

from schemas import PRD, TechnicalDocument

USER_STORIES_CSV_HEADER = ["Summary", "Issue Type", "Description", "Labels"]
JIRA_LABEL = "speclab"


def _table_cell(text: str) -> str:
    """Prevents text from breaking a Markdown table."""
    return str(text).replace("|", "\\|").replace("\n", " ").strip()


def prd_to_markdown(prd: PRD) -> str:
    """Renders a validated PRD as Markdown (format of Ejemplo_conversacion/PRD.md)."""
    lines = ["# PRD", "", "## 1. Introducción", "", prd.introduction.strip(), ""]

    lines += ["## 2. Objetivos de la aplicación", ""]
    lines += [f"- {goal.strip()}" for goal in prd.goals]
    lines.append("")

    lines += [
        "## 3. Casos de uso",
        "",
        "| Identificador | Nombre | Actor | Descripción |",
        "|---|---|---|---|",
    ]
    lines += [
        f"| {_table_cell(use_case.id)} | {_table_cell(use_case.name)} | "
        f"{_table_cell(use_case.actor)} | {_table_cell(use_case.description)} |"
        for use_case in prd.use_cases
    ]
    lines.append("")

    lines += ["## 4. Historias de usuario", ""]
    for story in prd.user_stories:
        lines += [
            f"### {story.id}. {story.title}",
            "",
            f"**Caso de uso asociado:** {story.use_case_id}.",
            "",
            story.statement.strip(),
            "",
            "**Criterios de aceptación**",
            "",
        ]
        lines += [f"- {criterion.strip()}" for criterion in story.acceptance_criteria]
        lines.append("")

    return "\n".join(lines)


def technical_document_to_markdown(document: TechnicalDocument) -> str:
    """Renders a validated technical document as Markdown (format of Ejemplo_conversacion/docu_tech.md)."""
    lines = [
        "# Documento técnico",
        "",
        "## 1. Contexto y restricciones",
        "",
        document.context_and_constraints.strip(),
        "",
        "## 2. Tecnologías seleccionadas",
        "",
    ]
    for technology in document.technologies:
        lines += [
            f"### {technology.name}",
            "",
            f"**Estado:** {technology.status.strip().rstrip('.')}.",
            "",
            f"**Función:** {technology.role.strip()}",
            "",
            f"**Justificación:** {technology.rationale.strip()}",
            "",
        ]

    lines += [
        "## 3. Organización e integración de componentes",
        "",
        document.architecture.strip(),
        "",
        "## 4. Reglas de desarrollo",
        "",
    ]
    lines += [f"- {guideline.strip()}" for guideline in document.development_guidelines]
    lines.append("")

    lines += ["## 5. Fuentes y decisiones pendientes", ""]
    if document.sources:
        lines += [
            f"- **{source.path}:** {source.usage.strip()}"
            for source in document.sources
        ]
    else:
        lines.append(
            "- El corpus no ha aportado información suficiente para este documento."
        )
    lines += ["", "**Decisiones pendientes**", ""]
    if document.open_decisions:
        lines += [f"- {decision.strip()}" for decision in document.open_decisions]
    else:
        lines.append("- No hay decisiones pendientes.")
    lines.append("")

    return "\n".join(lines)


def user_stories_to_csv(prd: PRD) -> str:
    """Exports the PRD's user stories as a Jira-importable CSV, one row per story."""
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(USER_STORIES_CSV_HEADER)
    for story in prd.user_stories:
        criteria = "\n".join(
            f"- {criterion.strip()}" for criterion in story.acceptance_criteria
        )
        description = (
            f"{story.statement.strip()}\n\n"
            f"Caso de uso: {story.use_case_id.strip().rstrip('.')}\n\n"
            f"Criterios de aceptación:\n{criteria}"
        )
        writer.writerow(
            [f"{story.id}. {story.title}", "Story", description, JIRA_LABEL]
        )
    return buffer.getvalue()

"""Exportaciones deterministas desde datos validados: no requieren un LLM."""

import csv
import io


def _celda(texto: str) -> str:
    """Evita que el texto rompa una tabla Markdown."""
    return str(texto).replace("|", "\\|").replace("\n", " ").strip()


def prd_a_markdown(prd) -> str:
    """Convierte un PRD validado en Markdown, con el formato de Ejemplo_conversacion/PRD.md."""
    lineas = ["# PRD", "", "## 1. Introducción", "", prd.introduccion.strip(), ""]

    lineas += ["## 2. Objetivos de la aplicación", ""]
    lineas += [f"- {objetivo.strip()}" for objetivo in prd.objetivos]
    lineas.append("")

    lineas += [
        "## 3. Casos de uso",
        "",
        "| Identificador | Nombre | Actor | Descripción |",
        "|---|---|---|---|",
    ]
    lineas += [
        f"| {_celda(caso.identificador)} | {_celda(caso.nombre)} | "
        f"{_celda(caso.actor)} | {_celda(caso.descripcion)} |"
        for caso in prd.casos_uso
    ]
    lineas.append("")

    lineas += ["## 4. Historias de usuario", ""]
    for historia in prd.historias_usuario:
        lineas += [
            f"### {historia.identificador}. {historia.titulo}",
            "",
            f"**Caso de uso asociado:** {historia.caso_uso_asociado}.",
            "",
            historia.enunciado.strip(),
            "",
            "**Criterios de aceptación**",
            "",
        ]
        lineas += [f"- {criterio.strip()}" for criterio in historia.criterios_aceptacion]
        lineas.append("")

    return "\n".join(lineas)


def documento_tecnico_a_markdown(documento) -> str:
    """Convierte un documento técnico validado en Markdown, con el formato de
    Ejemplo_conversacion/docu_tech.md."""
    lineas = [
        "# Documento técnico",
        "",
        "## 1. Contexto y restricciones",
        "",
        documento.contexto_restricciones.strip(),
        "",
        "## 2. Tecnologías seleccionadas",
        "",
    ]
    for tecnologia in documento.tecnologias:
        lineas += [
            f"### {tecnologia.nombre}",
            "",
            f"**Estado:** {tecnologia.estado.strip().rstrip('.')}.",
            "",
            f"**Función:** {tecnologia.funcion.strip()}",
            "",
            f"**Justificación:** {tecnologia.justificacion.strip()}",
            "",
        ]

    lineas += [
        "## 3. Organización e integración de componentes",
        "",
        documento.organizacion_integracion.strip(),
        "",
        "## 4. Reglas de desarrollo",
        "",
    ]
    lineas += [f"- {regla.strip()}" for regla in documento.reglas_desarrollo]
    lineas.append("")

    lineas += ["## 5. Fuentes y decisiones pendientes", ""]
    if documento.fuentes:
        lineas += [f"- **{fuente.fuente}:** {fuente.uso.strip()}" for fuente in documento.fuentes]
    else:
        lineas.append("- El corpus no ha aportado información suficiente para este documento.")
    lineas += ["", "**Decisiones pendientes**", ""]
    if documento.decisiones_pendientes:
        lineas += [f"- {decision.strip()}" for decision in documento.decisiones_pendientes]
    else:
        lineas.append("- No hay decisiones pendientes.")
    lineas.append("")

    return "\n".join(lineas)


def historias_a_csv(prd) -> str:
    """Convierte las historias de usuario del PRD validado en un CSV importable en Jira.

    Sigue el formato de Ejemplo_conversacion/historias_usuario.csv: una fila por historia
    con las columnas Summary, Issue Type, Description y Labels.
    """
    salida = io.StringIO()
    escritor = csv.writer(salida, lineterminator="\n")
    escritor.writerow(["Summary", "Issue Type", "Description", "Labels"])
    for historia in prd.historias_usuario:
        criterios = "\n".join(f"- {criterio.strip()}" for criterio in historia.criterios_aceptacion)
        descripcion = (
            f"{historia.enunciado.strip()}\n\n"
            f"Caso de uso: {historia.caso_uso_asociado.strip().rstrip('.')}\n\n"
            f"Criterios de aceptación:\n{criterios}"
        )
        escritor.writerow(
            [f"{historia.identificador}. {historia.titulo}", "Story", descripcion, "speclab"]
        )
    return salida.getvalue()

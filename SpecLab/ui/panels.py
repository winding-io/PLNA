"""Result panels: current documents, downloads and retrieved sources."""

import streamlit as st

from session import MIME_TYPES, PRD_FILENAME, TECHNICAL_DOCUMENT_FILENAME, Session

OUTDATED_NOTICES = {
    PRD_FILENAME: "Hay correcciones posteriores a este PRD. Pulsa «Actualizar PRD» "
    "para incorporarlas; mientras tanto se conserva esta versión.",
    TECHNICAL_DOCUMENT_FILENAME: "El PRD o las preferencias han cambiado desde que se "
    "generó este documento. Pulsa «Generar Documento técnico» para actualizarlo.",
}


def render_header_and_caption() -> None:
    st.set_page_config(page_title="101_SpecLab", page_icon="🧭", layout="wide")
    st.title("101_SpecLab")
    st.caption("Asistente para definir productos de software")


def render_documents(session: Session) -> None:
    st.subheader("Documentos actuales")
    outdated = session.outdated_files()
    tabs = {
        PRD_FILENAME: ("PRD", "_Todavía no se ha generado el PRD._"),
        TECHNICAL_DOCUMENT_FILENAME: (
            "Documento técnico",
            "_Todavía no se ha generado el documento técnico._",
        ),
    }
    labels = [
        f"{label} · pendiente" if filename in outdated else label
        for filename, (label, _) in tabs.items()
    ]
    for tab, (filename, (_, placeholder)) in zip(st.tabs(labels), tabs.items()):
        with tab:
            if filename in outdated:
                st.warning(OUTDATED_NOTICES[filename], icon=":material/update:")
            st.markdown(session.files.get(filename) or placeholder)


def render_downloads(session: Session) -> None:
    # Downloads serve the stored results; nothing is regenerated.
    st.subheader("Archivos generados")
    outdated = session.outdated_files()
    for filename, mime_type in MIME_TYPES.items():
        if filename in session.files:
            st.download_button(
                f"{filename} (pendiente de actualizar)"
                if filename in outdated
                else filename,
                icon=":material/download:",
                data=session.files[filename],
                file_name=filename,
                mime=mime_type,
                use_container_width=True,
            )
    if not session.files:
        st.caption("Todavía no hay archivos generados.")


def render_sources(session: Session) -> None:
    st.subheader("Fuentes recuperadas")
    for number, document in enumerate(session.sources, 1):
        source = document.metadata.get("source", "desconocida")
        with st.expander(f"Documento {number} · {source}"):
            st.markdown(document.page_content)
    if not session.sources:
        st.caption("Se mostrarán al generar el documento técnico.")

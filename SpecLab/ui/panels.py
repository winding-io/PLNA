"""Result panels: current documents, downloads and retrieved sources."""

import streamlit as st

from session import MIME_TYPES, PRD_FILENAME, TECHNICAL_DOCUMENT_FILENAME, Session


def render_documents(session: Session) -> None:
    st.subheader("Documentos actuales")
    prd_tab, technical_tab = st.tabs(["PRD", "Documento técnico"])
    with prd_tab:
        st.markdown(
            session.files.get(PRD_FILENAME) or "_Todavía no se ha generado el PRD._"
        )
    with technical_tab:
        st.markdown(
            session.files.get(TECHNICAL_DOCUMENT_FILENAME)
            or "_Todavía no se ha generado el documento técnico._"
        )


def render_downloads(session: Session) -> None:
    # Downloads serve the stored results; nothing is regenerated.
    st.subheader("Archivos generados")
    for filename, mime_type in MIME_TYPES.items():
        if filename in session.files:
            st.download_button(
                f"⬇ {filename}",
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

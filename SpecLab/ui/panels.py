"""Paneles de resultados: documentos actuales, archivos descargables y fuentes."""

import streamlit as st

from session import PRD_MD, TECNICO_MD, TIPOS_ARCHIVO, Sesion


def documentos_actuales(sesion: Sesion) -> None:
    st.subheader("Documentos actuales")
    pestana_prd, pestana_tecnico = st.tabs(["PRD", "Documento técnico"])
    with pestana_prd:
        st.markdown(
            sesion.archivos.get(PRD_MD) or "_Todavía no se ha generado el PRD._"
        )
    with pestana_tecnico:
        st.markdown(
            sesion.archivos.get(TECNICO_MD)
            or "_Todavía no se ha generado el documento técnico._"
        )


def archivos_generados(sesion: Sesion) -> None:
    # Las descargas usan los resultados guardados, sin volver a generarlos.
    st.subheader("Archivos generados")
    for nombre, tipo in TIPOS_ARCHIVO.items():
        if nombre in sesion.archivos:
            st.download_button(
                f"⬇ {nombre}",
                data=sesion.archivos[nombre],
                file_name=nombre,
                mime=tipo,
                use_container_width=True,
            )
    if not sesion.archivos:
        st.caption("Todavía no hay archivos generados.")


def fuentes_recuperadas(sesion: Sesion) -> None:
    st.subheader("Fuentes recuperadas")
    for numero, documento in enumerate(sesion.fuentes, 1):
        fuente = documento.metadata.get("source", "desconocida")
        with st.expander(f"Documento {numero} · {fuente}"):
            st.markdown(documento.page_content)
    if not sesion.fuentes:
        st.caption("Se mostrarán al generar el documento técnico.")

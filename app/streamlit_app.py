import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
import streamlit as st

from app.core.agent import AgentContext, run_agent_turn
from app.core.config import settings
from app.core.extractor import (
    EditalExtractor,
    ExtractionError,
    load_saved,
    save_extraction,
)
from app.core.llmClient import LLMClient, LLMError
from app.core.pdfProcessor import process_pdf, save_upload
from app.core.ragEngine import RAGEngine
from app.schemas.checkup import LembreteRequest
from app.tools.tools.calendar import gerar_conteudo_ics
from pydantic import ValidationError

st.set_page_config(page_title=settings.PROJECT_NAME, layout="wide")


def mostrar_rastreamento(trace, iterations):
    with st.expander(f"Rastreamento · {len(trace)} chamada(s) · {iterations} iteração(ões)"):
        if not trace:
            st.caption("Nenhuma ferramenta foi necessária neste turno.")
        for step in trace:
            st.markdown(f"**Iteração {step['iteration']} · `{step['tool']}`**")
            st.json(step["arguments"])
            st.write(step["result"])


@st.cache_resource(show_spinner="Carregando modelo de embeddings...")
def get_rag() -> RAGEngine:
    return RAGEngine()


@st.cache_resource(show_spinner=False)
def get_llm() -> LLMClient:
    return LLMClient()


rag = get_rag()
try:
    llm = get_llm()
except LLMError as e:
    st.error(str(e))
    st.stop()

# --------------------------------------------------------------------------- #
# Estado
# --------------------------------------------------------------------------- #
def reset_state():
    st.session_state.update(
        doc=None,
        edital=None,
        extraction_info=None,
        messages=[],
        agent_runs=[],
        pending_reminder=None,
        reminder_ics=None,
    )


if "doc" not in st.session_state:
    reset_state()

# --------------------------------------------------------------------------- #
# Sidebar: upload + parâmetros fixos
# --------------------------------------------------------------------------- #
with st.sidebar:
    st.title(f" {settings.PROJECT_NAME}")
    st.caption("Extrator e assistente de editais com RAG + LLM")
    uploaded = st.file_uploader("Selecione o edital (PDF)", type=["pdf"])
    st.divider()
    st.caption(f"**LLM:** {llm.describe()}")
    st.caption(f"**Embeddings:** {settings.EMBEDDING_MODEL}")
    if st.button("Limpar conversa", use_container_width=True):
        st.session_state.messages = []
        st.session_state.agent_runs = []
        st.session_state.pending_reminder = None
        st.session_state.reminder_ics = None
        st.rerun()

if uploaded is not None:
    key = (uploaded.name, uploaded.size)
    if st.session_state.get("file_key") != key:
        reset_state()
        path, doc_id = save_upload(uploaded.getvalue(), uploaded.name)
        with st.spinner("Lendo o PDF e dividindo em trechos..."):
            proc = process_pdf(path, doc_id, uploaded.name)
        if proc.is_scanned:
            st.error("Este PDF parece ser escaneado (sem texto). Use um PDF com texto selecionável ou aplique OCR antes.")
            st.stop()
        with st.spinner("Gerando embeddings e salvando no ChromaDB..."):
            created = rag.index_document(doc_id, proc.chunks)
        st.session_state.file_key = key
        st.session_state.doc = proc
        st.session_state.edital = load_saved(doc_id)  # reaproveita extração anterior
        st.session_state.indexed_now = created

doc = st.session_state.doc
if doc is None:
    st.title(settings.PROJECT_NAME)
    st.info("Envie um edital em PDF na barra lateral para começar.")
    st.stop()

st.subheader(doc.filename)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Páginas", doc.n_pages)
c2.metric("Caracteres", f"{doc.n_chars:,}".replace(",", "."))
c3.metric("Chunks", len(doc.chunks))
c4.metric("Índice vetorial", "novo" if st.session_state.get("indexed_now") else "reutilizado")

tab_ext, tab_chat = st.tabs(
    ["Extração estruturada", "Agente do edital"]
)

# --------------------------------------------------------------------------- #
# Aba 1: extração
# --------------------------------------------------------------------------- #
with tab_ext:
    if st.button("Extrair dados do edital", type="primary"):
        try:
            with st.spinner("Recuperando trechos relevantes e consultando o LLM..."):
                result = EditalExtractor(rag, llm).extract(doc.doc_id)
            save_extraction(doc.doc_id, result.edital)
            st.session_state.edital = result.edital
            st.session_state.extraction_info = result
        except (ExtractionError, LLMError) as e:
            st.error(str(e))

    ed = st.session_state.edital
    if ed is None:
        st.info("Clique em **Extrair dados do edital** para gerar o resumo estruturado.")
    else:
        info = st.session_state.extraction_info
        if info:
            st.caption(f"Baseado em {info.n_chunks} trechos (páginas {', '.join(map(str, info.pages))}).")
        st.markdown(f"### {ed.titulo or 'Edital'}  \n**{ed.numero_edital or ''}** — {ed.orgao or ''}")
        if ed.objeto:
            st.write(ed.objeto)

        a, b, c = st.columns(3)
        a.markdown(f"**Público-alvo**  \n{ed.publico_alvo or '—'}")
        b.markdown(f"**Vagas**  \n{ed.vagas or '—'}")
        c.markdown(f"**Valor / benefício**  \n{ed.valor_beneficio or '—'}")

        st.markdown("#### Cronograma")
        if ed.cronograma:
            df = pd.DataFrame([e.model_dump() for e in ed.cronograma]).rename(columns={"etapa": "Etapa", "data": "Data"})
            st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.caption("Nenhuma data encontrada.")

        col_l, col_r = st.columns(2)
        with col_l:
            st.markdown("#### Requisitos")
            for r in ed.requisitos or ["—"]:
                st.markdown(f"- {r}")
            st.markdown("#### Critérios de seleção")
            for r in ed.criterios_selecao or ["—"]:
                st.markdown(f"- {r}")
        with col_r:
            st.markdown("#### Documentos exigidos")
            for r in ed.documentos_exigidos or ["—"]:
                st.markdown(f"- {r}")
            st.markdown("#### Inscrição")
            st.write(ed.como_se_inscrever or "—")
            st.markdown("#### Recursos e contato")
            st.write(ed.recursos_e_contato or "—")

        if ed.cronograma:
            st.download_button("⬇ Cronograma (CSV)", df.to_csv(index=False), f"{doc.doc_id}_cronograma.csv", "text/csv")

# --------------------------------------------------------------------------- #
# Aba 2: agente com ferramentas
# --------------------------------------------------------------------------- #
with tab_chat:
    st.caption(
        f"Memória curta: janela dos últimos {settings.HISTORY_TURNS} turnos "
        f"(até {2 * settings.HISTORY_TURNS} mensagens), para limitar tokens e manter o contexto recente. "
        "A busca RAG é uma ferramenta que o agente escolhe quando necessário."
    )
    for m in st.session_state.messages:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
            if m.get("trace") is not None:
                mostrar_rastreamento(m["trace"], m["iterations"])

    question = st.chat_input(
        "Ex.: Quais documentos preciso apresentar? Qual o prazo de inscrição?",
        disabled=st.session_state.pending_reminder is not None,
    )
    if question:
        history_limit = max(0, 2 * settings.HISTORY_TURNS)
        history = [
            {"role": m["role"], "content": m["content"]}
            for m in st.session_state.messages
            if m["role"] in ("user", "assistant")
        ]
        history = history[-history_limit:] if history_limit else []
        st.session_state.messages.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)

        with st.chat_message("assistant"):
            try:
                run = run_agent_turn(
                    question,
                    history,
                    AgentContext(doc_id=doc.doc_id, rag=rag, edital=st.session_state.edital),
                    llm,
                )
                answer = run["answer"]
                st.markdown(answer)
                st.session_state.pending_reminder = run["pending_reminder"]
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer,
                    "trace": run["trace"],
                    "iterations": run["iterations"],
                })
                st.session_state.agent_runs.append(run)
                if run["pending_reminder"] is not None:
                    st.session_state.reminder_ics = None
                mostrar_rastreamento(run["trace"], run["iterations"])
            except LLMError as e:
                st.error(str(e))

    if st.session_state.pending_reminder:
        pending = st.session_state.pending_reminder
        st.warning("O agente propôs um lembrete. Nada será gerado até sua confirmação.")
        st.json(pending)
        confirm_col, reject_col = st.columns(2)
        if confirm_col.button("Confirmar e gerar .ics", type="primary"):
            try:
                request = LembreteRequest.model_validate({**pending, "confirmado": True})
                st.session_state.reminder_ics = gerar_conteudo_ics(request)
                st.session_state.pending_reminder = None
                st.success("Lembrete gerado após sua confirmação.")
            except (ValueError, ValidationError) as error:
                st.error(f"Não foi possível gerar o lembrete: {error}")
        if reject_col.button("Recusar lembrete"):
            st.session_state.pending_reminder = None
            st.info("A proposta de lembrete foi descartada.")

    if st.session_state.reminder_ics:
        st.download_button(
            "Baixar lembrete .ics",
            data=st.session_state.reminder_ics,
            file_name="lembrete.ics",
            mime="text/calendar",
        )
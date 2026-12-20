"""Chat RAG sobre um edital (mesma lógica do Streamlit, agora como função)."""
from typing import List

from app.core.config import settings
from app.core.context import format_context
from app.prompt.systemPrompts import CHAT_SYSTEM_PROMPT, build_chat_user_prompt
from app.schemas.chat import FonteResposta, MensagemChat, RespostaPergunta

TOP_K_CHAT = 10


def responder_pergunta(doc_id: str, pergunta: str, historico: List[MensagemChat], rag, llm) -> RespostaPergunta:
    resultados = rag.query(doc_id, pergunta, k=TOP_K_CHAT)
    contexto = format_context(resultados, settings.MAX_CONTEXT_CHARS)

    recentes = [{"role": m.role, "content": m.content} for m in historico][-2 * settings.HISTORY_TURNS:]
    mensagens = (
        [{"role": "system", "content": CHAT_SYSTEM_PROMPT}]
        + recentes
        + [{"role": "user", "content": build_chat_user_prompt(contexto, pergunta)}]
    )
    resposta = llm.complete(mensagens, temperature=0.1, max_tokens=2048)

    fontes = [
        FonteResposta(pagina=d.metadata.get("page"), similaridade=round(score, 3), trecho=d.page_content)
        for d, score in resultados
    ]
    return RespostaPergunta(resposta=resposta, fontes=fontes)

from functools import lru_cache
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.core.llmClient import LLMClient
from app.core.ragEngine import RAGEngine

router = APIRouter(prefix="/rag", tags=["RAG"])


@lru_cache(maxsize=1)
def _get_rag() -> RAGEngine:
    return RAGEngine()


@lru_cache(maxsize=1)
def _get_llm() -> LLMClient:
    return LLMClient()


class PerguntaRequest(BaseModel):
    pergunta: str
    doc_id: str | None = None


@router.post("/perguntar")
def perguntar(req: PerguntaRequest):
    pergunta = req.pergunta.strip()
    if not pergunta:
        raise HTTPException(status_code=400, detail="A pergunta não pode ser vazia.")

    llm = _get_llm()

    # Se um doc_id foi informado e já está indexado no Chroma, faz RAG
    if req.doc_id:
        rag = _get_rag()
        if not rag.is_indexed(req.doc_id):
            raise HTTPException(
                status_code=404,
                detail=f"Edital '{req.doc_id}' ainda não foi indexado no ChromaDB.",
            )

        resultados = rag.query(req.doc_id, pergunta)
        fontes = []
        blocos = []
        for doc, score in resultados:
            pagina = doc.metadata.get("page", "?")
            blocos.append(f"[Página {pagina} | sim={score:.2f}]\n{doc.page_content}")
            fontes.append({"pagina": pagina, "similaridade": round(score, 3)})

        contexto = "\n\n---\n\n".join(blocos)
        messages = [
            {
                "role": "system",
                "content": (
                    "Você é um assistente especialista em análise de editais. "
                    "Responda de forma objetiva usando APENAS os trechos fornecidos. "
                    "Se a resposta não estiver no contexto, diga isso claramente."
                ),
            },
            {
                "role": "user",
                "content": f"Trechos do edital:\n{contexto}\n\nPergunta: {pergunta}",
            },
        ]
        resposta = llm.complete(messages)
        return {"resposta": resposta, "fontes": fontes}

    # Sem doc_id selecionado: responde direto via LLM
    resposta = llm.complete([{"role": "user", "content": pergunta}])
    return {"resposta": resposta, "fontes": []}
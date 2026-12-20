from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.core.extractor import ExtractionError
from app.core.llmClient import LLMError
from app.deps import get_llm as _get_llm
from app.deps import get_rag as _get_rag
from app.tools.tools.extract import garantir_indexado

router = APIRouter(prefix="/rag", tags=["RAG"])


class PerguntaRequest(BaseModel):
    pergunta: str
    doc_id: str | None = None


@router.post("/perguntar")
def perguntar(req: PerguntaRequest, rag=Depends(_get_rag), llm=Depends(_get_llm)):
    pergunta = req.pergunta.strip()
    if not pergunta:
        raise HTTPException(status_code=400, detail="A pergunta não pode ser vazia.")

    if req.doc_id:
        try:
            garantir_indexado(req.doc_id, rag)
        except FileNotFoundError as e:
            raise HTTPException(status_code=404, detail=str(e))
        except ExtractionError as e:
            raise HTTPException(status_code=422, detail=str(e))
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
        try:
            resposta = llm.complete(messages)
        except LLMError as e:
            raise HTTPException(status_code=e.http_status, detail=str(e))
        return {"resposta": resposta, "fontes": fontes}

    # Sem doc_id selecionado: responde direto via LLM
    try:
        resposta = llm.complete([{"role": "user", "content": pergunta}])
    except LLMError as e:
        raise HTTPException(status_code=e.http_status, detail=str(e))
    return {"resposta": resposta, "fontes": []}
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile

from app.core.extractor import ExtractionError, load_saved
from app.core.llmClient import LLMError
from app.deps import get_llm, get_rag
from app.schemas.chat import (
    AgentTurnRequest,
    AgentTurnResponse,
    PerguntaRequest,
    RespostaPergunta,
)
from app.core.agent import AgentContext, run_agent_turn
from app.schemas.edital import EditalExtraido, EditalResumo
from app.tools.tools.extract import (
    carregar_edital,
    extrair_edital,
    garantir_indexado,
    listar_editais_extraidos,
    processar_novos_editais,
)
from app.tools.tools.perguntas import responder_pergunta
from app.tools.tools.watcher import listar_novos_editais, salvar_na_inbox

router = APIRouter(prefix="/editais", tags=["Editais"])


@router.get("/novos")
def get_novos_editais():
    """Tool `listar_novos_editais`: PDFs na pasta monitorada ainda sem extração."""
    return {"novos_editais": listar_novos_editais()}


@router.post("/processar-novos")
def post_processar_novos(rag=Depends(get_rag), llm=Depends(get_llm)):
    """Extrai os editais pendentes da pasta monitorada, um por um."""
    return {"resultados": processar_novos_editais(rag, llm)}


@router.get("", response_model=list[EditalResumo])
def get_editais_extraidos():
    return listar_editais_extraidos()


@router.post("/upload")
def upload_edital(arquivo: UploadFile = File(...)):
    """Salva o PDF na pasta monitorada. A extração é um passo separado (/extrair)."""
    if not arquivo.filename or not arquivo.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Envie um arquivo PDF.")
    conteudo = arquivo.file.read()
    if not conteudo.startswith(b"%PDF"):
        raise HTTPException(status_code=400, detail="O arquivo enviado não é um PDF válido.")
    salvo = salvar_na_inbox(arquivo.filename, conteudo)
    return {**salvo, "mensagem": "PDF recebido com sucesso."}


@router.post("/{doc_id}/extrair", response_model=EditalExtraido)
def post_extrair_edital(
    doc_id: str,
    forcar: bool = Query(False, description="Refaz a extração mesmo que já exista."),
    rag=Depends(get_rag),
    llm=Depends(get_llm),
):
    """Tool `extrair_edital`: indexa (RAG), extrai com o LLM e valida com Pydantic."""
    try:
        return extrair_edital(doc_id, rag, llm, forcar=forcar)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ExtractionError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except LLMError as e:
        raise HTTPException(status_code=e.http_status, detail=str(e))


@router.get("/{doc_id}", response_model=EditalExtraido)
def get_edital(doc_id: str):
    edital = carregar_edital(doc_id)
    if edital is None:
        raise HTTPException(status_code=404, detail="Edital ainda não extraído.")
    return edital


@router.post("/{doc_id}/perguntar", response_model=RespostaPergunta)
def post_perguntar(doc_id: str, req: PerguntaRequest, rag=Depends(get_rag), llm=Depends(get_llm)):
    try:
        garantir_indexado(doc_id, rag)
        return responder_pergunta(doc_id, req.pergunta, req.historico, rag, llm)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ExtractionError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except LLMError as e:
        raise HTTPException(status_code=e.http_status, detail=str(e))


@router.post("/{doc_id}/agente", response_model=AgentTurnResponse)
def post_agente(
    doc_id: str,
    req: AgentTurnRequest,
    rag=Depends(get_rag),
    llm=Depends(get_llm),
):
    """Executa o laço agêntico tipado e devolve a trajetória visível da execução."""
    try:
        garantir_indexado(doc_id, rag)
        edital = load_saved(doc_id)
        history = [
            {"role": mensagem.role, "content": mensagem.content}
            for mensagem in req.historico
        ]
        return run_agent_turn(
            req.pergunta,
            history,
            AgentContext(doc_id=doc_id, rag=rag, edital=edital),
            llm,
        )
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ExtractionError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except LLMError as e:
        raise HTTPException(status_code=e.http_status, detail=str(e))

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile

from app.deps import get_llm, get_rag
from app.schemas.chat import PerguntaRequest, RespostaPergunta
from app.schemas.edital import EditalExtraido, EditalResumo
from app.tools.tools.extract import carregar_edital, extrair_edital, listar_editais_extraidos
from app.tools.tools.perguntas import responder_pergunta
from app.tools.tools.watcher import listar_novos_editais, salvar_na_inbox

router = APIRouter(prefix="/editais", tags=["Editais"])


@router.get("/novos")
def get_novos_editais():
    """Tool `listar_novos_editais`: PDFs na pasta monitorada ainda sem extração."""
    return {"novos_editais": listar_novos_editais()}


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


@router.get("/{doc_id}", response_model=EditalExtraido)
def get_edital(doc_id: str):
    edital = carregar_edital(doc_id)
    if edital is None:
        raise HTTPException(status_code=404, detail="Edital ainda não extraído.")
    return edital


@router.post("/{doc_id}/perguntar", response_model=RespostaPergunta)
def post_perguntar(doc_id: str, req: PerguntaRequest, rag=Depends(get_rag), llm=Depends(get_llm)):
    if not rag.is_indexed(doc_id):
        raise HTTPException(status_code=409, detail="Este edital ainda não foi indexado. Extraia-o primeiro.")
    return responder_pergunta(doc_id, req.pergunta, req.historico, rag, llm)

import logging
import tempfile
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app.core.extractor import ExtractionError
from app.core.llmClient import LLMError
from app.core.pdfProcessor import extract_text
from app.deps import get_llm
from app.schemas.ata import AtaResumida
from app.tools.tools.minutes import resumir_ata

router = APIRouter(prefix="/atas", tags=["Atas"])
log = logging.getLogger("smartedital.atas")


@router.post("/resumir", response_model=AtaResumida)
def post_resumir_ata(arquivo: UploadFile = File(...), llm=Depends(get_llm)):
    """Tool `resumir_ata`: decisões, encaminhamentos, responsáveis e prazos."""
    if not arquivo.filename or not arquivo.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Envie um arquivo PDF.")

    conteudo = arquivo.file.read()
    with tempfile.TemporaryDirectory() as tmp:
        caminho = Path(tmp) / "ata.pdf"
        caminho.write_bytes(conteudo)
        try:
            texto = extract_text(caminho)
        except Exception:
            log.exception("Falha ao extrair texto da ata enviada")
            raise HTTPException(status_code=400, detail="Não foi possível ler o PDF enviado.")

    if len(texto) < 50:
        raise HTTPException(
            status_code=422,
            detail="Este PDF parece ser escaneado (sem texto). Use um PDF com texto selecionável ou aplique OCR antes.",
        )

    try:
        return resumir_ata(texto, llm)
    except ExtractionError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except LLMError as e:
        raise HTTPException(status_code=e.http_status, detail=str(e))
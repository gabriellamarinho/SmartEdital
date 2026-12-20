import tempfile
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import Response

from app.core.extractor import ExtractionError
from app.core.llmClient import LLMError
from app.core.pdfProcessor import extract_text
from app.deps import get_llm
from app.schemas.checkup import CheckupDocumentos, ItemChecklist
from app.schemas.edital import EditalExtraido
from app.tools.checkup_pdf import gerar_pdf_checklist
from app.tools.doc_checkup import (
    CHECKUP_DIR,
    _salvar_checklist,
    carregar_checklist,
    criar_checklist_do_edital,
    nome_seguro,
    validar_id,
    validar_pdf_enviado,
)

router = APIRouter(prefix="/checkup", tags=["Checkup de Documentos"])


def _carregar_ou_404(doc_id: str) -> CheckupDocumentos:
    try:
        return carregar_checklist(doc_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Identificador inválido.")
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Checklist não encontrado.")


@router.post("/gerar", response_model=CheckupDocumentos)
def post_gerar_checklist(
    edital: EditalExtraido,
    refazer: bool = Query(False, description="Descarta o checklist atual e recria."),
):
    """Cria o checklist (idempotente: devolve o existente, preservando os envios)."""
    if not edital.doc_id:
        raise HTTPException(status_code=400, detail="O edital precisa ter doc_id.")
    try:
        return criar_checklist_do_edital(edital, refazer=refazer)
    except ValueError:
        raise HTTPException(status_code=400, detail="Identificador inválido.")


@router.get("/{doc_id}", response_model=CheckupDocumentos)
def get_checklist(doc_id: str):
    return _carregar_ou_404(doc_id)


@router.get("/{doc_id}/pdf")
def get_checklist_pdf(doc_id: str):
    """Exporta o checklist em PDF."""
    checklist = _carregar_ou_404(doc_id)
    return Response(
        content=gerar_pdf_checklist(checklist),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="checklist_{validar_id(doc_id)}.pdf"'},
    )


@router.post("/{doc_id}/{item_id}/upload", response_model=ItemChecklist)
def upload_documento_item(doc_id: str, item_id: str, arquivo: UploadFile = File(...), llm=Depends(get_llm)):
    if not arquivo.filename or not arquivo.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Envie um arquivo PDF.")

    checklist = _carregar_ou_404(doc_id)
    item = next((i for i in checklist.itens if i.id == item_id), None)
    if not item:
        raise HTTPException(status_code=404, detail="Item não encontrado.")

    CHECKUP_DIR.mkdir(parents=True, exist_ok=True)
    destino = CHECKUP_DIR / f"{doc_id}_{item_id}_{nome_seguro(arquivo.filename)}"
    destino.write_bytes(arquivo.file.read())
    item.arquivo_enviado = destino.name

    # 1) lê o texto do PDF; 2) pede ao LLM para conferir. Se algo falhar, o envio
    # continua registrado (ENVIADO) e o usuário vê o motivo.
    try:
        texto = extract_text(destino)
    except Exception:
        texto = ""

    if len(texto.strip()) < 30:
        item.status = "ENVIADO"
        item.observacao_validacao = "PDF sem texto legível (possivelmente escaneado): não foi possível validar automaticamente."
    else:
        try:
            resultado = validar_pdf_enviado(item.nome_documento, texto, llm)
            item.status = "VALIDADO" if resultado["valido"] else "INCONSISTENTE"
            item.observacao_validacao = resultado["observacao"] or None
        except (ValueError, ExtractionError, LLMError) as e:
            item.status = "ENVIADO"
            item.observacao_validacao = f"Arquivo recebido, mas a validação automática falhou: {str(e)[:160]}"

    _salvar_checklist(checklist)
    return item

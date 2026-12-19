from pathlib import Path
from fastapi import APIRouter, File, UploadFile, HTTPException
from app.schemas.edital import EditalExtraido
from app.tools.doc_checkup import (
    CHECKUP_DIR,
    carregar_checklist,
    criar_checklist_do_edital,
    _salvar_checklist,
    validar_pdf_enviado,
)

router = APIRouter(prefix="/checkup", tags=["Checkup de Documentos"])


@router.post("/gerar")
def post_gerar_checklist(edital: EditalExtraido):
    return criar_checklist_do_edital(edital)


@router.get("/{doc_id}")
def get_checklist(doc_id: str):
    try:
        return carregar_checklist(doc_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Checklist não encontrado.")


@router.post("/{doc_id}/{item_id}/upload")
async def upload_documento_item(doc_id: str, item_id: str, arquivo: UploadFile = File(...)):
    checklist = carregar_checklist(doc_id)
    item = next((i for i in checklist.itens if i.id == item_id), None)
    if not item:
        raise HTTPException(status_code=404, detail="Item não encontrado.")

    destino = CHECKUP_DIR / f"{doc_id}_{item_id}_{arquivo.filename}"
    destino.write_bytes(await arquivo.read())

    # Troque pelo seu pdfProcessor para ler o PDF de `destino`
    texto_pdf = ""
    resultado = validar_pdf_enviado(item.nome_documento, texto_pdf, llm_client=None)

    item.arquivo_enviado = destino.name
    item.status = "VALIDADO" if resultado.get("valido") else "INCONSISTENTE"
    item.observacao_validacao = resultado.get("observacao")
    _salvar_checklist(checklist)
    return item
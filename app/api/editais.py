from pathlib import Path
from fastapi import APIRouter, File, HTTPException, UploadFile
from app.tools.watcher import INBOX_DIR, calcular_sha256, listar_novos_editais
from app.tools.eligibility import verificar_elegibilidade
from app.schemas.edital import EditalExtraido

router = APIRouter(prefix="/editais", tags=["Editais"])


@router.get("/novos")
def get_novos_editais():
    return {"novos_editais": listar_novos_editais()}


@router.post("/upload")
async def upload_edital(arquivo: UploadFile = File(...)):
    if not arquivo.filename or not arquivo.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Envie um arquivo PDF.")

    INBOX_DIR.mkdir(parents=True, exist_ok=True)
    destino = INBOX_DIR / arquivo.filename
    conteudo = await arquivo.read()
    destino.write_bytes(conteudo)

    doc_id = calcular_sha256(destino)
    return {
        "doc_id": doc_id,
        "arquivo": arquivo.filename,
        "caminho": str(destino),
        "mensagem": "PDF recebido com sucesso.",
    }
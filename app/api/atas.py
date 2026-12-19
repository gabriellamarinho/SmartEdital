from fastapi import APIRouter, File, UploadFile, HTTPException
from app.tools.minutes import resumir_ata

router = APIRouter(prefix="/atas", tags=["Atas"])


@router.post("/resumir")
async def post_resumir_ata(arquivo: UploadFile = File(...)):
    if not arquivo.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Envie um arquivo PDF.")

    conteudo = await arquivo.read()
    # Use seu pdfProcessor para extrair o texto de `conteudo`
    texto_ata = conteudo.decode("utf-8", errors="ignore")
    return resumir_ata(texto_ata, llm_client=None)
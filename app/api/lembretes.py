from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from app.schemas.checkup import LembreteRequest
from app.tools.tools.calendar import gerar_conteudo_ics, validar_periodo

router = APIRouter(prefix="/lembretes", tags=["Lembretes (.ics)"])


@router.post("/preview")
def preview_lembrete(req: LembreteRequest):
    """Passo 1 (revisão humana): valida os dados e devolve o que será gravado no .ics."""
    try:
        validar_periodo(req)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {
        "mensagem": "Revise os dados antes de confirmar a geração do arquivo .ics.",
        "preview": req.model_dump(exclude={"confirmado"}),
    }


@router.post("/gerar")
def gerar_lembrete_ics(req: LembreteRequest):
    """Passo 2: só gera o .ics com `confirmado=true`."""
    try:
        ics = gerar_conteudo_ics(req)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return Response(
        content=ics,
        media_type="text/calendar",
        headers={"Content-Disposition": 'attachment; filename="lembrete.ics"'},
    )

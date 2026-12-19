from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from app.schemas.checkup import LembreteRequest
from app.tools.calendar_ics import gerar_conteudo_ics

router = APIRouter(prefix="/lembretes", tags=["Lembretes (.ics)"])


@router.post("/preview")
def preview_lembrete(req: LembreteRequest):
    return {
        "mensagem": "Revise os dados antes de confirmar a geração do arquivo .ics.",
        "preview": req.model_dump(),
    }


@router.post("/gerar")
def gerar_lembrete_ics(req: LembreteRequest):
    try:
        ics = gerar_conteudo_ics(req)
        return Response(
            content=ics,
            media_type="text/calendar",
            headers={"Content-Disposition": 'attachment; filename="lembrete.ics"'},
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
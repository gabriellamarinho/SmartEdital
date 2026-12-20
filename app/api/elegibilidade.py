from fastapi import APIRouter, Depends, HTTPException

from app.deps import get_llm
from app.schemas.perfil import AvaliacaoElegibilidadeRequest, ResultadoElegibilidade
from app.tools.elegibility import verificar_elegibilidade
from app.tools.extract import carregar_edital

router = APIRouter(prefix="/elegibilidade", tags=["Elegibilidade"])


@router.post("/avaliar", response_model=ResultadoElegibilidade)
def post_avaliar(req: AvaliacaoElegibilidadeRequest, llm=Depends(get_llm)):
    """Tool `verificar_elegibilidade`: cruza requisitos do edital x respostas/perfil."""
    edital = carregar_edital(req.doc_id)
    if edital is None:
        raise HTTPException(status_code=404, detail="Edital não encontrado. Extraia-o primeiro.")
    return verificar_elegibilidade(edital, req.respostas, llm, req.perfil_opcional)

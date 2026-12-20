from fastapi import APIRouter, Depends, HTTPException

from app.core.extractor import ExtractionError
from app.core.llmClient import LLMError
from app.deps import get_llm
from app.schemas.perfil import AvaliacaoElegibilidadeRequest, ResultadoElegibilidade
from app.tools.tools.elegibility import verificar_elegibilidade
from app.tools.tools.extract import carregar_edital

router = APIRouter(tags=["Elegibilidade"])


@router.post("/elegibilidade", response_model=ResultadoElegibilidade)
@router.post("/editais/elegibilidade", response_model=ResultadoElegibilidade, include_in_schema=False)
def post_elegibilidade(req: AvaliacaoElegibilidadeRequest, llm=Depends(get_llm)):
    edital = carregar_edital(req.doc_id)
    if edital is None:
        raise HTTPException(
            status_code=409,
            detail="Edital ainda não extraído. Extraia-o na aba Importar antes de verificar a elegibilidade.",
        )
    try:
        return verificar_elegibilidade(edital, req.respostas, llm, req.perfil_opcional)
    except ExtractionError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except LLMError as e:
        raise HTTPException(status_code=e.http_status, detail=str(e))
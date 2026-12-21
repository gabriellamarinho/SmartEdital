from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class ItemChecklist(BaseModel):
    id: str
    nome_documento: str
    obrigatorio: bool = True
    status: Literal[
        "PENDENTE",
        "TENHO",
        "PROVIDENCIANDO",
        "NAO_SE_APLICA",
        "ENVIADO",
        "VALIDADO",
        "INCONSISTENTE",
    ] = "PENDENTE"
    arquivo_enviado: Optional[str] = None
    observacao_validacao: Optional[str] = None


class GerarChecklistRequest(BaseModel):
    doc_id: str = Field(..., min_length=1)


class CheckupDocumentos(BaseModel):
    doc_id: str
    titulo_edital: str
    itens: List[ItemChecklist] = Field(default_factory=list)


class LembreteRequest(BaseModel):
    titulo: str
    data_inicio: str = Field(..., description="Formato ISO: YYYY-MM-DDTHH:MM:SS")
    data_fim: Optional[str] = None
    descricao: str = ""
    local: Optional[str] = None
    alarme_minutos_antes: Optional[int] = Field(default=None, ge=0, le=10080)
    confirmado: bool = False
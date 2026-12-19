from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class PerfilUsuario(BaseModel):
    nome: Optional[str] = None
    cidade: Optional[str] = None
    estado: Optional[str] = None
    escolaridade: Optional[str] = None
    area_atuacao: Optional[str] = None
    idiomas: List[str] = Field(default_factory=list)
    resumo_livre: Optional[str] = Field(
        default=None,
        description="Texto livre com outras informações relevantes (experiência, vínculos, certificações, etc.)",
    )
    campos_extras: Dict[str, str] = Field(default_factory=dict)


class RespostaRequisito(BaseModel):
    requisito: str
    situacao: Literal["ATENDIDO", "PARCIAL", "NAO_ATENDIDO", "NAO_SEI"]
    observacao: Optional[str] = None


class AvaliacaoElegibilidadeRequest(BaseModel):
    doc_id: str
    respostas: List[RespostaRequisito] = Field(default_factory=list)
    perfil_opcional: Optional[PerfilUsuario] = None


class ResultadoElegibilidade(BaseModel):
    status: Literal["ELEGIVEL", "PARCIAL", "INELEGIVEL"]
    score_aderencia: int = Field(..., ge=0, le=100)
    criterios_atendidos: List[str] = Field(default_factory=list)
    pendencias_ou_riscos: List[str] = Field(default_factory=list)
    proximos_passos: List[str] = Field(default_factory=list)
    justificativa: str
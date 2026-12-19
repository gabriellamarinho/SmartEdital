from typing import List, Optional
from pydantic import BaseModel, Field


class DataImportante(BaseModel):
    evento: str = Field(..., description="Ex.: Início das inscrições, Resultado final")
    data: str = Field(..., description="Data no formato YYYY-MM-DD ou texto original")
    observacao: Optional[str] = None


class EditalExtraido(BaseModel):
    doc_id: Optional[str] = None
    arquivo_origem: Optional[str] = None
    titulo: str
    orgao_responsavel: str
    resumo: str
    datas_importantes: List[DataImportante] = Field(default_factory=list)
    requisitos_elegibilidade: List[str] = Field(default_factory=list)
    documentos_exigidos: List[str] = Field(default_factory=list)
    valor_bolsa_ou_beneficio: Optional[str] = None
    link_inscricao: Optional[str] = None
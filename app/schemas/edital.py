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

    # Campos extras que o extrator RAG já produzia (e o Streamlit exibia)
    numero_edital: Optional[str] = None
    publico_alvo: Optional[str] = None
    vagas: Optional[str] = None
    criterios_selecao: List[str] = Field(default_factory=list)
    como_se_inscrever: Optional[str] = None
    recursos_e_contato: Optional[str] = None


class EditalResumo(BaseModel):
    """Item da lista de editais já extraídos."""
    doc_id: str
    titulo: str
    orgao_responsavel: str
    arquivo_origem: Optional[str] = None
